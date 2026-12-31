# Zero-skip second matrix — design note (B1 follow-up, 2026-12-30)

Status: GO decision made (B1 measured 82.14% exact zeros in down-projection inputs).
This note scopes the implementation. Captain decision pending on prioritizing it over
the residual B5 (two-tier output layer).

## Measured facts (B1, native patched build, replay=off, unique-prose decode)
- 82.14% of down-projection input values are EXACT zeros (758,977,452 / 924,057,600).
- Per-layer range 56.7% (layer 39) to 88.6% (layer 37); most MoE layers 77-88%.
- Activation is LLM_FFN_RELU_SQR (squared ReLU) — zeros are exact by construction.
- Two input tensors observed: routed MoE (ffn_moe_relu_sqr-<il>, 31,076,352 values/sample)
  and dense/shared (ffn_sqr(relu)-<il>, 13,479,936 values/sample).
- Guide §5.4 potential: ~370 MB/word routed (1.2 ms) + shared experts/dense layers
  535 MB/word in 8 bits (1.3 ms) — up to ~2.5 ms/word total ≈ +10% on 44 t/s base,
  +7% on FITQ-5, +5% on FITQ-4 (word times 22.7/17.7/15.3 ms).

## What the kernel must do
The down projection reads the activation vector a (n_ff values per expert-token) and
the weight matrix W_down. With 82% zeros in a, a column-major (or block-sparse) layout
of W_down lets the kernel skip columns whose a-value is zero:
- Store W_down transposed (by input column) so each column's weights are contiguous.
- Kernel iterates columns; if a[j] == 0, skip reading W_down[:, j] entirely.
- Block scales still read (~6% of matrix per guide).
- Prompt (prefill) path must read the same layout — batch tokens share columns
  differently; the skip decision is per (expert, token, column), so prefill benefits
  less (each column is nonzero for some token in the batch). Guide: "the prompt kernel
  has to read that layout too" — design for decode first, keep prefill correct.

## Layout change scope
- Weight loading: transpose down_exps at load (or store pre-transposed in a converted
  GGUF — but that changes the model file; prefer load-time transpose into a scratch
  buffer, or a lazily-built transposed copy in RAM like the expert cache does).
- VRAM/RAM cost: a transposed copy of all down matrices doubles down-weight storage
  unless the original is freed. Down matrices are ~half of expert weights.
  Alternative: keep ONE copy, stored column-major from the start (load-time transpose
  in place during upload to the expert cache).
- FITQ interaction: fixed-weights (FITQ) quantizes the same matrices — the transposed
  layout must compose with FITQ codes (fq types are block-based; transposing changes
  block structure!). This is the hard part: FITQ blocks are along rows; a column-major
  layout re-blocks. May need FITQ re-run with transposed moments, or apply zero-skip
  only to non-FITQ (base 8-bit) weights first.

## Milestones
- Z1: decode-path zero-skip kernel for the DENSE/shared down matrices (never paged,
  simplest, 535 MB/word in 8 bits — the bigger half of the prize per guide).
  No expert-cache interaction, no FITQ interaction if done on base weights first.
- Z2: measure on base 8-bit: expect up to ~1.3 ms/word (~+6% on 44 t/s).
- Z3: routed MoE down matrices (expert cache interaction, paging).
- Z4: FITQ composition (re-block or re-run FITQ on transposed layout).
- Z5: prefill path correctness + benefit measurement.

## Risks
- FITQ block structure vs transposed layout (Z4) may force a FITQ re-run (~1.5 h, cheap
  now that moments are cached) or limit zero-skip to base weights.
- Memory bandwidth saved only if the kernel actually skips reads (column granularity
  vs warp granularity: a warp reads 32 consecutive columns — skip granularity must
  match; with 82% zeros, runs of zeros are long, so column-block skipping works).
- Replay recording: data-dependent skips inside the kernel are fine (fixed launch
  size, skip inside), but the graph must not change shape.

## Recommendation
Start at Z1 (dense/shared, base weights): smallest scope, biggest single prize,
no cache/FITQ interaction. Measure, then decide Z3/Z4.

---

# Z1-revised (2026-12-30, exact layout)

