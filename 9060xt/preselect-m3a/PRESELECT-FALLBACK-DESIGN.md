# Preselect overflow fallback + 2-bit copy — design (rev 1, 2027-01-01)

Status: DESIGN ONLY. No code written yet. Implements the captain's review-1
point 3 idea as endorsed in review-2 correction #4 ("only the output layer has to
run again, from the kept last hidden state... It only matters for a 2-bit copy").
All code references are to the dev tree `bench/work/dev/src` (== pushed
preselect-m3a.patch v4 + zeroskip + measurement patches).

## 1. Problem

`nemochonk_preselect_select` (ggml/src/ggml-cuda/internal-ops.cu:1261-1274)
collects every row with `rough[r] + margin*||x||*sigma[r] >= best - 3.0` into a
fixed CAP=4096 list via `atomicAdd`. When more than CAP rows qualify, the extra
row ids are dropped **silently and in random order** (atomicAdd order) — review-1
point 3: "a list over 4,096 rows is cut without notice, and which rows are lost
is random". Measured list lengths: 4-bit margin 7 max 2,002 (never overflows,
0 warnings over 10,373 positions); 2-bit Mac rounding margin 7: **20/512 lists
over CAP, max 24,931** (gpu-window/b5a-2bit-mac/validation_512.txt); margin 5:
1/512 over, max 6,465. So the fallback is dead code at the shipping 4-bit config
and load-bearing only for a 2-bit copy.

## 2. Detection is already free

The count in `ids` row 0 increments for EVERY qualifying row (the atomicAdd
happens before the `pos < CAP` check), so **`ids[0][tok] > CAP` already signals
overflow** — no kernel change needed for detection. The check mode already reads
`preselect_ids` host-side after each eval (common/common.cpp:2466+, is_ids
branch) and tracks per-token counts.

## 3. Fallback design (captain's option iii)

Per decode eval (n_out <= 4 tokens), host side, env-gated
`LLAMA_PRESELECT_FALLBACK=1` (inert by default):

1. **Detect**: read the count row of `preselect_ids` (n_out int32) together with
   the logits the sampler already reads — no extra device sync. If
   `count[tok] > CAP`, token `tok` overflowed.
2. **Recompute**: recompute token `tok`'s FULL output-layer logits from the kept
   hidden state (see §4), replacing that token's row in the host logits buffer
   before sampling. The KV cache is NOT touched (review-2 correction #4: no
   rollback needed; only the output layer reruns). Non-overflowed tokens keep
   their part logits untouched.
3. **Marking**: the captain's NaN-in-row-0 idea (row 0 is always computed
   exactly, n_first=1) is an alternative for a no-host-sync design; with
   host-side detection before sampling it is unnecessary. Row 0 remains a useful
   canary either way.

## 4. Recompute options

- **(a) Host CPU full gemv** (recommended first): keep a D2H copy of the
  output-layer input hidden state per decode token (result_norm output, 3072
  floats = 12 KB/token — negligible vs the ~50 MB/ubatch copies the draft path
  already does), then on overflow run the full layer on CPU: hadamard transform
  (build_hadamard_input, deterministic butterfly) + full gemv. Native CPU
  supports both Q8_0 and the FQ types (ggml/src/ggml-cpu/fitq.cpp,
  ggml_cpu_fitq_rows, trait table ggml-cpu.c:430+), so FITQ weights work too —
  required, because the 2-bit use case is FITQ-5 files. Caveat: CPU vs GPU
  reduction order may differ in the last ulp; quantify with the existing check
  mode before relying on bit-exactness (the captain's bit-exactness policy is
  his pending judgment; the fallback never fires at 4-bit anyway).
- **(b) GPU one-off graph**: build {hadamard_input, full mul_mat} as a small
  graph and eval it for the overflowed token on the same backend — bit-exact vs
  the GPU full path by construction, but heavier code (graph construction,
  buffer allocation per overflow). Fallback if (a)'s ulp differences matter.

## 5. Cost

- Detection: ~16 B D2H per decode step, folded into the existing logits read.
- Hidden-state keep: 12 KB D2H per decode token (~0.6 MB/s at 50 t/s).
- Recompute: only on overflowed tokens. At 2-bit margin 7 that is ~4% of tokens
  (20/512); a CPU full gemv is 262,144x3,072 MACs (~0.8 GMAC) — multithreaded
  ~10-30 ms, i.e. ~+0.4-1.2 ms/token amortized at 4% fire rate. At 4-bit: never
  fires (measured 0/10,373), zero cost.

## 6. Test plan

1. Force overflow deterministically: env-override CAP to a tiny value (e.g.
   LLAMA_PRESELECT_CAP=64) or use the 2-bit copy at margin 7 (20/512 natural
   overflows). Verify the fallback fires exactly on the overflowed tokens.
2. Correctness: with LLAMA_PRESELECT_CHECK=1 beside the fallback, the patched
   logits must match `result_output_full` on the overflowed tokens (bit-exact
   for option (b); ulp-quantified for option (a)).
3. End-to-end: temp-0 texts identical to a no-preselect run over the same
   prompts (the fallback restores full-layer logits on overflowed tokens).
4. Speed: measure the amortized cost at 2-bit margin 7 (fire rate x recompute)
   and confirm 4-bit is unaffected (fallback never fires).
5. Replay on/off identical (the fallback is host-side; graph unchanged).

## 7. Then the 2-bit copy itself (separate chunk, after the fallback works)

