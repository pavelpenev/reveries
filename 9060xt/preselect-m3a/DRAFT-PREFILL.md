# Draft-prefill degradation — investigation and fix (consolidated)

Consolidated from gpu-window/draft-prefill/{summary.md, ram-investigation.md,
after-cleanup/summary.md, fix2/summary.md, memshare/summary.md + why-excluded.md,
fix3/summary.md}. Raw logs and responses in gpu-window/draft-prefill/ (subdirs per chunk).
Dev native build throughout; one GPU job at a time.

## 1. Question and corrected numbers

Why does the MTP draft head kill prefill speed? Same-config measurements (identical
pinned io-engine config, payloads, flags across cells):

- **Native dev build: −14.6%** prefill t/s with draft (copy=off) vs plain.
- **Docker reveries:main-0896688: −6.7%** (indicative; different auto-tuned caches).
- The previously known "25–30% drop" compared DIFFERENT io-engine configs (B3s plain
  string vs B4 draft string) — part of that figure was a config artifact, not the draft.

## 2. Root-cause decomposition (with citations)

Two mechanisms, ~75/25 split at the time of the investigation:

1. **~75%: the io-engine planner degrades the main prefill pipeline when the draft is
   loaded.** Root cause is **GPU memory, not host RAM**: with the draft loaded the
   draft model's VRAM-resident part grows (model 4379 → 6095 MiB, context 250 → 326 MiB),
   so the two-layers prefetch plan plus the pinned expert cache no longer fits in GPU
   free memory. GPU-room arithmetic (GPU free 16086 MiB, margin ~640 MiB):
   - plain two-layers: room 6152 MiB ≥ cache 5807 → two-layers chosen;
   - draft two-layers: room 4193 MiB < cache 5807 → does not fit (−1614 MiB);
   - draft one-layer: room 5821 MiB ≥ 5807 → fits by 14 MiB → chosen.
   The planner's keep-cache-first candidate order (common/io-engine.cpp choose_gpu /
   `wish.cache > 0 && first_that_fits(true, true)`) accepts one-layer and short-circuits
   the cache-lowering path. Main prefill ubatches: dev_ms +14–17% with draft.
2. **~25%: the draft's own full-prompt pass.** `common/speculative.cpp:2225+`
   (draft-mtp `process()`, the `!is_mem_shared` branch at :2283-2310) re-evaluates EVERY
   prompt token on the draft context via `llama_process(ctx_dft, DECODE)` in
   `--spec-draft-n-ubatch` chunks (~137 evals of the 129-node draft graph per prefill,
   ~15.5 ms dev each at ub512). The draft needs the target's nextn hidden row of every
   previous token as its input embedding (MTP head input = target hidden state,
   `src/models/nemochonk.cpp:350-362` build_mtp).

Related citation chain for the nextn extraction: `speculative.cpp:3589-3597` creates the
draft context with `ctx_type=LLAMA_CONTEXT_TYPE_MTP` and `ctx_other=ctx_tgt`, but
`llama-context.cpp:288-333` copies ctx_other only for GEMMA4_ASSISTANT/EAGLE3/DFLASH —
**nemochoonk is not in the list** → ctx_other stays nullptr → `is_mem_shared=false`
(speculative.cpp:2113) → `llama_set_embeddings_nextn(ctx_tgt, true, masked=false)`
(:2116) → **unmasked all-rows nextn extraction** (llama-context.cpp:3062-3076
`n_rows = ubatch.n_tokens`; :3214-3218 host buffer sized by token count; graph capture
nemochonk.cpp:243-249 with crop_after_nextn per llama-graph.h:1309-1315) — host copies
for EVERY token of every ubatch (~50 MB per 4096-token ubatch).

## 3. What was tried, and the evidence

- **Planner fix (skip draft footprint in planning) — UNSAFE, reverted.** Env-gated
  `LLAMA_IO_PLAN_IGNORE_DRAFT=1` implemented and built (exit 0), but with the env set the
  draft model FAILS to load ("unable to allocate ROCm0 buffer") — the planner's draft
  accounting is load-bearing and consistent with runtime (io-engine.cpp:1713 vs
  speculative.cpp:3595/3614). Change reverted; dev tree verified clean afterwards.
- **RAM cleanup — helped stability, NOT the binding constraint.** After deleting our
  /tmp tmpfs scratch (~10 GiB): MemAvailable 50.1 → 59.8 GiB, swap freed, OOM-kill
  stability restored, plan-time RAM line now fits (free-for-experts 51699 > 45696,
  over-subscription warning gone, --cache-ram 4407 fits). **But the draft cell still
  planned one-layer + 2977 MiB** — the binding constraint was GPU room all along
  (see §2.1). Prefill drop unchanged (−12.6%/−16.6%).
  Environment note: the io-engine planner reads **MemAvailable, not MemFree**
  (common/io-engine.cpp:1928 → src/llama-moe-cache.cpp:5372 → :665-690 parses
  /proc/meminfo "MemAvailable:"; cgroup walk finds no limit on our cgroup) — tmpfs
  Shmem is unreclaimable and NOT credited, so /tmp tmpfs scratch directly taxes the
  planner's view of free RAM.
