# B5 M3 — engine integration design (mandated big code change; M1/M2 done)

Status: M1 (integration points located) + M2 (standalone kernel proven: 1.478 ms/word
rough vs 3.172 ms full, 272 GB/s, 0 misses/512 real hidden states with 4-bit copy) DONE.
M3 = integrate into the reveries engine. Multi-day effort; this doc is the entry point.

## Target configuration (validated)
- 4-bit rotated rough copy of output.weight: 262144 rows x 3072 cols, 2 nibbles/byte
  (code+8 in 0..15, low nibble = even column), per-row float32 scale. 403 MB VRAM.
- Rough pass per word: rough = Wq @ (A^T x) where A = the Mac "turn" transform
  (sign flips m5_sign + Hadamard butterfly /32 + 3-block mean subtraction; verified
  exactly orthogonal: ||turn(x)|| == ||x||). Kernel proven in tools/preselect-bench/bench.cpp
  (warp-per-row, shared-mem input preload, shuffle reduction, 272 GB/s).
- Margin 5-7 in units of per-row sigma_score = sigma_elem(row) * ||x||; sigma_elem from
  the quantization error of the rotated row (measured mean 0.00239 for 4-bit).
- Candidate list: rows with rough + margin*sigma >= L, L = best_exact - 3.0 (min-p 0.05).
  Measured: median list 1 row, mean 13-24, p99 ~500, 0 misses in 512 real hidden states.
- Exact rescore of candidates with the real output layer (few hundred rows max = ~1 MB
  reads, negligible). Full-layer fallback if list > cap (4096) or sampler requires it.

## Integration points (dev tree paths)
1. Load-time copy: where model.output is loaded (src/llama-model.cpp loader / model
   struct) — build codes+scales on host (Python-validated algorithm; port
   tools/b5-prep-pack.py rotation to C++ or precompute offline into a sidecar file),
   upload as two ggml tensors (uint8 codes [rows,1536], float32 scales [rows]).
   VRAM +403 MB (headroom ~1.4 GB measured in FITQ configs — verify at smoke).
2. Graph: nemochonk.cpp:251 `res->t_logits = build_lora_mm(model.output, x)` —
   replace/augment with: rough pass kernel (new ggml op or engine/ kernel, fixed
   launch size for replay recording) -> candidate collection (fixed-size list, stop
   inside kernel) -> exact rescore gather+matmul on candidate rows only -> scatter
   back into logits. All kernels must be replay-recordable (no memcpy/memset in
   graph, fixed launch sizes, no stack/spills per guide 5.1).
3. Input rotation: the rough pass needs A^T x — either a small turn kernel on x
   (3072 floats, negligible) or fold the rotation into the preceding norm output.
4. Sampler fallbacks (guide 5.5, common/sampling.cpp + common/short-list.h):
   full layer when: top-k before min-p (list complete only if >=40 exact scores
   above limit), logit bias, mirostat, penalties before top-k/min-p, probabilities
   request, grammar rejection (keep head input until word chosen). The existing
   io-engine `short-list` option (io-engine.cpp:373 -> params.sampling.short_list)
   is the natural option hook: add e.g. `output-preselect=auto|on|off` beside it.
5. Check mode (env-gated, like LLAMA_ZERO_COUNT): run full layer beside preselection,
   compare bits over many words (Mac: 9033 rows/10 texts, no missing word) — reuse
   the LLAMA_DUMP_HEAD/MOESTATS patch pattern in common.cpp.

## Milestones
- M3a: load-time copy + rough kernel wired into graph behind env/option, check mode
  ON, temp 0, no drafts: bit-exact logits vs baseline over the 512 dumped hidden
  states (gpu-window/b5a/hidden.bin + hidden_rot.bin are the test vectors).
- M3b: candidate rescore + list cap + fallback; check mode still bit-exact.
- M3c: sampler fallbacks (top-k/min-p/grammar/probabilities); real-sampler A/B.
- M3d: replay recording verified (graph recorded, no fallback pieces); A/B bench
  8k/32k/128k x {base, fitq5, fitq4} plain + draft; expect ~+7.5% on base decode
  (1.69 ms/word on 22.7 ms word), less on FITQ (output layer already smaller:
  fq5 503 MB -> saves ~0.94 ms; fq4 403 MB -> rough copy same size, no win).
