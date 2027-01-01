# Output-layer token preselection (M3a) — full results report

Branch: `preselect-m3a`, based on `origin/9060xt-guides` (guide branch, engine identical to
main @ 0896688). Date: 2026-12-30. Measured on: RX 9060 XT (gfx1200, 16 GB, Resizable BAR on),
Ryzen 9 5900X, 78 GB RAM; engine = reveries fork @ 0896688 + delta-net.patch (benches) —
this patch also applies cleanly to the plain engine without delta-net.patch.

Contents of this directory:
- `preselect-m3a.patch` — the code (17 files, ~1,330 diff lines). Apply on top of the fork
  engine (vanilla llama.cpp b13449 + llama.cpp.patch); verified to reproduce the development
  tree exactly when applied after delta-net.patch, and to apply cleanly without it.
- `REPORT.md` — this report.
- `LOG.md` — raw session log (authoritative record, append-only).
- `B5-M3-INTEGRATION.md` — design document, revisions 1–14 (format contract, engine rule,
  architecture decisions, all file:line evidence).

## What the patch is

Decode-time output-layer token preselection for the NemoChonk Nano model:

1. **Load-time sidecar** (`LLAMA_PRESELECT=1`, `LLAMA_PRESELECT_DIR=<dir>`): a 4-bit
   rotated copy of `output.weight` (262,144 rows × 3,072 cols → 403 MB codes + 1 MB scales
   + 1 MB per-row sigma), built by `tools/preselect-bench/copy_builder.cpp` (base Q8_0),
   `fitq5_copy_builder.cpp` / `fitq4_copy_builder.cpp` (FITQ files, whose output weights are
   prism.hadamard-folded). A `source.txt` manifest (type/shape/byte-size) is verified at
   load; a mismatched sidecar fails loudly (server exit 1).
2. **In-graph custom op** `nemochonk_preselect` (HIP + CPU fallback, fixed launch sizes,
   replay-recordable): rough scores = 4-bit copy @ turn(x); candidate rule
   `collected[r] = rough[r] + 5·sigma[r]·‖x‖ >= rough.max() − 3.0`; output = fixed-cap
   (4096) id list + count. The turn transform (sign flips + Hadamard/32 + mean-projection)
   is orthogonal, so rough and exact live in the same domain. For folded (FITQ) weights the
   op consumes `build_hadamard_input` output, shared with the rescore via the engine's
   transform cache.
3. **Exact rescore of candidates only** (`build_output_preselect`): row 0 (+16 first rows
   for FITQ) computed exactly, candidate rows via `ggml_mul_mat_id` /
   `ggml_internal_fitq_rows`, everything else −INFINITY. Non-candidate rows are guaranteed
   irrelevant for the allowed samplers (see gate below).
4. **Sampler-safety gate** (per request, batch-wide AND): preselect active only for
   greedy (temp 0), near-greedy (top_k==1), or the min-p envelope
   (min_p ≥ e^−3 ≈ 0.0498, min_keep==0, top_p disabled, no bias/grammar/mirostat/penalties/
   xtc/top_n_sigma/dynatemp/probabilities). Everything else falls back to the full layer
   with a once-per-request reason log. `LLAMA_PRESELECT_FORCE=1` overrides (benchmarks only).
5. **Check mode** (`LLAMA_PRESELECT_CHECK=1`): per-eval bit-exact comparison of part vs
   full logits over rescored positions + list-overflow warning. Requires replay=off
   (see scheduler note below). `LLAMA_NODE_TIMING=1` adds per-eval node/host/device timing.

## Headline results (decode, plain, temp 0, unique-prose payloads, medians of 3+)

| Configuration | 8k | 32k | 128k | Verdict |
|---|---|---|---|---|
| Base 8-bit, preselect OFF → ON | 38.98 → 40.70 t/s | 38.20 → 39.88 | 37.31 → 38.94 | **+3.9–4.4% at all contexts** (~1.05 ms/tok) |
| FITQ-5, OFF → ON | 47.51 → 47.61 t/s | — | — | +0.2%, within noise (compute-bound gemv) |
| FITQ-4, OFF → ON | 50.19 → 49.44 t/s | — | — | **−1.5%, measurably negative** (compute-bound) |
| Base + MTP draft, OFF → ON | deltas −0.5…−2.0% | — | — | noise; output layer amortized over ~3 tokens/eval |

