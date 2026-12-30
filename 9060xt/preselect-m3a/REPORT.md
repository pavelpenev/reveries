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