- M3e: upstream contribution package (guide 11: general, no answer changes, ask
  author first).

## Economics reminder (measured)
base 8-bit: rough 403 MB vs full 856 MB -> save 1.69 ms/word (~+7.5% on 44 t/s).
fitq5 (output=fq5 503 MB): save ~0.94 ms/word (~+5%). fitq4 (output=fq4 403 MB):
rough copy same size as layer => no speed win; use only as 8-bit-quality-logits
play (exact rescore from a loaded 8-bit output, +856 MB VRAM, +~15 MB/word reads).

## Alternative use of the proven kernel (if captain prefers)
Zero-skip Z1 (tools/ZEROSKIP-DESIGN.md) has the bigger prize (82.14% zeros measured,
up to ~2.5 ms/word) but needs column-major down-matrix layout work; B5 M3 reuses
the already-proven kernel. Captain to choose; both designs are on disk.


## M3 SCOPE REVISION (2026-12-30, post-M2 code read) — engine already has the rescore primitive
- build_output_part (src/llama-graph.cpp:1945): computes logits for n_first rows +
  arbitrary ids list, FITQ-scale-aware ('FITQ: 16 rows at a time, with a scale for
  each row'), guards: w == model.output, 2D, n_out 1..4, no input scale, no LoRA.
- Public API: llama_set_output_part(ctx, n_first, ids, n_ids)
  (src/llama-context.cpp:6135; set_output_part at 4909; plumbed into graph params at
  3678-3680). Runtime-settable per call => candidate exact rescore can reuse this
  instead of a new gather+matmul+scatter kernel.
- build_hadamard_input (llama-graph.cpp:1865): engine already has Hadamard-rotated
  weight support (hdmd->rot map weight->rotation tensor) reading transformed inputs —
  the rotation infrastructure partially exists; check whether the Mac 'turn' can reuse
  hdmd or needs its own (hdmd rotations are per-weight tensors, ours is a fixed
  3072-dim transform — likely separate but pattern to follow).
- M3a REVISED SCOPE: (1) load-time 4-bit rotated copy (codes+scales tensors),
  (2) rough kernel -> candidate ids (new, the only genuinely new kernel),
  (3) per-word llama_set_output_part(n_first=0, ids=candidates) for exact rescore
  (existing API), (4) sampler fallbacks decide when to reset output_part to full.
  Check mode: compare full-vs-part logits bit-exact on the 512 dumped hidden states.
- Open question for next session: does set_output_part work per-decode-step inside
  the server loop (sampling reads logits after each eval)? Check how output_part
  interacts with replay recording (graph shape changes when ids change => may break
  replay; may need fixed-cap id list padded to cap with dummy rows).

## M3a open question RESOLVED (2026-12-30, read of set_output_part llama-context.cpp:4909-4945)
- n_first <= 0 CLEARS output_part (full logits) — so "candidates only" is not
  directly expressible; minimum is n_first=1 (row 0 always computed, negligible)
  + ids list. Full-layer fallback = set_output_part(0, nullptr, 0).
- The ids tensor is rebuilt only when n_ids CHANGES (with a dev_supports_op check;
  uses ggml_mul_mat_id or custom 'ggml_internal_fitq_rows' for FITQ weights).
- Graph params carry n_part_first/n_part_ids (llama-context.cpp:3678-3680) =>
  per-word VARYING candidate counts would change graph shape every word and break
  replay recording (guide 5.1: fixed launch sizes).
- DESIGN CONSTRAINT: fixed-cap padded candidate list — constant n_ids = cap
  (e.g. 512), pad unused slots with row 0 (or the current best row); list length
  carried in a side tensor/flag. Fallback to full layer = clear output_part.
  Rough kernel writes candidate ids into a fixed-size device buffer; host (or a
  small kernel) fills the padding. Check mode compares full vs part logits.

---

## Revision 4 (2026-12-30): packed copy format contract (rev2) + chunk status

**Engine copy format (normative for M3a):**
- Per-row symmetric 4-bit, 15 levels, codes in [-7,7], **scale = amax/7** (row max exact).
- Packing: 2 nibbles/byte, nibble = code+8 (0..15), low nibble = even column.
- Per-row **sigma** = population std of (rotated row - dequantized row), float32, stored
  alongside (1 MB for 262144 rows). Used by the margin rule.
- rev1 (scale=amax/7.5, max element at 0.933*amax) is DEPRECATED; files kept as *.v1.
- Rounding: lroundf (half-away-from-zero) consistently in engine; ties immaterial (61/402M bytes).

**Candidate rule (validated):** exact = W_q8 @ x; rough = W_4bit @ turn(x);
L = exact.max() - 3.0; collected[r] = rough[r] + m*sigma[r]*||turn(x)|| >= L;
miss = any(exact[r] >= L and not collected[r]). Target m = 5-7.

**Chunk status:**
- Chunk 1 (load-time copy builder, C++): DONE, verified (copy_builder.cpp rev2).
- Chunk 2 (rough-pass candidate generator, CPU reference): DONE, matches Python reference
  exactly on vec0; full 512-vector validation running (gpu-window/b5a/rough_candidates_512.txt).
- Chunk 3 (HIP rough kernel producing candidate ids): NEXT.
- Chunk 4 (wiring to llama_set_output_part, fixed-cap padded list): after chunk 3.

---

## Revision 5 (2026-12-30): chunks 1-3 DONE and verified; engine rule = rule E

- Chunk 1 (copy_builder.cpp rev2): DONE. Format contract above (scale=amax/7, codes [-7,7],
  nibble=code+8, per-row sigma). Verified byte-exact vs Python except 61/402M rounding ties.
- Chunk 2 (rough_candidates.cpp, OpenMP): DONE. 512 real hidden states, rev2 format:
  rule V and rule E both 0 misses at margins 5-16. Rule E margin 5: mean 13.1 p50 1
  p99 240 max 1059; margin 7: mean 24.8 p50 1 p99 545 max 2002 (CAP 4096 covers all).
- Chunk 3 (cand_bench.cpp, HIP): DONE. rough + two-stage max-reduce + select (fixed-cap
  list, atomic count). GPU lists BIT-EXACT vs CPU reference (0 set differences), 0 true
  misses, 0 overflows, margins 5 and 7. Pipeline 1.494 ms/word vs full 3.17 ms/word.
- ENGINE RULE (normative): L = rough.max() - 3.0 (rough max proxy for best exact);
  collected[r] = rough[r] + margin*sigma[r]*||xt|| >= L; margin 5 default (7 optional).
  min-p 0.05 equivalence: ln(0.05) = -2.996 ~ -3.0.
- Chunk 4 (NEXT): engine integration — load-time copy as ggml tensors (codes uint8
  [262144,1536] + scales fp32 [262144] + sigma fp32 [262144], +405 MB VRAM), turn kernel
  on x (or fold into preceding norm), rough+reduce+select wired into graph with fixed
  launch sizes, candidate ids -> llama_set_output_part(n_first=1, ids=padded-to-cap list),
  check mode (env-gated) comparing full-vs-part logits bit-exact on hidden.bin vectors.

---

## Revision 6 (2026-12-30): chunk 4 architecture decision (code-read evidence)

Read in dev tree (reveries/bench/work/dev/src @ 0896688 + patches):

- `nemochonk.cpp:251`: `res->t_logits = build_lora_mm(model.output, x)`; x = "result_norm".
- `llama-graph.cpp:1945 build_output_part`: returns nullptr (falls through to full mul_mat)
  unless output_part set; computes n_first rows via view + mul_mat_ext, fills rest with
  -INFINITY, then for n_ids>0 uses host-input ids tensor (`ggml_set_input`,
  llm_graph_input_output_part) with ggml_mul_mat_id or custom "ggml_internal_fitq_rows".
  Guards: w==model.output, 2D, n_out 1..4, no input scale, no LoRA on output.
- `llama-graph.cpp:1988 build_lora_mm`: calls build_output_part FIRST — so with output_part
  set, nemochonk.cpp:251 needs NO change for the rescore path.
- `llama-context.cpp:4909 set_output_part`: host API; ids stored as std::vector on host
  (output_part.ids), graph params carry n_part_first/n_part_ids (3678-3680); ids tensor
  rebuilt only when n_ids changes; dev_supports_op check per shape.
- `llama-context.cpp:6135`: public C API llama_set_output_part.

ARCHITECTURE DECISION — two options:

A. IN-GRAPH (chosen target): new custom ggml op "nemochonk_preselect" (codes, scales,
   sigma, x) -> (ids[CAP] int32 tensor, count int32 tensor), HIP kernel = cand_bench
   pipeline (rough + reduce + select, fixed launch sizes); build_output_part variant that
   reads ids from the graph tensor instead of host input; padding filled in-kernel
   (pad with row 0). Fully replay-recordable, zero host sync per word. Requires: ggml op
   registration + HIP implementation + CPU fallback (can be naive), graph wiring in
   nemochonk.cpp behind env/option, check mode.
B. HOST-MEDIATED prototype (fallback if A stalls): split eval — trunk graph (logits
   cropped via existing ids/crop mechanism), copy x (12 KB) to host, side-stream rough
   pipeline on resident codes, read back ids, set_output_part, output-only graph eval.
   Reuses set_output_part as-is; costs 2 syncs/word (~100-200 us, still net positive vs
   1.67 ms saved) but breaks single-graph replay and risks GPU downclock from host gaps.

Chunk 4 sub-steps (option A):
 4.1 Load-time copy: build codes/scales/sigma tensors at model load (port copy_builder
     rev2 into loader or sidecar file read; +405 MB VRAM; env-gated LLAMA_PRESELECT=1).
 4.2 turn kernel on x (3072 floats; or fold into preceding norm output) — in-graph.
 4.3 custom op nemochonk_preselect (HIP from cand_bench.cpp; fixed grid 1024x256 etc.).
 4.4 build_output_part variant reading graph-tensor ids (fixed CAP, padded).
 4.5 check mode: env-gated full-layer comparison, bit-exact on hidden.bin vectors
     (extend LLAMA_DUMP_HEAD pattern in common.cpp).
 4.6 smoke + bench: 8k/32k/128k plain + draft, base/fitq5; expect ~+7.5% base decode.

---

## Revision 7 (2026-12-30): 4.1 hook points located (loader read)

- Tensor declaration: `src/models/nemochonk.cpp:124-131` — `output = create_tensor(
  tn(LLM_TENSOR_OUTPUT, "weight"), {n_embd, n_vocab}, 0)` (or shared via share_tensor:124).
- Post-load hook: `src/llama-model.cpp` end of load sequence (~line 2229):
  `load_tensors_hadamard();` then `return true;`. ALL tensor data is resident here.
  **4.1 patch point: insert env-gated `load_tensors_preselect();` right after
  `load_tensors_hadamard();`.**
- The engine already has a load-time weight-transform pipeline (prism.hadamard:
  `load_hparams_hadamard` llama-model.cpp:2233+, `load_tensors_hadamard()`,
  `build_hadamard_input` llama-graph.cpp:1865, hdmd.tied_output) — same family as our
  turn transform; follow its patterns for tensor creation/upload.
- 4.1 implementation plan (function `llama_model_base::load_tensors_preselect()`):
  1. env `LLAMA_PRESELECT=1` gate; skip unless arch == NEMOCHONK and model.output is
     2D Q8_0 [3072, 262144].
  2. `ggml_backend_tensor_get(model.output, buf, 0, 855638016)` — pull Q8_0 to host.
  3. Run copy_builder rev2 algorithm on host (m5_sign + turn_row + quant scale=amax/7,
     codes [-7,7] packed nibble=code+8, per-row sigma) — port from
     tools/preselect-bench/copy_builder.cpp; ~30-60 s one-time, log progress.
  4. Create tensors in model ctx: codes uint8 [1536, 262144] (note ggml ne order:
     ne[0]=1536 bytes/row... store as [262144 rows x 1536] with ne[0]=1536, ne[1]=262144),
     scales f32 [262144], sigma f32 [262144]; allocate on the same device buffer type
     as model.output; upload via ggml_backend_tensor_set.
  5. Store pointers in model struct (new fields: `preselect_codes`, `preselect_scales`,
     `preselect_sigma`) for the graph wiring (4.3/4.4).
  6. Log: "preselect: built 4-bit rotated copy 403 MB + scales/sigma 2 MB in X s".
- VRAM: +405 MB on top of model; FITQ configs had ~1.4 GB headroom — verify at smoke.
- Alternative considered: sidecar files (prebuilt codes4.bin etc. next to model) — avoids
  the 856 MB device->host read and 60 s build at every load; decide at 4.1 implementation
  (sidecar preferred for iteration speed; in-loader build preferred for distribution).

---

## Revision 8 (2026-12-30): 4.1 DONE (implemented by executor m3a-41, verified)

- load_tensors_preselect() implemented: src/llama-model.cpp:2594-2682, hook call at :2233
  (after load_tensors_hadamard), fields preselect_codes/scales/sigma in llama-model.h:867-870,
  declaration :1175. Env-gated (LLAMA_PRESELECT=1 + LLAMA_PRESELECT_DIR), inert by default.
- Sidecar variant chosen: loads codes4.bin (I8 tensor [1536,262144]), scales4.bin and
  sigma4.bin (F32 [262144]) from LLAMA_PRESELECT_DIR; same buffer type as model.output.
- Draft guard at llama-model.cpp:2600-2603: early return when params.model_main != nullptr.
  Verified in target config (--spec-type draft-mtp --io-engine reveries): sidecar loads
  exactly ONCE, draft shares main's tensors. Known limit (documented): plain -md mode
  without spec flags loads a standalone draft that also loads the sidecar — not our config.
- Build exit 0 (reveries-dev.sh build). Smoke: log line visible at -lv 4 (fork maps
  INFO->TRACE verbosity); VRAM 16.27/17.1 GB with sidecar, no OOM.
- 4.1 COMPLETE. Next: 4.2 turn kernel on x + 4.3 custom op nemochonk_preselect.

---

## Revision 9 (2026-12-30): 4.4+4.5 DONE — M3a functionally complete in-engine

- build_output_preselect (llama-graph.cpp:1993-2041, decl llama-graph.h:1342): n_first=1,
  -INFINITY fill, ids from op-output view rows 1..CAP via ggml_mul_mat_id + set_rows.
  Guards: w==model.output, 2D, n_out 1..4, Q8_0 only, no input scale/LoRA.
- Wiring (models/nemochonk.cpp:258-272): op node "ggml_internal_nemochonk_preselect"
  (output [4097, n_tokens]) + build_output_preselect when preselect_codes != nullptr and
  1<=n_tokens<=4; else existing build_lora_mm. Env-gated, inert by default.
- Check mode (common.cpp:2367-2451, env LLAMA_PRESELECT_CHECK=1): per-eval bit-exact
  compare of part vs full logits over rescored (finite) positions + list-overflow WARN.
  Needs replay=off (same caveat as LLAMA_ZERO_COUNT). Logs via fprintf(stderr).
- VERIFIED: build exit 0; inert without env (VRAM 15.86 GB, coherent); preselect on:
  VRAM 16.27 GB (+409 MB), coherent completions; check mode 2 prompts x 32 tokens:
  66/66 evals mismatches=0 maxdiff=0 BIT-EXACT, zero overflow warnings.
- HIP facts learned: mul_mat_id accepts graph-computed strided ids view (mmvq-mmid fast
  path Q8_0 n_out<=4, no host sync); set_rows with duplicate padding ids (row 0) benign
  (mul_mat_id(row0) == mul_mat_ext(row0) bit-exact).
- Timing impression (plain untuned server, warm): inert 46.2-46.3 ms/token vs preselect
  45.2-45.6 ms/token. Full A/B bench with io-engine/replay tuning = M3d (4.6).
- REMAINING: M3c sampler-safety fallbacks (host-side: disable preselect per request when
  sampler needs full logits: logit bias, mirostat, grammar, penalties, top-k>CAP,
  min-p>0.05, probabilities request); M3d replay verification + exhaustive A/B bench
  (8k/32k/128k x plain/draft x base/fitq5); workspace-first-alloc-in-capture caveat to
  verify at M3d (warmup before record, same assumption as cublas workspaces).

---

## Revision 10 (2026-12-30): M3c DONE — corrected sampler-safety gate verified

- Gate: preselect_incompatible_reason (tools/server/server-context.cpp:1093-1136), plumbed
  context member preselect_allowed -> graph params -> can_reuse rebuild (llama-context.cpp:3681,
  4910-4912, 6145-6148; llama-graph.h:999,1097; nemochook.cpp:258 condition; public API
  llama_set_preselect_allowed in llama-ext.h:253). Batch-wide AND across slots; safe default
  false (full layer) for non-server frontends.
- CORRECTED RULE (min_p semantics: keeps logit >= max + ln(min_p); guarantee = all rows
  within 3.0 of max are candidates):
  * temp == 0 (greedy): always allowed.
  * temp > 0 allowed iff min_p >= exp(-3)=0.049787 AND min_keep==0 AND top_p>=1.0 AND
    typical_p disabled AND no bias/grammar/mirostat/penalties/xtc/top_n_sigma/dynatemp/
    adaptive/probabilities. top_k any value OK under this envelope (intersection only).
  * near-greedy envelope: top_k==1 exactly, min_p==0, top_p>=1.0 (sound: single-row = argmax).
  * everything else -> full layer, once-per-request reason log. LLAMA_PRESELECT_FORCE=1
    escape hatch for benchmarking.
- VERIFIED smoke matrix (curl JSON per-request sampling, CHECK=1): min_p=0.05/temp=0.8/
  top_k=40/top_p=1.0 ALLOWED 16/16 bit-exact; min_p=0.01 BLOCKED; min_p=0 temp>0 BLOCKED;
  top_p=0.95 BLOCKED; temp=0 ALLOWED 16/16 exact; fork defaults BLOCKED (top_p); FORCE+min_p
  0.01 stays on. 48 check lines total, 0 mismatches. All coherent.
- SAFE ENVELOPE NOW COVERS the design's target use case: min-p 0.05 sampling + greedy.
- NEXT: M3d — replay verification + exhaustive A/B bench (8k/32k/128k x plain/draft,
  preselect on/off, base model; fitq5 falls back by Q8_0 guard — fitq5 sidecar is follow-up).

---

## Revision 11 (2026-12-30): M3d DONE — replay-verified, +4.4% plain decode measured

- Replay verification: temp=0 fixed prompt, replay=on vs replay=off, preselect ON ->
  generated tokens IDENTICAL (16/16 ids), no capture errors; workspace-first-alloc caveat
  did NOT break capture (engine warmup covers it, same as cublas workspaces).
- A/B bench (native dev build, same binary both arms, temp=0 greedy, unique prose payloads,
  medians of 3, script gpu-window/m3d-bench.sh, results gpu-window/m3d/summary.txt):
  PLAIN: 8k 38.98->40.70, 32k 38.20->39.88, 128k 37.31->38.94 t/s = +4.4% at all contexts
  (~1.1 ms/token saved). DRAFT (MTP): deltas -0.5..-2.0% = noise, no measurable gain
  (output layer amortized over ~3 tokens per target eval — expected physics).
  Content identical across ON/OFF arms. fitq5 file: clean full-layer fallback (Q8_0 guard).
- GAP vs design (+7.5% hoped): fixed-cap padded rescore costs ~0.45 ms (4096 ids x 3 KB
  Q8_0 row = 12.6 MB memory-bound read) + op overhead ~0.13 ms (turn/norm/init kernels).
  FOLLOW-UP PERF: CAP trade-off study (512/1024/2048/4096) — rescore cost scales linearly
  with CAP; validated list max was 1059 (margin 5, 512 vectors) so CAP<2048 needs overflow
  handling design. Draft-mode gains would need the same fix (prime suspect: padded rescore).
- REMAINING: CAP optimization study; fitq5 sidecar (preselect+FITQ combo, needs fq5
  dequant path in copy builder); M3e upstream package (captain must ask author first).

---

## Revision 12 (2026-12-30): CAP study DONE — keep CAP=4096 (no measurable cost)

- MEASURED (native dev build, 8k plain ON arm, 3-run medians, script gpu-window/m3d/measure-cap.sh,
  raw in gpu-window/m3d/cap-study/): CAP=4096 40.75 t/s (24.540 ms/tok), CAP=2048 40.78,
  CAP=1024 40.79 — spread 0.027 ms/tok (0.11%) = NOISE. The earlier hypothesis that the
  padded rescore costs ~0.45 ms is DISPROVEN (mmvq-mmid handles the mostly-duplicate ids
  efficiently). All temporary CAP edits reverted; tree verified back at CAP=4096 in all
  four spots; final build exit 0.
- Overflow stats (cand_ref_m5/m7.bin, 512 vectors, one dump context — tail thinly sampled):
  m5 max 1059 p99 240, >1024: 1/512; m7 max 2002 p99 545, >1024: 2/512; >2048: 0/512 both.
- DECISION: keep CAP=4096 (4x headroom over largest observed list, zero speed cost).
- Overflow handling recommendation (not implemented): low-frequency host count poll
  (per request or per N evals, NOT per eval — per-eval readback syncs the stream and
  breaks replay) that flips the M3c preselect_allowed gate to full layer on observed
  overflow. In-graph conditional fallback rejected (breaks replay).
- OPEN QUESTION: the remaining gap vs standalone pipeline (measured in-engine saving
  ~1.1 ms/tok vs 1.67 ms standalone) is NOT the rescore — candidates: in-graph op
  overhead beyond the standalone bench conditions, or bench-condition differences
  (back-to-back launches keep GPU warm standalone). Unexplored; low priority vs +4.4% in hand.
- M3a STATUS: COMPLETE and validated (bit-exact, safe-gated, replay-verified, +4.4% plain
  decode at 8k/32k/128k, no draft gain). Remaining project items need captain decisions:
  fitq5 sidecar, overflow poll, gap investigation, zero-skip Z1, M3e upstream (author
  contact required), FITQ-5 default adoption, FITQ-4 task spot-checks.

---

## Revision 13 (2026-12-30): fitq5 sidecar Phase A+B DONE — verified working, NO speed gain (negative result)

- Phase A discovery: fixed-5bit.gguf output.weight is prism.hadamard-FOLDED (W_f=W*D*H,
  block 128, explicit sign vector). Exact domain = v = H*(D*x) = build_hadamard_input output.
  Dequant (ggml_fitq_to_float) proven correct by un-fold vs base Q8_0: pearson 0.9991.
  Sidecar gpu-window/b5a-fitq5/ validated 0/512 misses margins 5+7 both rules (rule E m5:
  mean 15.3 p50 1 p99 278 max 894). Tools: tools/preselect-bench/{fitq5_copy_builder,
  verify_fq5_fold, rough_candidates_fitq}.cpp.
- Phase B engine changes: loader manifest verification (source.txt: type/shape/nbytes;
  mismatch throws std::runtime_error — verified server exit 1 with clear message; absent
  manifest = WARN unverified-legacy; b5a/source.txt created for the base sidecar);
  build_output_preselect extended: Q8_0 (n_first=1, unchanged) OR FITQ range with per-row
  scale (n_first=16, ggml_internal_fitq_rows inplace with strided ids view; CPU falls back);
  op input = build_hadamard_input(model.output, x) — shared via the per-(input,rotation)
  cache so op, rescore and check-mode full side use ONE transformed tensor.
- VERIFIED: build exit 0; base regression 64/64 bit-exact; fitq5 64/64 evals bit-exact
  (mismatches=0 maxdiff=0, zero overflow, coherent) — folded-domain wiring proven;
  wrong-sidecar fails loudly; M3c gate works on fitq5 (temp=0 allowed 16/16 exact,
  defaults blocked top_p).
- A/B BENCH (m3d methodology, 8k plain temp=0, 3-run medians, gpu-window/m3e/): OFF 47.51
  t/s vs ON 47.61 t/s = +0.2% WITHIN NOISE. NEGATIVE RESULT: fq5 gemv is compute-bound,
  not bandwidth-bound — skipping ~100 MB of weight traffic does not pay (vs 452 MB for
  base Q8_0 where preselect paid +4.4%). Do NOT pursue preselect+fitq5 for speed.
  Contents bit-identical ON/OFF. The sidecar infrastructure remains valid for any
  future quality-play use (exact-logit rescore), but there is no perf reason to enable it.
- PROJECT STATUS: M3a complete (+4.4% plain decode base model, bit-exact, safe-gated,
  replay-verified). All remaining items need captain decisions: FITQ-5 default adoption,
  FITQ-4 task spot-checks, zero-skip Z1 (design ready, biggest remaining prize ~2.5 ms/word),
  M3e upstream (requires author contact), overflow poll (low value), in-engine vs standalone
  gap investigation (~0.5 ms, low priority).

---

## Revision 14 (2026-12-30): gap investigation CONCLUDED — GPU saving fully realized; residual is outside graph_compute

- Instrumentation patch: LLAMA_NODE_TIMING=1 in llama_context::graph_compute
  (llama-context.cpp ~3730-3750, env-gated, stays in tree like other dev patches).
  Logs per eval: nodes, host_ms (async submit wall), dev_ms (until drain sync ~ device busy).
- Mechanism discovery (ggml-backend.cpp:2405-2487, 2758-2770): with NO eval callback the
  scheduler uses one async whole-graph compute (fast path); WITH a callback (CHECK=1 and all
  cb_eval patches: ZERO_COUNT/DUMP_HEAD/MOESTATS) it loops node ranges with
  ggml_backend_synchronize after EVERY range — fully host-serialized evals. This is the
  precise CHECK=1 contamination mechanism (measured host_ms==dev_ms to 0.001 ms, ~8 ms/eval
  overhead). All cb_eval-based measurement patches carry this cost — known, now explained.
- MEASURED (base+b5a, 8k plain temp=0, replay=off, 31 decode evals each):
  OFF nodes=5093 host 21.862 ms dev 26.1 ms; ON nodes=5104 (+11 = preselect subgraph)
  host 21.741 ms dev 24.695 ms. Per-node host cost ~4.1 us (enqueue rate) — 50-60 us/node
  hypothesis REFUTED. dev delta 1.405 ms == harness-predicted GPU saving 1.456 ms:
  THE GPU SAVING IS FULLY REALIZED IN-ENGINE.
- Residual puzzle: careful paired t/s A/B delta is 1.09-1.11 ms (6 paired runs, tight) vs
  dev_ms delta 1.405 ms -> ~0.3 ms of per-token host work OUTSIDE graph_compute appears
  larger in the ON arm, OR inter-run clock drift (known machine clock skew; OFF arm varied
  +/-0.7 ms across runs). Node fusion can recover at most ~0.11 ms — cannot explain it.
  Next step if pursued: whole-eval-loop instrumentation or interleaved OFF/ON A/B servers.
- M3 PERFORMANCE SUMMARY (final): in-engine GPU saving 1.4 ms/tok realized; realized t/s
  gain +4.4% plain decode (8k/32k/128k); residual ~0.3 ms host-side puzzle open (low
  priority). fitq5 combo: no gain (compute-bound). All correctness/safety/replay validated.