Interleaved OFF/ON A/B (drift-controlled, 4 strictly alternating pairs, clocks/temps
recorded): paired deltas 1.048 / 1.065 / 1.035 / 1.050 ms → **mean 1.050 ms, std 0.012**.
An earlier 1.405 ms device-time delta was shown to be clock-drift contaminated.

**Preselect does not stack with FITQ weights** — their gemv is compute-bound, not
bandwidth-bound. It pays only on the base Q8_0 output layer (856 MB → 403 MB rough read).

## Validation evidence

- **Candidate coverage**: 0 misses / 512 real hidden states at margins 5, 7, 9, 12, 16 —
  for the base sidecar and both FITQ sidecars (rule V and engine rule E). "Miss" = a row
  within 3.0 of the true best logit absent from the candidate list. List stats (margin 5,
  base): mean 13.1, p50 1, p99 240, max 1059 (CAP 4096 = 4× headroom; CAP cost measured
  flat within noise, so 4096 kept).
- **Bit-exactness**: GPU candidate lists bit-identical to the CPU reference (0 set
  differences / 512 vectors); in-engine check mode 66/66 + 64/64 + 64/64 + 48 evals across
  base/FITQ-5/FITQ-4 configs, mismatches=0 maxdiff=0; coherent completions in all smokes.
- **Replay**: temp-0 fixed prompt, replay=on vs replay=off → generated tokens identical
  (16/16 ids), no capture errors.
- **Gate matrix**: min_p=0.05/temp=0.8/top_k=40/top_p=1.0 ALLOWED (16/16 bit-exact);
  min_p=0.01, min_p=0+temp>0, top_p=0.95, logit_bias, mirostat, fork defaults → BLOCKED
  with reason logs; temp=0 ALLOWED; FORCE escape hatch verified.
- **Sidecar safety**: wrong-sidecar load fails loudly with a manifest-mismatch error.

## Performance-analysis conclusions (gap investigation)

- Engine native Q8_0 output gemv: 3.053 ms/word (real weights); wired ON subgraph in
  isolation: 1.597 ms (op ~1.53 + rescore 0.069). GPU saving fully realized in-engine
  (dev-time delta matches harness prediction within drift).
- Per-node host overhead refuted (~4.1 µs/node; the 11 extra ON nodes cost ~45 µs).
- Residual ~0.14 ms/tok = extra ON-arm host work outside graph_compute (measured,
  operation unidentified — sampling/scheduler candidates); remaining ~0.2 ms is drift/noise.
- Scheduler discovery: any registered eval callback (check mode, ZERO_COUNT, DUMP_HEAD,
  MOESTATS) forces `ggml_backend_sched_compute_splits` off its async fast path into
  per-range syncs — host-serialized evals (~8 ms/eval). All callback-based measurement
  patches carry this cost; bench numbers above were taken with callbacks off unless noted.

## Related results from the same optimization program (context)

- **FITQ production weights** (separate work, files not in this repo): 5-bit +29% decode
  (43.96 → 56.59 t/s), 4-bit +48% (65.21 t/s); held-out perplexity gates PASS
  (+0.104% / +0.28% vs the 0.5% rule). Prefill unchanged by FITQ (compute-bound).
- **Honest MTP** (unique prose, draft-copy=off): +16–22% over plain; best stack measured
  FITQ-5 + MTP + delta-net branch = 67.2 t/s @32k decode; MTP costs ~25–30% prefill
  (draft prefills too). Best plain prefill: delta-net 1,458 t/s @8k.
- **Zero-skip (down-projection sparsity) — NO-GO**: 82% exact zeros measured, but exact
  Q8_0 transpose is numerically impossible (block scales mix rows, maxrel 4.4–13.3), F32
  exact transpose is a net loss, skip-pattern bandwidth 131–142 GB/s vs 252–256 native,
  zero runs average 1.2–11.8 elements (no block-granular skip). Feasibility bench:
  `gpu-window/z0/` in the workspace.
- **Delta-net block kernel — negative**: path gated on S_v==128, Nano has S_v=64; forcing
  it corrupts completions. **Kernel-threshold sweep — no action** (paths at parity).