- **Memory sharing (is_mem_shared) — architecturally incompatible.** Scratch build with
  NEMOCHONK added to the ctx_other copy list (llama-context.cpp:288-333): the change
  took effect (1106 "non-consecutive token position" warnings; 0 in all dev logs;
  catch-up evals absent), but the draft's hybrid KV was never built (its memory class
  `llama_memory_hybrid_idx` has **no mem_other parameter** — no shared-KV mechanism
  exists for nemochoonk) → draft acceptance collapsed ~90% → 35-48%, decode tg −25%
  (52.4 → 39.2 t/s). Temp-0 output stayed token-identical (main model verifies drafts).
  Verdict: incompatible; no one-line change to propose.
- **Draft ubatch lever — trades against the cache lever through the same GPU budget.**
  Larger `--spec-draft-n-ubatch` reduces the draft catch-up device time 25-28%
  (131 evals × 17 ms = 2095 ms → 36 × 48 = 1576 ms at ub2048 → 21 × 89 = 1515 ms at
  ub4096) but the draft context's bigger ubatch footprint pushes the io-engine plan
  from two-layers (compute 4832) to one-layer (3520/4002) — main prefill loss
  (+0.30 s per 8k request) exceeds the draft-pass saving (~0.09 s/request). Net
  negative on every axis (prefill 1010 vs 1069 at 8k, tg 45.7 vs 50.9, miss 0.395-0.400
  vs 0.364). Leave `--spec-draft-n-ubatch` at default.

## 4. THE FIX (no engine changes)

**`--moe-cache-mib 4096` restores two-layers prefill with the draft loaded.** The
threshold matches the GPU-room math exactly: two-layers + full cache fits iff cache ≤
~4190 MiB (room 4193 MiB); 4608 does not fit, 4096 fits by ~97 MiB. Measured (fix2
sweep, dev native build, draft cell, pinned config):

| --moe-cache-mib | plan | compute lent | 8k med t/s | 32k med t/s | tg med t/s | miss_rate |
|---|---|---|---|---|---|---|
| 5807 (current) | one-layer | 2977 MiB | 1014.4 | 1107.8 | 51.4 | 0.350 |
| 5207 | one-layer | 2977 MiB | 1010.6 | 1108.1 | 50.3 | 0.358 |
| 4608 | one-layer | 2977 MiB | 1009.2 | 1109.2 | 47.9 | 0.373 |
| **4096** | **two-layers** | **4605 MiB** | **1069.5** | **1205.8** | **50.9** | **0.364** |
| 3584 | two-layers | 4605 MiB | 1068.6 | 1205.3 | 48.2* | 0.372 |

\* one decode run was a transient outlier (tg 17.2; b/c 53.8/48.2).

Result: prefill drop vs plain shrinks from **−12.6%/−16.6% (8k/32k) to −7.6%/−9.3%**;
prefill 1014 → 1069.5 t/s (8k) and 1108 → 1205.8 t/s (32k); device time on main prefill
ubatches 3178 → 2862 ms at constant 6599 nodes (plain: 2731 ms); miss rate 0.350 → 0.364
(+1.4 pp); decode tg and ~90% draft acceptance unchanged. Going below 4096 buys no
prefill (1068.6 vs 1069.5) and only raises the miss rate — 4096 is the largest cache
that still fits two-layers = smallest cache sacrifice.

fix3 confirmed the ubatch lever backfires (table in §3; leave
`--spec-draft-n-ubatch` at its default 512).

## 5. Residual is architectural

The remaining **−7.6% (8k) / −9.3% (32k)** matches the draft's own full-prompt pass:
at the best config the 8k added prefill time is +0.38 s per request vs the draft
catch-up 0.35 s per request (2095 ms / 6 requests). The memshare experiment proved the
catch-up cannot be skipped without breaking the draft (separate-KV design; the hybrid
memory has no shared-KV path), and batching the draft's prompt ingestion is blocked at
API level (no PREFILL process type in `llama_process`, llama-context.cpp:6131-6137).
Further recovery requires an engine redesign of the draft's prompt ingestion.

## 6. Environment notes

- **/tmp is a tmpfs** and our scratch trees there tax **MemAvailable** — the exact
  number the io-engine planner reads (io-engine.cpp:1928 → llama-moe-cache.cpp:5372 →
  :665-690). Keep scratch on disk (not tmpfs) or cap the tmpfs; tmpfs Shmem is
  unreclaimable and not credited in MemAvailable.
- **Swap refills from other sessions' activity** (each server run's model load pushes
  cold pages to swap; they return only when touched). A full swap causes erratic
  2-3x device-time evals (page-in stalls) — re-measure if numbers look erratic;
  MemAvailable can look healthy while swap is full.
- RAM cleanup restored OOM stability (zero retries across the fix3 matrix; ub4096
  which OOM'd 3x pre-cleanup now starts cleanly).

## Evidence tables

The fix2 sweep table (§4) and the fix3 cell table are reproduced verbatim in
gpu-window/draft-prefill/fix2/summary.md and fix3/summary.md; raw logs and responses in
the same directories (server-sweep-*.log, server-fix3-*.log, resp-*.json).