- Builder exists: tools/preselect-bench/copy_builder_2bit_mac.cpp (Mac rounding,
  error 0.00613/value vs 0.01163 for the PC's 3-level rounding — reproduces the
  captain's table exactly).
- List data exists: gpu-window/b5a-2bit-mac/validation_512.txt (0 misses at m5
  and m7; m7 20/512 over CAP max 24,931 — handled by the fallback; m5 1/512 over
  max 6,465).
- Storage 201 MB vs 403 MB (4-bit); expected gain over the 4-bit copy ~+0.7
  ms/word (captain's calc: 8-bit total ~+7.5% instead of +4%, FITQ-5 ~+3.5%).
- Open question for the captain: margin choice for 2-bit (m5: 1/512 overflow,
  shorter lists; m7: 20/512 overflow, safer miss margin) — the fallback makes
  both safe, so m7 (the proven 0-miss margin) is the reasonable default.

## 8. Out of scope

- KV-cache rollback (explicitly not needed, review-2 correction #4).
- Changing the 4-bit shipping config (fallback is inert there).
- The sampler gate (unchanged; the fallback restores exact full logits, it does
  not widen the candidate rule).

---

## rev 2 (2027-01-01): IMPLEMENTED + VERIFIED, and a cost finding that revises the 2-bit plan

### Implementation status (dev tree, env-gated LLAMA_PRESELECT_FALLBACK=1)
- Hook: llama-context.cpp:3108-3135 (logits extraction block, post-eval, replay=on
  safe; explicit sched synchronize only when the env is set; inert otherwise —
  smoke A byte-identical to the pre-change reference).
- New plumbing: llm_graph_result::t_preselect_ids + getter (llama-graph.h, set in
  models/nemochonk.cpp); llama_preselect_fallback_recompute (CPU full gemv: Q8_0
  via quantize_row_q8_0 + vec_dot, FITQ via ggml_cpu_fitq_rows; lazy one-time
  855 MB D2H of output.weight if the buffer is not host-mapped).
- Detection as designed: ids row 0 count > CAP (CAP derived from the tensor,
  ne[0]-1), no kernel change.

### Verification (executor m3a-41, records in gpu-window/preselect-fallback/fitq-test.md)
- Q8_0 forced overflow (margin temporarily 1000.0): WITH fallback temp-0 output
  EXACTLY equals the no-preselect plain run; WITHOUT fallback = garbage (bug
  reproduced). Margin-7 inertness: preselect+fallback identical to
  preselect-only.
- FITQ-5 forced overflow (fixed-weights=fixed-5bit.gguf, 194 tokens): fallback
  output byte-IDENTICAL to the no-preselect reference (194/194); no-fallback
  control diverges; 194/194 fires. ulp vs GPU result_output_full: median
  6.68e-06, p99 4.79e-03, max 7.02e-03, ZERO argmax flips in 194 tokens
  (cause of the tail uncertain — hypothesis: CPU recompute quantizes the hidden
  state to Q8_0 while the GPU full path uses Q8_1, per the mul_mat mechanism
  finding). All margin swaps reverted to 7.0f, all-targets builds exit 0, no
  TEMP markers, no servers left.

### COST FINDING — revises the 2-bit plan (§7)
- At a forced 100% fire rate the CPU recompute costs ~1.67 s/token (tg 0.59 vs
  48.4 reference) — single-threaded full-layer gemv. At the 2-bit margin-7 fire
  rate (~4%, 20/512 lists over CAP 4096) that amortizes to ~67 ms/token —
  decode would collapse from ~48 to ~11 t/s. The CPU fallback is CORRECT but
  too slow as the primary overflow handler at m7 fire rates.
- But the same measurement gives the fix: the observed 2-bit m7 list maximum is
  24,931 (p99 6,865, mean 493). **Raising CAP from 4,096 to 32,768 covers the
  observed max with ~30% headroom** — the fallback then fires ~never even at
  2-bit m7, and its CPU speed becomes irrelevant (rare safety net only).
- CAP-raise cost analysis: ids tensor (CAP+1) x n_out int32 = 131 KB/token at
  32K (trivial); init memset 131 KB/token (trivial); select-kernel atomics scale
  with the actual count (max ~25K atomics ~ 25-50 us, acceptable); rescore cost
  scales with the actual list length, not CAP (max list 24,931 rows ~ 82 MB
  weight reads ~ 0.16 ms at VRAM bandwidth; p99 6,865 ~ 0.05 ms). The earlier
  CAP study (1024/2048/4096 flat within noise) only went to 4096; 32K untested.
- Revised 2-bit plan: (1) env-configurable CAP (default 4096 unchanged;
  LLAMA_PRESELECT_CAP=32768 for the 2-bit mode) — default behavior must stay
  byte-identical; (2) 2-bit rough copy + op (Mac rounding builder exists:
  tools/preselect-bench/copy_builder_2bit_mac.cpp); (3) fallback stays as the
  rare safety net for the unobserved tail (512 samples only — the true max could
  exceed 32K); (4) if the fallback ever fires often in practice, switch the
  recompute to the GPU one-off graph (design §4 option b, ~3 ms full-layer cost
  on GPU vs 1.67 s on CPU).
- Open for the captain: margin choice for 2-bit (m5: 1/512 over CAP-4096, max
  6,465 — fits even CAP 8192; m7: 20/512 over, max 24,931 — needs CAP 32K;
  both measured 0 misses on the 512 vectors). With CAP 32K both fit; m7 keeps
  the proven 0-miss margin.