- **Expert-cache measurements (MOESTATS)**: steady-state miss 14.7% base, 10.2% FITQ-4,
  63.4% with draft head (4.3× — draft lookups mostly miss).

## Reproduction

1. Apply `preselect-m3a.patch` to the fork engine (after `llama.cpp.patch`; delta-net.patch
   optional for application — benches above were run with it applied).
2. Build sidecars with the tools in the workspace `tools/preselect-bench/`
   (`copy_builder.cpp` for base Q8_0; `fitq5_copy_builder.cpp` / `fitq4_copy_builder.cpp`
   for the FITQ files; `rough_candidates*.cpp` validators; `cand_bench.cpp` GPU pipeline
   bench). Sidecar dirs used here: base `b5a/`, FITQ-5 `b5a-fitq5/`, FITQ-4 `b5a-fitq4/`,
   each with `codes4.bin` (402,653,184 B), `scales4.bin`, `sigma4.bin` (1,048,576 B each)
   and a `source.txt` manifest. Binary sidecars are NOT committed (400 MB each).
3. Run: `LLAMA_PRESELECT=1 LLAMA_PRESELECT_DIR=<sidecar dir> [-lv 4]` plus
   `LLAMA_PRESELECT_CHECK=1` for bit-exact verification (replay=off), temp 0 or the
   min-p envelope for the gate to allow preselect.

## Known limits / pending decisions

- Preselect is decode-only (n_tokens ≤ 4); prefill always uses the full layer.
- List overflow (count > 4096) truncates silently today; never observed (max 2002 at
  margin 7 over 512 vectors); check mode warns. Recommended hardening: low-frequency host
  count poll flipping the gate (per-eval readback would break replay).
- The +0.14 ms/tok ON-arm host work outside graph_compute is unidentified.
- Captain decisions pending at capture time: FITQ-5 default adoption, FITQ-4 task
  spot-checks, upstream contribution (author contact required first).

---

## Update 2026-12-31 (repush preparation — staged for the captain's commit+push; nothing committed or pushed by the preparer)

Based on gpu-window/patches/REPORT-addendum-draft.md, updated with the latest results.
All facts from gpu-window/LOG.md and the session reports.

### Captain-review fixes (engine chunk) — verified

1. **FIX 1 — check-mode completeness metric**: per-eval count of required rows missing
   from the candidate list (`preselect-check: ... missing=M`). Verified at Mac-comparable
   scale: **10,373 positions / 25,685 required rows / 0 missing** over 12 prompts across
   10+ domains, 0 mismatches, maxdiff 0.0 (gpu-window/completeness-10texts/).
2. **FIX 2 — margin 7 default**: op margin constant 5.0 -> 7.0 in ggml-cuda internal-ops.cu
   and the CPU fallback in ggml-cpu/ops.cpp (kept in sync).
3. **FIX 4 — order-aware sampler gate**: the gate in tools/server/server-context.cpp parses
   the request's sampler chain and evaluates compatibility in order; the typical_p hole is
   closed. Curl matrix verified: (a) temp before min_p -> blocked; (b) min_p 0.05 before
   temp, top_p 1.0 -> allowed; (c) chain omitting min_p with temp 0.8 -> blocked;
   (d) default chain -> blocked (top_p 0.95); (e) temp 0 -> allowed.
4. **FIX 3 — overflow marking + full-layer recompute: STRUCTURALLY BLOCKED** (reported with
   code evidence, not implemented): the KV cache is a ring buffer with no position-granular
   rollback; server sampling happens in post_decode. Shipping config (4-bit sidecar,
   margin 7) never overflows in practice (max list 2002, 0 over CAP 4096); the 2-bit copy
   needs an overflow strategy before it is viable (20/512 lists over CAP 4096 at margin 7).

### Review point 6 — load-time copy build: COMPLETE