Status: DESIGN ADDENDUM ONLY - no engine code written. Supersedes the Z0 NO-GO verdict for
the exact layout (the Z0 failure was re-QUANTIZED transposes, a different and numerically
broken layout). Basis: the z0-exact feasibility bench (gpu-window/z0-exact/, tool
tools/preselect-bench/zeroskip_exact_bench.cpp) implemented the captain's review point 3
layout verbatim and measured GO on both matrix shapes. Captain's priority note (review
section 3): "Low priority" - record it; the design below is preparation, not a commitment.

## 1. Layout spec (exact column-major, zero overhead)

For a Q8_0 down matrix of shape [K, M] (K = input dim = ne[0], M = output rows = ne[1]),
this fork's block_q8_0 = {ggml_half d; int8_t qs[32]} (SCALE FIRST, 34 B/block):

- values_col[k*M + m]  int8   original quantized value of input column k, output row m
- scales_col[b*M + m]  fp16   ORIGINAL block-scale bits of block-column b = k/32, row m
                              (verbatim bit copy - no numeric conversion, no re-quantization)
- total = K*M + (K/32)*M*2 = K*M*34/32 bytes == original Q8_0 size EXACTLY (measured
  overhead +0.0%). Pure reordering: every weight keeps its exact value AND its exact scale.
- Verified bit-exact on host: dequantized copy vs original, memcmp -> 0 of 37,748,736
  (dense blk0) and 0 of 12,582,912 (shared blk3) values differ.
- Build at load time: port of the zeroskip_exact_bench builder into the model loader,
  analogous to the preselect load-time build that just landed in llama-model.cpp
  (load_tensors_preselect do_build branch): env-gated e.g. LLAMA_ZEROSKIP=1, pulls each
  dense/shared down matrix's raw bytes to host, reorders to the column layout, uploads.
  Self-verifying by construction (built from the loaded weight); original row-major
  tensors can be freed after conversion (one copy, no doubling).

Matrix inventory (Z0, base model, all Q8_0):
- 4 dense  blk.{0,1,38,39}.ffn_down.weight        [12288, 3072]  40,108,032 B each
- 28 shared blk.<il>.ffn_down_shexp.weight        [4096, 3072]   13,369,344 B each
- total 534.8 MB/word; skippable (322.1 MB, 60.2%) at measured zero rates:
  dense 69.8/86.3/79.9/57.6% (layers 0/1/38/39), shared mean 54.6% (range 18-85%).

## 2. Kernel design (measured constraints)

Proven in the z0-exact bench (arm b3, the best arm):
- Nonzero-column index per token: device-side scan of the K activation floats -> sorted
  int32 list of nonzero k (plus per-chunk offsets). Negligible cost (K <= 12288).
- Cooperative column reads: grid = (M/RROW) x S_SPLIT blocks (RROW=1024, S_SPLIT=32
  measured best; RROW must divide M=3072). Each block handles a row-range AND a contiguous
  chunk of the sorted nonzero-k list; per nonzero k the block's warps read RROW contiguous
  bytes of that column (values_col[k][row-range]) - NO scattered 32-B sector reads
  (that variant measured 43 GB/s - bandwidth killer). Scales re-read from global per
  (k, row); the scales tensor (2.4 MB dense / 0.8 MB shared) fits in L2.
- Two-stage reduce, split by the nonzero-k LIST (not block-columns): stage 1 writes
  partials[(r*S_SPLIT + s)][row-in-range] (size M*S_SPLIT floats, NOT nb*M - the b-split
  partials tax kills the shared shape at typical zero rates); stage 2 reduces over the
  S_SPLIT chunks with few atomicAdds (24K total, negligible).
- NO atomicAdd cross-block reduce: the single-stage atomicAdd variant measured 3-7x
  SLOWER than full gemv (atomic serialization on the M output rows).
- Fixed launch sizes for replay: grid = (M/RROW) x S_SPLIT is data-independent; the skip
  decision happens INSIDE the kernel via the per-token index - graph shape never changes.
- Measured (RX 9060 XT, vs engine-native full gemv 256/252 GB/s):
  dense blk0 z=69.4%: 37.1 us (397 GB/s effective) -> saves ~119 us (76%);
  dense blk0 z=58.9%: 45.1 us -> saves ~111 us (71%);
  shared blk3 z=83.7%: 18.8 us -> saves ~34 us (65%);
  shared blk3 z=55.0% (typical): 27.0 us -> saves ~26 us (49%).
- Correctness: weights bit-exact; gemv outputs differ from the native kernel by float
  summation order only (maxrel 5.7e-5..2.7e-3 vs F64; b3-vs-arm(a) maxabs ~1e-6..4e-5).

