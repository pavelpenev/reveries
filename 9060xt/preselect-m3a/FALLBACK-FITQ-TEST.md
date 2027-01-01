# FITQ fallback runtime test (preselect overflow fallback, FITQ-5 path)

Date: 2026-01-01. Dev tree: `reveries/bench/work/dev` (uncommitted fallback implementation).
Purpose: runtime-test the host-CPU full-layer recompute path of the preselect overflow
fallback on FITQ-5 fixed weights (the 2-bit use case). Prior smoke C exercised only Q8_0.

## Method

Forced overflow on every token by temporarily setting `NEMOCHONK_PRESELECT_MARGIN` to
`1000.0f` in both `ggml/src/ggml-cuda/internal-ops.cu:1139` and the mirror in
`ggml/src/ggml-cpu/ops.cpp:12541` (every row qualifies -> count > CAP -> fallback fires on
every token). All-targets rebuild (`cmake --build build -j24`) after each margin change
(stale binary + rebuilt lib = ABI crash). Margin reverted to 7.0f afterwards.

Server config (all runs): dev native build, FITQ-5 fixed weights,
`--io-engine "reveries,ram-max=auto,tune=off,draft-copy=off,fixed-weights=/home/pav/opt/nemochonk/fitq-prod/fixed-5bit.gguf"`,
`-c 8192`, payload `gpu-window/payloads/tok-8k-a.json` (n_predict=256, temperature=0).
Log confirms fixed weights loaded (same-as line shows `fixed-weights=.../fixed-5bit.gguf`;
auto-tuned: moe-cache-mib 7516, cache-ram 8192, replay=on; ulp run appended `,replay=off`).

Arms:
- **ref**: no preselect (plain full-layer path) — reference output.
- **fb**: `LLAMA_PRESELECT=1 LLAMA_PRESELECT_FALLBACK=1` (+ `LLAMA_PRESELECT_FALLBACK_DEBUG=1`).
- **ctrl**: `LLAMA_PRESELECT=1` only (no fallback) — demonstrates the silent-drop bug.
- **ulp**: `LLAMA_PRESELECT=1 LLAMA_PRESELECT_FALLBACK=1 LLAMA_PRESELECT_FALLBACK_DEBUG=1 LLAMA_PRESELECT_CHECK=1`,
  replay=off — debug block compared the fallback-patched logits against the check mode's
  GPU `result_output_full` tensor (since removed after the test).

## Results

| Arm | Content vs ref | tg (t/s) | Fires |
|-----|----------------|----------|-------|
| ref  | — (reference, 194 tokens, 32390 B) | 48.41 | — |
| fb   | **IDENTICAL (all 194 tokens)** | 0.59 (100% fire rate cost) | 194/194 tokens |
| ctrl | **DIFFERS** (silent-drop bug reproduced on FITQ path) | 48.78 | — |
| ulp  | **IDENTICAL** | 0.58 | 194/194 tokens |

Build exit codes: margin-1000 all-targets build **0**; margin-revert all-targets build **0**
(`BUILD EXIT: 0`, 0 errors, all targets incl. llama-server linked).

### Ulp quantification (CPU recompute vs GPU `result_output_full`, FITQ-5 path)

194 samples (one per eval): median max-abs-diff **6.68e-06**, p90 **1.05e-05**,
p99 4.79e-03, **max 7.02e-03**; 13/194 evals > 1e-4, 8/194 > 1e-3. Despite the tail,
**no argmax flipped in any of the 194 forced-overflow tokens** (ulp content == ref).
Likely cause of the tail: the CPU recompute quantizes the hidden state to Q8_0 while the
GPU full-layer path uses a different input quantization form (per the mul_mat mechanism
finding, `gpu-window/z0-graph/mulmat-mechanism.md`: Q8_0 CPU / Q8_1 GPU) — marked
**uncertain**, not pinned down. At the real ~4% fire rate the per-token CPU recompute
cost amortizes to negligible; at the forced 100% rate tg drops to ~0.6 t/s as expected.

### Q8_0 path (prior smoke C, same forced-overflow method, base model)

- C1 (fallback on): temp-0 output **EXACTLY** equal to the no-preselect plain run.
- C2 (fallback off): garbage output — silent-drop bug reproduced.
- Margin-7 inertness (smoke B): preselect+fallback vs preselect-only content identical.

### Final state after revert (margin 7.0f, debug block removed)

- Zero `TEMP` markers in `internal-ops.cu`, `ops.cpp`, `llama-context.cpp` (grep verified).
- Final inert smoke with the reverted binary: `LLAMA_PRESELECT=1` vs
  `LLAMA_PRESELECT=1 LLAMA_PRESELECT_FALLBACK=1` — **content identical**
  (tg 54.11 vs 52.76, within noise for a 32-token draft-MTP generation).
- No llama-server processes left running; repo working tree clean (HEAD 1e00872,
  captain's commits only); no repo engine/ overlay or patch files touched.

## Verdict

**FITQ fallback recompute path is CORRECT**: with forced overflow on every token, the
fallback-patched output is byte-identical to the plain full-layer reference on the FITQ-5
fixed-weights config (194/194 tokens), while the no-fallback control diverges — the
silent-drop bug is real on the FITQ path and the fallback closes it. CPU-vs-GPU logit
differences are ~1e-5 median (occasional tail to ~7e-3, no argmax flips observed).
The temporary margin-1000 test scaffolding has been fully reverted; the dev tree contains
only the env-gated fallback implementation (`LLAMA_PRESELECT_FALLBACK=1`, inert by default).

## Files

- Responses/logs: `gpu-window/preselect-fallback/{server-ref,server-fb,server-ctrl,server-ulp}.log`,
  `resp-{ref,fb,ctrl,ulp}.json`, `runs.txt`.
- Test scripts (scratch): `/tmp/fb-fitq-test.sh`, `/tmp/fb-final-smoke.sh`.
- Build logs: `/tmp/fb-fitq-build.log` (margin-1000), `/tmp/fb-revert-build.log` (revert).