`load_tensors_preselect` do_build branch (src/llama-model.cpp) builds the sidecar at load
for **Q8_0 + fq4 + fq5** output weights (FITQ via the engine's own `ggml_fitq_to_float` +
per-row `output.scale`, exactly like the offline builders). No sidecar files needed.
Byte-identity verified against the file-built sidecars (fq5, fq4 and Q8_0 md5s all
identical — see gpu-window/LOG.md). Build times: Q8_0 7.0 s, fq5 8.9 s, fq4 8.6-8.8 s.
Smokes: no-DIR CHECK=1 runs mismatches=0 maxdiff=0 missing=0, coherent; DIR paths
unchanged; unsupported-type error path clean; inert without env vars.

### Review point 7 — branch hygiene: DONE (three-way split, refreshed v4)

The dev tree diff is split into THREE patches (classification + verification in
gpu-window/patches/SPLIT-NOTES.md):
- `preselect-m3a.patch` (= gpu-window/patches/preselect-m3a-v4-feature.patch) — 65,780 B,
  sha256 `cb751880c5a16dbae7ec5632ece1ce56232e027dfc0a80338ff10f2239e7fb87` — the clean
  engine feature (preselect op, loader incl. load-time build, wiring, M3c gate, check
  mode, margin 7, workspace). Byte-identical content to the previous v3 feature patch:
  zero-skip chunk 3 changed only zeroskip-category code.
- `zeroskip-experiment.patch` (added to this directory) — 40,494 B, sha256
  `56516aea6dbe262689ff6769560ab8a60d36b881d0a5d6a77660627cbc1c090c` — the zero-skip
  experiment (load-time copies, kernel + wiring, determinism fix), separate from the
  feature patch so the captain can decline it.
- `dev-measurements.patch` — 18,892 B, sha256
  `fb7f3084d8c9e4f4fbb75fd3f2c3e3bf5fb7404ab0f33ed5b883f8568c41ceca` — **NOT added to
  this branch** (dev-only per review point 7). The measurement code (ZERO_COUNT, DUMP_*,
  MOESTATS, NODE_TIMING, PRESELECT_DUMP_DIR, prefetch-prompt-min) lives in this separate
  workspace patch in gpu-window/patches/.

Verified on fresh reconstruction bases: feature alone applies exit 0 (0 failed hunks);
combined feature -> zeroskip -> measurement reproduces the dev tree with ZERO content
differences (only pre-existing .orig artifacts); feature+measurement without zeroskip
differs from the dev tree ONLY by zeroskip content; -fsyntax-only passes for all changed
.cpp files in both the feature-only and feature+zeroskip trees. Zeroskip alone fails on
exactly the 6 known structurally-embedded hunks; measurement alone on exactly the 2 known
embedded hunks (unchanged from the previous split).

### Zero-skip Z1-revised — chunks 1-3 results

- Chunk 1: load-time exact column-layout copies (bit-identical to the proven bench
  builder; zero storage overhead; wired set = 13 matrices with zero rate >= 60%).
- Chunk 2: kernel + graph wiring (decode-only, env-gated, inert by default).
- Chunk 3: **determinism fix PROVEN** — run-to-run identical FNV-1a hash sequences
  (3601 lines each, all matching); final interleaved A/B (6 pairs): **mean +0.281 ms/tok,
  std 0.039, all-positive** — borderline vs the pre-agreed 0.3 ms/tok rule => per the
  rule, zero-skip is not worth it on this hardware in its current form (~1.1% saving,
  +251 MiB VRAM, near-tie flips); the captain may weigh ~1.1% against the costs.
- **Full 8-bit stack measurement** (gpu-window/z0-wire/stack-ab/): plain 38.463 t/s /
  +preselect 40.181 t/s (+4.27%) / +zeroskip 38.895 t/s (+1.11%) / **BOTH 40.724 t/s
  (+5.55%, +1.443 ms/tok)**; additivity ratio 1.00 device-time (1.03 wall clock) — the
  stack adds up; VRAM D +621 MiB leaving only ~30 MiB free (tight but all runs
  completed coherently); token match vs plain: preselect 9/9 bit-identical, zeroskip
  0/9 (early deterministic near-tie flips, coherent texts).
- **Captain-harness task test** (his 310 questions, his harness and scoring, dev native
  build): the M3c gate **ALLOWED** his exact sampler chain (temp 1.0 / top_k 40 / top_p
  off / min_p 0.05 — the default chain applies MIN_P before TEMPERATURE and
  min_p 0.05 >= exp(-3)); 127 common questions, **127/127 bit-identical answers**,
  +0.0 points, no difference shown (first partial round; his protocol says decide after
  two complete rounds).