## 3. Graph wiring plan

- Where: dense `l.ffn_down` declared at models/nemochonk.cpp:209 (shape {n_ff, n_embd}
  = {12288, 3072}), consumed at :325 via build_ffn; shared `l.ffn_down_shexp` declared at
  :226 ({n_ff_exp, n_embd} = {4096, 3072}), consumed at :496-503 via build_shared ->
  build_ffn. The down gemm is `build_lora_mm(down, cur)` (llama-graph.cpp:2512) ->
  `ggml_mul_mat_ext` (~:2053).
- Change: when LLAMA_ZEROSKIP=1 (and the matrix is Q8_0 with the column-layout copy
  built), swap the weight tensor for its column-layout copy and route the down gemm
  through a new custom op (same pattern as the preselect op: ggml_custom/_inplace with
  fixed args {values_col, scales_col, activation, index}), env-gated, inert by default.
  The op takes the activation vector + the per-token nonzero index as inputs.
- Expert cache: CONFIRMED no interaction - llama-moe-cache.cpp only pages
  {ffn_gate_up_exps, ffn_gate_exps, ffn_up_exps, ffn_down_exps} (routed). The dense
  ffn_down and shared ffn_down_shexp are plain model tensors, never paged.
- Prefill: decode-first. Batch tokens share columns differently (skip is per
  (token, column)); keep prefill on the original row-major layout (the mul_mat_ext path)
  or prove correctness with a batch-union index - design decision deferred to
  implementation, flagged as an open question.

## 4. Verification plan

(a) In-graph sustained-bandwidth test FIRST (the open question from the bench): can a
    real engine graph sustain the 268-414 GB/s effective the standalone bench reached
    (kernel-launch gaps, other nodes, replay)? Measure the op inside a real eval before
    committing to the layout rollout.
(b) Bit-exactness policy: weights are bit-exact, but the gemv float reduction order
    differs from the native kernel (~1e-4 maxrel). Decide and document: either accept
    float-noise-level output differences (same class as any kernel change) or require a
    check-mode-style comparison vs the original-layout gemm with a documented tolerance
    (suggest maxrel ~1e-3 on the down output, matching the bench's F64 numbers).
(c) A/B bench per project convention: interleaved OFF/ON server runs, medians of 3+
    runs, unique-prose payloads, temp 0 greedy, one GPU job at a time.
(d) Correctness over real data: replay the 60 ZACT activation dumps + act0/act3 through
    both layouts on host (bit-exact weights) and on GPU (float-noise tolerance), and a
    short in-engine generation smoke with coherent output.

## 5. Economics and stacking

- ~1.2 ms/word [model, +/-50%] on the 8-bit setup (dense ~0.49 + shared ~0.73 ms/word,
  calibrated on the 4 measured points; ~4.7% at the 39 t/s baseline). Captain's calc was
  0.4-1.1 ms/word; the measured dense arm (397-414 GB/s effective) lands at/above the
  top of that range.
- Stacks with preselect: DISJOINT matrices (preselect = output.weight 403 MB rough copy;
  zero-skip = the 32 down matrices) - no interaction.
- Does NOT stack with FITQ: fixed-weights re-quantizes the same matrices; the column
  layout would need re-blocking on FITQ types - the same problem as old Z4. Deferred;
  zero-skip applies to the base 8-bit setup first (captain's review: "it only helps the
  8-bit setup").
- Storage cost: ZERO overhead measured (identical byte count; one copy, original freed
  after conversion). Per-token nonzero index: K/4 bytes max, negligible.
- Routed-MoE down matrices (old Z3, expert-cache paging) are OUT OF SCOPE for Z1-revised.

## 6. Risks and open questions

- In-graph sustained bandwidth (268-414 GB/s standalone vs real graph) - test (a) first.
- Bit-exactness policy for gemv output vs the native kernel - decision needed (b).
- Prefill path: batch tokens share columns differently; decode-first design, prefill
  stays on the original layout or needs a batch-union index - open.
- FITQ composition deferred (re-blocking problem, same as old Z4).
- Load-time build cost: reordering 534.8 MB/word of matrices at load (one-time; the
  preselect build of a single 403 MB matrix took 7-9 s single-threaded - the full
  zero-skip conversion would be ~10-20 s, worth measuring; parallelism possible since
  matrices are independent).
- Captain's priority note: "Low priority" (review section 3) - design prepared, not
  scheduled.