### Draft-head gain discrepancy — RESOLVED

The native cell reproduced the captain's run exactly: **38.98 plain -> 52.75 draft
(+35.3%)** vs his 38.98 -> 52.25 (+34.0%). Same absolute draft speed (~52-54 t/s native
vs Docker); the gain % differs because the native plain baseline is ~10-11% slower —
the baseline/build difference explains essentially all of the +34% vs +16-22% gap.
Secondary inflation factors (not the gap cause): draft-copy=on +110.5% (copied tokens
counted as generated), salad prompts +61-74% (verbatim regurgitation, 100% acceptance
runs). (gpu-window/draft-factors/summary.md.)

### mul_mat precision mechanism — CONFIRMED

The engine's quantized matmul path quantizes the F32 input activation to 8-bit per
32-block before the dot product (CPU: quantize_row_q8_0; GPU: quantize_row_q8_1_cuda at
mmvq.cu:1929) — both paths share the input form, so CPU and GPU agree. Full file:line
citations: gpu-window/z0-graph/mulmat-mechanism.md. Consequence: "bit-exact" claims are
part-vs-full on the SAME path (valid); vs exact F64 both paths deviate ~1-5% — the
zero-skip bit-exactness policy is framed accordingly.

### FITQ-negative explanation — corrected per the review

The FITQ arms' measured loss is explained by **file sizes**, not primarily
"compute-bound" (review point 1): the 4-bit FITQ layer is 403 MB — as large as the
preselect copy, so nothing is saved and the measured -0.30 ms is the fixed cost of the
extra layer read; the 5-bit layer is 101 MB larger (+0.07 ms expected, +0.05 measured).
Consistency note: our preselect-alone measurement (38.463 -> 40.181 t/s, +4.27%) matches
the captain's M3d native numbers (38.98 -> 40.70, +4.4%).

### Patch inventory (current)

- `preselect-m3a.patch` — 65,780 B, sha256
  `cb751880c5a16dbae7ec5632ece1ce56232e027dfc0a80338ff10f2239e7fb87`
- `zeroskip-experiment.patch` — 40,494 B, sha256
  `56516aea6dbe262689ff6769560ab8a60d36b881d0a5d6a77660627cbc1c090c`
- (workspace only, NOT in this branch) `dev-measurements.patch` — 18,892 B, sha256
  `fb7f3084d8c9e4f4fbb75fd3f2c3e3bf5fb7404ab0f33ed5b883f8568c41ceca`
- Full classification + verification: gpu-window/patches/SPLIT-NOTES.md; raw session
  record: this directory's LOG.md (= gpu-window/LOG.md).

### Open items for the captain

- FIX 3 (overflow marking + full-layer recompute) remains structurally blocked (KV ring
  buffer); the 2-bit copy needs an overflow strategy before it is viable.
- Zero-skip: implemented and measured (chunks 1-3 + full stack); per the pre-agreed rule
  the saving (~+0.28 ms/tok alone, +5.55% stacked) is borderline — captain decision on
  whether to keep the experiment patch or decline it.
- This update is staged for the captain's commit+push; the preparer committed and pushed
  nothing.

### Update 2026-12-31 (2): draft prefill degradation

Full consolidated write-up: `DRAFT-PREFILL.md` (this directory). Headline numbers:

- Same-config draft prefill drop: **−14.6% native / −6.7% Docker** (the old 25-30%
  figure was a cross-config artifact).
- Root cause is **GPU memory, not host RAM**: with the draft loaded, the two-layers
  prefetch plan + the pinned 5807 MiB expert cache no longer fits in GPU free memory
  (room 4193 < 5807 MiB), so the planner keeps one-layer prefetch. Host-RAM relief
  (our /tmp tmpfs cleanup, MemAvailable 50.1 -> 59.8 GiB) restored OOM stability but
  did NOT change the plan or the drop.
- **The fix (no engine changes): `--moe-cache-mib 4096`** restores two-layers prefill
  (threshold matches the GPU-room math ~4193 MiB): drop shrinks to **−7.6% (8k) /
  −9.3% (32k)** vs plain; miss rate 0.350 -> 0.364; decode tg and ~90% draft
  acceptance unchanged. Larger `--spec-draft-n-ubatch` backfires (plan falls back to
  one-layer) — leave it at default.
- The residual −7.6%/−9.3% is **architectural**: the draft must re-process the whole
  prompt (separate-KV design; memory sharing proven incompatible — acceptance
  90% -> 35-48%, decode −25% in a scratch experiment; batching blocked at API level,
  no PREFILL process type in llama_process). Further recovery needs an engine
  redesign of the draft's prompt ingestion.
- Environment notes for future benches: keep scratch off the /tmp tmpfs (it taxes
  MemAvailable, which is what the planner reads); swap refills from other sessions
  cause erratic runs — re-measure if numbers look erratic.

### Update 2026-12-31 (3): captain's second review — decisions and corrections

From `origin/9060xt-guides` @ 4c697c7 (`9060xt/REVIEW-preselect-m3a.md`, second
review). Decisions:

- **Preselection: works, but only with 8-bit weights and no draft head** (+4.3%,
  same bits). With the draft head or FITQ: −2.0 to +0.2% → leave it off there.
- **Zero-skip: dropped** (+1.1% alone, ~250 MiB, 9/9 texts change). Note: the
  earlier "+5.55% stacked" figure includes 4.3 points of preselection.
- **Block kernel: dropped** (3–15% slower with Nano's 24 heads).
- **`prefetch-prompt-min` stays 2,048; `--spec-draft-n-ubatch` stays 512** (set by
  hand — the real default is the model batch size 4,096, arg.cpp:4336).
- **`--moe-cache-mib 4096` is not the final answer: leave the cache size open.**
  A set size is kept first and forces the one-layer fallback; an open size tries
  two layers first. Full corrections list in `DRAFT-PREFILL.md` §7, including: the
  draft head's 1,716 MiB are its own experts; the overflow fallback is not
  "structurally blocked" (only the output layer reruns from the kept hidden state;
  only matters for a 2-bit copy); the memory plan does not count the
  preselection's ~390 MiB copy; test versions should be built in Docker (ROCm
  7.2.1) — the native 7.15 build is 10–11% slower and `replay` brings nothing
  there; and the M3d table's smaller draft-prefill drops (6.6/4.4/3.8%) are
  unexplained because that log names neither cache size nor draft ubatch.

Captain's order (in progress on the PC): 1) FITQ-5 task-test, two rounds, Docker;
2) FITQ-5 + draft at `--ctx-size 262144` with the cache size open, ubatch 512 vs
4,096 — prefill at 8K/32K/64K, decode, and the `same as:` line (running now,
gpu-window/review2-opencache/); 3) preselect +4.3% re-measured in Docker (only if
the 8-bit no-draft setup is wanted); 4) a continuing chat of 60K+ tokens —
`prompt_n` and wait per turn; 5) the delta-net patch quality test.

### Update 2027-01-01: review-2 order item 2 results (cache size open, ctx 262144)

Measured per the captain's order (FITQ-5 + draft head, `--ctx-size 262144`, NO
`--moe-cache-mib`, Docker `reveries:main-0896688`, ubatch 512 vs 4096, plus
no-draft reference arms; payloads calibrated via `/tokenize` to 8000/32000/64000
tokens ±1% with disjoint regions, one fresh server per unit). Full write-up:
`gpu-window/review2-opencache/SUMMARY.md` on the PC.

- **Open cache size keeps two-layers prefetch with the draft loaded** in all
  units — the captain's hypothesis confirmed. Auto picks: 4624 MiB (ub512),
  4090 MiB (ub4096), 6915 MiB (no draft).
- Reading t/s (medians of 3): plain 1359/1355/1331 at 8K/32K/64K; ub512
  1252/1281/1258; ub4096 1262/1295/1272. **Draft prefill drop vs plain: −7.9/
  −5.4/−5.5% (ub512), −7.2/−4.4/−4.4% (ub4096)** — better than the pinned-4096
  configuration, with no hand-set size.
- ub512 vs ub4096 near parity (READ +1-1.5% for 4096, WRITE +1-2% for 512, inside
  noise). The earlier ub4096 backfire was the PINNED cache size, not ub4096.
- Writing t/s: 61-72 with draft vs 54-56 plain (+13 to +29%).
- **Likely answer to the M3d mystery (correction #8):** M3d's smaller drops
  (6.6/4.4/3.8%) match this run's ub4096 arm (−7.2/−4.4/−4.4%; 32K matches
  exactly at 4.4%) — hypothesis: M3d used the default ubatch 4096 with an
  unpinned cache. Not proven (different build/weights/ctx).
- Method lessons: calibrate payload tokens via `/tokenize` (corpus density is
  3.5-4.8 chars/token, not 2.5); never use nested-prefix payloads in one server
  (prefix cache makes `prompt_n` count only new tokens); warmup prompt must be
  distinct from all measured prompts.

### Update 2027-01-01 (2): review-2 order items 1, 4, 5 complete

**Item 1 — 310-question task test, two rounds, Docker `reveries:main-0896688`, no
draft, ctx 262144, cache size open** (protocol: `9060xt/task-test/README.md`;
raw results on the PC in `~/opt/nemochonk/task-test/`). 620 answers per file:

| file | right (r1, r2) | tok/s | together vs base (95% range) | verdict per the pre-fixed rule |
|---|---|---|---|---|
| base (8-bit) | 460 (228, 232) | 42.1 | — | reference (knowledge 353/420, facts 107/200 — inside the API reference range) |
| FITQ-5 | 450 (227, 223) | 53.8 | +1.6 (−0.3 to +3.7) | **good enough, use the file** |
| FITQ-4 | 456 (231, 225) | 59.1 | +0.6 (−1.6 to +2.7) | **good enough, use the file** |

Both FITQ files pass (range includes 0, upper end below 5). The facts lines are
the only unclear ones (upper end ≥5: fitq5 −3.5…+6.0, fitq4 −3.0…+5.5) → per the
rule, keep the larger file for facts and test code reviews next. FITQ-4 is closer
to base than FITQ-5 on the together line and faster. Cut-offs/empties: 1–2 per
file (limit 32,768 tokens incl. thinking).

**Item 4 — continuing chat at 60K+ history** (FITQ-5 + draft, cache open, Docker,
temp 0; `gpu-window/chat60k/`). Turn 1 feeds a 64k-token document: prompt_n
64,085, TTFT 50.9 s @1260 t/s. Turns 2–6 with history 64,134→64,570 tokens:
**prompt_n (re-read) = 53 / 142 / 21 / 148 / 141 tokens only**, TTFT 0.28–1.11 s,
wall 1.7–3.3 s per turn. At 60K+ history a continuing chat re-reads only the new
tokens — the prefix cache holds at 60k scale (extends the earlier 1,607-token
finding); no ~3 s/turn re-read cost.

**Item 5 — delta-net patch quality test** (`delta-net/GUIDE.md` step 3, script
`card/quality.sh`, BEFORE=`reveries:main-0896688` AFTER=`reveries:deltanet-c8db26f`,
CHUNKS=16, 72k held-out tokens, PPL 14.0; `gpu-window/deltanet-quality/work/`).
Rule: a mode passes if the whole 95% interval of its loss is below 0.005 nats/token.

| mode | loss, nats/token | 95% interval | same best word | verdict |
|---|---|---|---|---|
| noise (old build, ub 512) | 0.00000 | 0.00000 to 0.00000 | 99.99% | passes |
| native | 0.00000 | 0.00000 to 0.00000 | 99.99% | passes |
| skip (the default) | +0.00023 | −0.00111 to +0.00157 | 96.55% | **passes** |
| joined | −0.00017 | −0.00159 to +0.00125 | 96.60% | **passes** |

The delta-net patch shows no quality loss on this text; all modes pass with wide
margin. (Text PPL 14.0 is above the guide's preferred 2–8; hard text is more
sensitive to loss, and the noise row shows the measurement floor is ~0.)

**Order status:** items 1, 2, 4, 5 done; item 3 (re-measure the preselection's
+4.3% in Docker) is conditional on the captain wanting the 8-bit no-draft setup.

### Update 2027-01-01 (3): delta-net guide step 4 (replay) — works, and faster

Per `delta-net/GUIDE.md` step 4 (was "[not run]"); `gpu-window/deltanet-replay/`.

- **Part A (logits):** `llama-perplexity` on the delta-net image, ctx 4096,
  `--chunks 8`, replay on vs off → saved logits **bit-identical** (`cmp` clean),
  PPL 15.2329 ± 0.38229 in both.
- **Part B (draft server):** delta-net image + FITQ-5 fixed weights + draft head,
  cache size open, ctx 262144, temp 0, three calibrated 8k prompts × 256 tokens →
  answer texts **identical** with replay on and off in all three runs; writing
  speed median **71.15 t/s with replay vs 63.85 without (+11.4%)** (per run
  +8.4 / +10.3 / +14.4%). The guide's "best sign that it works is speed" holds.

The delta-net patch's kernels record and replay correctly. All open items in the
delta-net guide are now closed (step 3 quality passes, step 4 replay works and is
faster, step 5 block kernel settled as slower).

### Update 2027-01-01 (4): partial results — overflow fallback implemented and verified; CAP chunk code-complete but unverified

**Overflow fallback (env-gated `LLAMA_PRESELECT_FALLBACK=1`, inert by default) —
implemented and VERIFIED.** Design: `PRESELECT-FALLBACK-DESIGN.md` (rev 2). The
preselect op's count row already signals overflow (`ids[0] > CAP` — the atomicAdd
happens before the CAP check), so detection needed no kernel change. The hook is
post-eval in the logits extraction block (llama-context.cpp), replay=on safe; on
overflow it recomputes that token's FULL output-layer logits on the host CPU from
the kept hidden state and patches the logits row before sampling. KV cache
untouched (captain review-2 correction #4).

Verification (forced overflow via a temporary margin-1000 recompile, since
reverted; records in `FALLBACK-FITQ-TEST.md`):
- Q8_0: with fallback, temp-0 output EXACTLY equals the no-preselect plain run;
  without fallback, garbage (silent-drop bug reproduced). Margin-7 inertness
  confirmed (preselect+fallback identical to preselect-only).
- FITQ-5 (fixed-weights=fixed-5bit.gguf, 194 tokens): fallback output
  byte-IDENTICAL to the no-preselect reference (194/194); no-fallback control
  diverges; ulp vs the GPU full-layer reference: median 6.68e-06, max 7.02e-03,
  ZERO argmax flips.

**Cost finding (revises the 2-bit plan):** at a forced 100% fire rate the CPU
recompute costs ~1.67 s/token — at the 2-bit margin-7 fire rate (~4%, 20/512
lists over CAP 4096) that would amortize to ~67 ms/token and collapse decode.
Fix: the observed 2-bit m7 list maximum is 24,931, so raising CAP to 32,768
covers it with ~30% headroom and leaves the fallback as a rare safety net.

**CAP env chunk (`LLAMA_PRESELECT_CAP`, default 4096) — CODE-COMPLETE BUT
UNVERIFIED. Do not rely on it yet.** The plumbing is in place (host env reader,
select kernel takes `cap` as an argument, graph/check-mode/fallback all
env-aware; build current) but the implementing agent was interrupted mid-test:
its matrix runs showed repeated server-start failures under RAM pressure (full
swap, other sessions active). Orchestrator spot-check: default-env server starts
and loads the model fine; end-to-end default-behavior identity NOT yet verified.
Next session must run the default-unchanged smoke and the CAP=64 fallback-fire
test before this chunk is trusted.

**Patch inventory:** `preselect-fallback-cap-experiment.patch` (25,689 B, sha256
4fcc33268d1d97077a5fb99d0a17e3c7da0cf4e07382cb83216f4807e5221b46, 7 files)
contains BOTH the verified fallback and the unverified CAP chunk (they share
files). It applies on top of preselect-m3a-v4-feature.patch +
zeroskip-experiment.patch + dev-measurements.patch; reconstruction verified
byte-identical to the dev tree (all four patches exit 0, diff -r zero
differences). The fallback and CAP portions can be separated by hunk surgery
later if the captain wants the verified part isolated. The branch's older
`preselect-m3a.patch` copy is unchanged by this update (still the reviewed
version; its refresh relative to the v4 patches remains a pending captain
decision).
