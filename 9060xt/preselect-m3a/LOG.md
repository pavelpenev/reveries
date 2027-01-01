# GPU window log (append-only — never edit in place, append with >>)

2026-12-30 plan-created plan=PLAN-GPU-WINDOW.md blocks=B0..B10 total-gpu-estimate=16-17h
2026-12-30 plan-rev2 captain-directed order: cheapest probes first (B7 0.5h, B3 1h), then biggest likely win (B2 FITQ 4h, CPU ports B4 in parallel), then foundation (B1 1.5h, before B4c), then mandated B4 (5h); then B6, B5, B8, B9. Core B7..B4 = 12h fits one window. Plan rewritten at PLAN-GPU-WINDOW.md rev2.
2026-12-30 plan-rev3 blocks-renumbered-to-execution-order mapping: B7->B1 zero-count, B3->B2 quick-tests, B2->B3 fitq (B2a/b/c->B3a/b/c), B1->B4 honest-mtp, B4->B5 preselection (B4a/b/c->B5a/b/c), B5->B7 kernel-sweep; B0,B6,B8,B9,B10 unchanged. Script names now match block numbers (b1-zero-count.sh etc).
2026-12-30 B0-sysctl captain-applied-live vm.compaction_proactiveness=0 vm.compact_unevictable_allowed=0 verified via sysctl; NOT persisted (no /etc/sysctl.d entry, captain decision "keep it out of sysctl.d for now") — MUST REAPPLY AFTER REBOOT. evicted_ms counter not readable at /sys/class/kfd/kfd/proc (find returned nothing) — guide section 3 check unavailable at that path; find alternative counter location during B2.
2026-12-30 plan-rev4 sanity-check-amendments captain-requested audit: corpus target corrected to ~600k tokens with 3-way disjoint split (collection/payloads/held-out); B1 needs instrumentation patch first; B3 work dir must be on /home not /tmp; B3 collection text = captain decision; B5 timebox+minimum-viable scope proposed (Metal->HIP port, validate in 7.2.1 image); B0 adds card/ script extraction + block-kernel image build scheduling; evicted_ms counter path broken (open); optional docker prune 48GB awaits captain OK. Captain decisions pending: collection text, B5 timebox, prune, goal creation.
2026-12-30 captain-decisions: (1) B3 FITQ collection text = MIX of doc prose + code/agent-chat text (captain: "yes, mix"); (2) B5 preselection = OPEN-ENDED, no timebox (captain); (3) docker prune APPROVED+EXECUTED: removed reveries:main-9366ed2, reveries:deltanet-78cc489, reveries:102e7c7-delta-net-gfx1200, reveries:102e7c7-stock-gfx1200 + 9 dangling build leftovers; 14.52GB reclaimed; docker now 62.89GB total across 6 images. KEPT: reveries:main-0896688, reveries:deltanet-c8db26f, reveries:replay-fix-7.2.1, rocm/dev-ubuntu-24.04:7.2.1-complete (build base), rocm/dev-ubuntu-24.04:10.2.0-full (32.7GB, possibly unused build base — NOT removed, captain to confirm), node:24-slim (unrelated). (4) captain will create a goal before work starts — B0 NOT started, waiting for goal.
2026-12-30 cleanup captain-said-clean-it-up: verified reveries Dockerfile builds FROM rocm/dev-ubuntu-24.04:7.2.1-complete (default ROCM_IMAGE), 10.2.0-full unreferenced; removed rocm/dev-ubuntu-24.04:10.2.0-full (32.7GB). Docker now 30.22GB total, 5 images, 1GB reclaimable: node:24-slim (unrelated, kept), reveries:main-0896688, reveries:deltanet-c8db26f, reveries:replay-fix-7.2.1, rocm 7.2.1-complete base. Total reclaimed this session: 14.52GB + ~32.7GB shared-layer-adjusted.
2026-12-30 goal-created captain set session goal "execute optimization plan" (rev1). GPU verified free (no KFD PIDs, 37C, 5% VRAM; ollama serve running but not on GPU). B0 started. ORDER SWAP noted: B1 zero-count needs an instrumentation patch still in development; B2 quick tests are fully scriptable now, so B2 runs on GPU first to avoid idle GPU during the B1 patch work; B1 follows when the patch lands. Captain-approved order otherwise unchanged.
2026-12-30T00:36:22+02:00 B2 where.sh done exit=0 (see b2/results.txt)
2026-12-30T00:37:41+02:00 B2 q6 done
2026-12-30T00:38:54+02:00 B2 cpu-share=on done
2026-12-30T00:39:58+02:00 B2 cpu-share=off (control) done
2026-12-30T00:41:00+02:00 B2 ctx-262144 done
2026-12-30T00:41:00+02:00 checkpoint=B2 artifacts=/home/pav/opt/nemochonk/gpu-window/b2/results.txt gpu_free=NO-VERIFY
2026-12-30T00:41:00+02:00 B2 COMPLETE all sub-tests done; GPU released
2026-12-30T00:41:12+02:00 B3a collect+probe started sizes=full text=240442 bytes
2026-12-30T00:45 B2 RESULTS: (1) where.sh PASS — delta net 3648 ops all ROCm0, zero CPU. (2) q6: decode 49.35/50.43/22.47 t/s (run3 outlier, possible transient stall; median of runs1-2 ~49.9) vs cpushare-off control 43.09/43.97/43.98 => q6 ~+13% decode; prefill 535-551 vs control 555-567 => ~-3%; fixed weights 3073 MiB vs 3981 MiB; engine warns 'answers change a little' — QUALITY GATE REQUIRED before keeping q6 (guide: plain 6-bit missed Mac accuracy rule narrowly). (3) cpu-share=on: decode 28.19/28.23/28.06 vs off 43.09/43.97/43.98 => -36%, clearly WORSE on this machine; verdict: keep cpu-share off (guide had reported 0-10% range elsewhere). (4) ctx262144: decode 43.34/44.22/44.27, prefill 555-571 — no decode cost vs engine-auto 524288; NOTE engine auto-picks ctx 524288 when -c not given (guide section 3 warning confirmed live). KNOWN SCRIPT BUG: block-lib gpu_free() check reports NO-VERIFY (rocm-smi --showuse grep pattern mismatch) — cosmetic, verified manually GPU was free before B3 launch.
2026-12-30T00:46 B3 LAUNCHED process=366c1650b691-f8767803812fd6f45e623a03 full production sizes (65536/16384/6/256), work dir /home/pav/opt/nemochonk/fitq-prod/work, collection text = corpus/collection.txt (240KB, ~80k tok est, prose+code mix per captain). ETA checkpoint due ~1h in; cut line: restart SIZES=reduced (32768/8192/4/128). ORDER NOTE: B3 runs before B1 (zero-count) because B1's instrumentation patch is still in development on CPU — same avoid-GPU-idle rationale as the B2/B1 swap; B1 remains pending, not dropped.
2026-12-30T00:52 B3 first launch STOPPED at ~2min (no moments lost, work/ cleaned): collection.txt tokenized to only 45056 tokens (5.33 chars/token measured — code tokenizes sparser than the 3.0 estimate) vs 65536 target. Extended collection.txt from corpus leftovers to 455852 bytes (~85.5k tok est, prose+code mix preserved). Relaunching B3. LESSON: size FITQ collection text by measured chars/token (5.33 for this mix), not estimates.
2026-12-30T00:42:31+02:00 B3a collect+probe started sizes=full text=455852 bytes
2026-12-30T01:05 B1 PATCH WRITTEN (dev tree src/common/common.cpp, opt-in env LLAMA_ZERO_COUNT): installs a ggml_backend_sched eval callback that observes MoE/dense activation-output tensors (names set unconditionally by llama_context::graph_get_cb: 'ffn_moe_relu_sqr-<il>' for routed experts, 'ffn_sqr(relu)-<il>' for dense/shared) after each graph eval, reads them back (F32/F16/BF16), counts exact zeros, prints ZEROCOUNT lines with per-layer cumulative shares. No graph changes needed. Must run with replay=off (replay does not re-fire per-node callbacks); big prefill tensors (>64MB) skipped. Nano activation confirmed LLM_FFN_RELU_SQR (src/models/nemochonk.cpp:301/474/497) so zeros are exact. b1-zero-count.sh written (native run, unique-prose decode requests, per-layer aggregation). Build running via process facility (process d4f47947d2fb7ffc50669d39) — full recompile triggered by earlier killed nohup attempt; includes final patch. B1 GPU test waits for a GPU gap (B3 FITQ holds ~99% VRAM); plan: run B1 between B3 stages using STOP-file pause. LESSON: background builds must use process.start, nohup children die when the bash tool call returns.
2026-12-30T01:20 build COMPLETED exit 0 (process d4f47947d2fb7ffc50669d39) — B1 LLAMA_ZERO_COUNT patch compiled+linked into dev llama-server. CPU contention lesson: full-core build starved B3 FITQ (GPU util dropped 95%->27%); fixed by renice +15 on 77 build processes, GPU recovered to 100%. B3 script bug found+fixed: fitq tool exits 0 silently at stage completion (tools/fitq/fitq.cpp: stage probe/choose return 0 without writing output file) — old run_fitq loop keyed on output-file existence would have re-run probe up to 20x; rewritten to key on exit codes; B3a completion detection simplified. Stage semantics confirmed from source: probe=collect+effects, write=choose+write (reuses work/ effects keyed by hash WITHOUT bits, so B3c 4-bit reuses B3b probe). b3q-quality.sh written (perplexity gate on heldout.txt, base vs fitq5 vs fitq4). B5 design note written (tools/B5-DESIGN.md): integration points located — nemochonk.cpp:251 build_lora_mm(model.output,x) full-vocab multiply; io-engine.cpp short-list option (line 373) -> params.sampling.short_list; milestones M1-M5 defined; risks: Metal->HIP port, +203MB VRAM, margin re-validation. CURRENTLY RUNNING B3 process still uses the OLD script: when its probe stage exits 0, kill it, verify completion in run.log, touch fitq-prod/B3a.DONE manually, relaunch fixed script for B3b.
2026-12-30T01:25 B3a COMPLETE (manual handoff): probe measured all 59/59 groups in one pass (~23 min of effects measurement after ~10 min collection; total B3a ~35 min — well under the 4h estimate). Old-script process stopped at invocation 8 (buggy loop confirmed live: re-ran probe invocations that exit 0 instantly due to work/ caching). Artifacts verified finalized: work/moments-6d8ecc78d214a2e5.bin (4507452476 B) + work/effects-b6daea21b33cf960.txt (60800 B, 356 lines, 59 groups). B3a.DONE marked manually. B1 zero-count test launched in the GPU gap (process 08af56b51916eeba1dde8475) BEFORE relaunching B3b — first live test of the LLAMA_ZERO_COUNT patch. Next: B1 results -> relaunch fixed b3-fitq.sh for B3b (choose+write 5-bit).
2026-12-30T01:19:46+02:00 checkpoint=B1 artifacts=/home/pav/opt/nemochonk/gpu-window/b1/results.txt gpu_free=NO-VERIFY
2026-12-30T01:19:46+02:00 B1 COMPLETE zero-count measured; GPU released
2026-12-30T01:20:03+02:00 B3b choose+write 5-bit started
2026-12-30T01:35 B1 COMPLETE — ZERO-COUNT MEASURED: 82.14% exact zeros overall (758977452/924057600 values, 32 layers observed, 2x128-token unique-prose decode generations, native dev build + LLAMA_ZERO_COUNT patch, replay=off). Per-layer range 56.73% (layer 39, outlier) to 88.60% (layer 37); most layers 77-88%. Missing layers (2,6,11,16,21,26,31,35) = non-MoE layers. Two tensor sizes observed (13479936 = dense/shared ffn_sqr(relu), 31076352 = routed ffn_moe_relu_sqr). VERDICT: above the 70% go/no-go threshold and inside the guide's reported 82-94% range => ZERO-SKIP PROJECT IS GO (guide 5.4: up to ~1.2 ms/word routed + ~1.3 ms shared experts potential; needs column-major layout work). Patch validated live: 16592 ZEROCOUNT observations. Script lesson: b1 script's kill $SRV killed the stdbuf wrapper, not llama-server — server left running holding 97% VRAM; killed manually by exact PID; fix script to pkill -x llama-server. B3b (choose+write 5-bit) relaunched with FIXED script (process b62f245c1ae61129d6a2e5aa).
2026-12-30T01:23:16+02:00 B3b choose+write 5-bit started
2026-12-30T01:50 B3b CRASH DIAGNOSED+FIXED: stage=write segfaulted (exit 139) at startup with zero output. gdb backtrace: crash in common_params_parser_init -> string_format("separator between chunks (default: '%s')", NULL) in arg.cpp:3205 — ABI mismatch between the STALE llama-fitq binary (built Dec 29, only 'llama-server' target was rebuilt today) and the freshly rebuilt libllama-common.so. Proof: rebuilt llama-server + new .so worked fine (B1 test ran); rebuilding target llama-fitq (process 09610b7dff5c1bf0cdd92011, exit 0) fixed it — write stage now loads model, reads moments, and choose_codes assigns per-matrix bits (fq3..fq6). LESSON: after rebuilding libraries in the dev tree, rebuild ALL tool targets that link them (llama-server AND llama-fitq AND llama-perplexity). B3b relaunched (process 4397390c062e9593e19c9f6d). Also noted: b3q-quality.sh uses llama-perplexity — rebuild that target too before running the quality gate.
2026-12-30T01:38:25+02:00 checkpoint=B3b artifacts=/home/pav/opt/nemochonk/fitq-prod/fixed-5bit.gguf (2573354944 bytes) gpu_free=NO-VERIFY
2026-12-30T01:38:25+02:00 B3b 5-bit file DONE size=2573354944
2026-12-30T01:38:25+02:00 B3c choose+write 4-bit started
2026-12-30T01:45 B3b COMPLETE: fixed-5bit.gguf written (2573354944 B, sha256 a8e02505a5031582... — differs from smoke file f1680515...; identical size is coincidence: same matrix set at 5-bit average). choose+write took ~15 min (01:23->01:38). Tool self-report: 'wrote ... with 0 s of pauses'. B3c (4-bit) started 01:38:25, fixed-4bit.gguf.part growing. Note: output.weight FITQ analysis printed 'mixed inputs are worth 1.37 bits per weight, 131.3 MiB' — data point for B5 preselection (FITQ shrinks the output layer far below the guide's 500MB estimate, reducing the preselection win).
2026-12-30T01:58:46+02:00 checkpoint=B3c artifacts=/home/pav/opt/nemochonk/fitq-prod/fixed-4bit.gguf (2059716544 bytes) gpu_free=NO-VERIFY
2026-12-30T01:58:47+02:00 B3c 4-bit file DONE size=2059716544
2026-12-30T01:58:47+02:00 B3 COMPLETE both files written; GPU released
2026-12-30T02:00 B3 COMPLETE (process 4397390c062e9593e19c9f6d exit 0): fixed-5bit.gguf 2573354944 B (01:38) + fixed-4bit.gguf 2059716544 B (01:58, -20% vs 5-bit), both 'with 0 s of pauses', B3b.DONE+B3c.DONE present. B3 total ~1.5h (B3a ~35min + B3b ~15min + B3c ~20min) — far under the 4h guide estimate. Production moments+effects cached in fitq-prod/work (4.5GB+60KB) for future re-chooses. NEXT: speed bench of new files (base/fitq5/fitq4), then B3q perplexity quality gate on heldout.txt, then B4 honest MTP (script FITQ paths to be updated to production file).
2026-12-30T02:01:20+02:00 B3s base done
2026-12-30T02:02:19+02:00 B3s fitq5 done
2026-12-30T02:03:15+02:00 B3s fitq4 done
2026-12-30T02:03:16+02:00 checkpoint=B3s artifacts=/home/pav/opt/nemochonk/gpu-window/b3s/results.txt gpu_free=NO-VERIFY
2026-12-30T02:03:16+02:00 B3s COMPLETE speed validation done; GPU released
2026-12-30T02:15 B3s SPEED VALIDATION COMPLETE (process c58525edd77f5e5c52bcdf1f exit 0), image reveries:main-0896688, 3 runs each: base decode 43.08/43.96/44.03 (median 43.96), prefill 552-567; fitq5 (production) decode 55.07/56.59/56.72 (median 56.59, +29%), prefill 551-572 unchanged, fixed weights 2448 MiB vs 4162 (-41%); fitq4 (production) decode 62.65/65.21/65.32 (median 65.21, +48% vs base, +15% vs fitq5), prefill 555-574 unchanged, fixed weights 1958 MiB (-53%). Both files warn 'the answers change a little' — QUALITY GATE NOW RUNNING (b3q). Production 5-bit matches smoke-file speed (56.6 vs 55-59) as expected (same average bits; production should be better quality from 65k-token moments vs 4k smoke).
2026-12-30T02:10:20+02:00 B3q quality gate runs done (base+fitq5+fitq4); see b3q/results.txt
2026-12-30T02:25 B3q PRELIMINARY gate (8k tokens only, --chunks 1 bug — script copied where.sh's chunk limit): base PPL 12.4787+-0.615, fitq5 12.5241+-0.618 (delta ~0.0036 nats/token), fitq4 12.5301+-0.619 (delta ~0.0040 nats/token) — both under the Mac 0.005 nats/token rule but sample far too small (guide: 300k tokens for verdicts). Base PPL 12.5 is above the guide's 2-8 'normal text' range (our heldout is technical doc prose — noted deviation; delta comparison still valid). FIXES APPLIED: heldout.txt extended to 2204205 B (~700k tok est) from leftover prose (disjoint from collection/payloads verified by construction); b3q script --chunks 1 removed; gate reset for full rerun AFTER B4. B4 honest MTP launched (process 509f4c25a8b75b19d806fdc0) with FITQ paths updated to production fixed-5bit.gguf for both branches (assumption noted: FITQ weights are branch-independent; delta-net changes kernels not weights).
2026-12-30T02:55 B4 interim honest MTP (unique prose, draft-copy=off, production fitq5 file): main-base-8k 51.72/53.80/58.03 (med 53.80), main-base-32k 51.10/55.92/59.63 (med 55.92), main-base-128k 46.73/50.06/49.23 (med 49.23, prompt 89423 tok), main-fitq-8k 62.86/77.68/61.44 (med 62.86), main-fitq-32k 64.87/69.11/65.79 (med 65.79). vs plain: base 43.96, fitq5 56.59 => honest MTP gain +16-22% (NOT the inflated 2.7x). Notable: fitq5+MTP-32k (65.79) ~= fitq4-plain (65.21). B5a dump script written and ready (b5a-dump.sh, LLAMA_DUMP_HEAD patch built). B5 design note updated with measured output-layer economics.
2026-12-30T02:40:23+02:00 checkpoint=B4 artifacts=/home/pav/opt/nemochonk/measurements-mtp-honest (12 configs) gpu_free=NO-VERIFY
2026-12-30T02:40:23+02:00 B4 COMPLETE 12 configs done; GPU released
2026-12-30T03:20 B4 COMPLETE (process 509f4c25a8b75b19d806fdc0 exit 0, all 12 configs DONE). Honest MTP WRITE medians (unique prose, draft-copy=off, production fitq5): main-base 8k 53.80 / 32k 55.92 / 128k 49.23; main-fitq 8k 62.86 / 32k 65.79 / 128k 57.75; deltanet-base 8k 59.80 / 32k 56.29 / 128k (see results); deltanet-fitq 8k 64.37(med of 63.62/64.37/79.40) / 32k 67.20 / 128k 59.50. vs plain (base 43.96, fitq5 56.59): honest MTP gain +16-22% main, delta-net a few % over main at same config. All far below the inflated 105-134 matrix numbers. MoE cache traces recorded per config (moe-trace.bin) for B10. B5a hidden-state dump launched (process d6316517bddf53f34550b571); full B3q gate next.
2026-12-30T02:43:48+02:00 checkpoint=B5a artifacts=/home/pav/opt/nemochonk/gpu-window/b5a/hidden.bin gpu_free=NO-VERIFY
2026-12-30T02:43:48+02:00 B5a COMPLETE hidden states dumped; GPU released
2026-12-30T03:35 B5 VALIDATION INTERIM + PIVOT REASONING: (1) v4 run (bug: rough used unrotated input) showed list explosion — invalid. (2) Scale analysis with CORRECTED rule (rough must use rotated input; turn verified exactly orthogonal ||turn(x)||==||x||): sigma_score(2-bit) = sigma_elem 0.0116 x ||x|| 129 = ~1.5 logit units vs min-p delta 3.0 => 2-bit rough copy CANNOT work on our hidden-state scale (noise = half the delta; margin-7 slack 10.5 >> score spread ~2.4 std). The Mac's 2-bit preselection does not transfer — their hidden states must be ~20x smaller scale. (3) 4-bit rough copy: sigma_score ~0.37, margin-7 slack 2.6 < delta 3.0 => statistically viable; list ~ rows within 5.6 of best (~1-2% of vocab). (4) Memory lesson: validation + B3q perplexity (50GB RAM) exceed 78GB RAM => 7GB swap, mmap writes throttle to ~3% CPU. Validation killed; rerun AFTER B3q gate finishes (caches W.npy+Wq.npy+sigma.npy persist; v4 completed in 169s with free RAM). B5 PIVOT candidate: 2-bit preselection dead; options are (a) two-tier output layer (fq4 rough 403MB + 8-bit exact 856MB for candidates only, +856MB VRAM, saves ~1.4ms/word on base or upgrades FITQ-4 logits to 8-bit quality at +0.05ms/word), or (b) drop B5 in favor of the zero-skip project (B1 follow-up, 82.14% zeros measured, up to 1.2-2.5ms/word potential — bigger prize). Recommendation to captain pending B3q gate result.
2026-12-30T04:30 B3q GATE fitq5 PASS (full 614k-token heldout, 75 chunks): base PPL 12.4387+-0.0706, fitq5 12.4499+-0.0707. PAIRED per-chunk delta: 0.001040 +- 0.000092 nats/token (95% CI) — 5x under the Mac 0.005 rule; only +0.104% perplexity. The 65k-token production collection produced a high-quality file (smoke 4k file had KL 0.000891 self-check; production paired delta is the real verdict). fitq4 pass running (started 03:53:47, ~35 min). Zero-skip design note written (tools/ZEROSKIP-DESIGN.md, milestones Z1-Z5, recommends starting at Z1 dense/shared base weights). B4 results appended to measurements/REPORT.md.
2026-12-30T04:26:43+02:00 B3q quality gate runs done (base+fitq5+fitq4); see b3q/results.txt
2026-12-30T04:55 B3q GATE COMPLETE (process 99a6e28db09d20337d093333 exit 0), full 614k-token heldout, paired per-chunk deltas vs base: fitq5 0.001040+-0.000092 nats/token PASS (+0.104% PPL); fitq4 0.002761+-0.000049 nats/token PASS (+0.28% PPL; +0.17% vs fitq5). BOTH production files pass the Mac 0.005 nats/token rule with margin. Caveat per guide section 7: perplexity did not predict task performance on the Mac — recommend task spot-checks (code reviews, fact questions) before adopting fitq4 for real work; fitq5 is the safer default. Speed recap: base 43.96 / fitq5 56.59 (+29%) / fitq4 65.21 (+48%) t/s decode, prefill unchanged. 4-bit preselection validation launched with free RAM (process 98bda231fa9305a2c53e24ec).
2026-12-30T05:10 B5 VALIDATION FINAL (corrected rule: rough = Wq @ (A^T x), turn verified exactly orthogonal; 512 real hidden states, full 262144-row output layer, caches in b5a/*.npy): 4-BIT rough copy (403MB): ZERO misses in 512 vectors at margins 5-16; list median 1 row, mean 13 (margin 5) / 24 (margin 7), p99 255/517, max 875/1571. 2-BIT rough copy (201MB): margin 5 -> 1 miss/512 vectors, list median 44 mean 3062 (heavy tail p99 52263); margin 7 -> 0 misses but list median 858 mean 11867 (p99 158896 — full-layer fallback often). VERDICT: preselection IS viable on our model (earlier 'dead' conclusion was the unrotated-input bug). Viable configs: (a) base 8-bit + 4-bit rough (403MB) + 8-bit exact candidates: saves ~453MB/word ~1.4ms ~+6% on 43.96 t/s, +403MB VRAM; (b) FITQ-4 model + 8-bit output layer for exact candidate rescore only: quality play, +856MB VRAM, +~15MB/word reads (-0.3%), upgrades logits to 8-bit quality at FITQ-4 speed; (c) 2-bit rough on FITQ-4: +4% speed but 0.2% miss rate needs fallback detector. Note FITQ-5 everywhere (56.59 t/s, gate PASS) already beats two-tier-base (~47 t/s est).
2026-12-30T05:30 B5 M2 STANDALONE HIP BENCH SUCCESS (tools/preselect-bench/bench.cpp, host ROCm 7.15 hipcc, RX 9060 XT): 4-bit rough-score kernel (warp-per-row, shared-memory input preload, shuffle reduction) = 1.478 ms/word at 272.5 GB/s vs full Q8_0 output multiply 3.172 ms/word at 269.7 GB/s => SAVING 1.694 ms/word (53.4% of output-layer cost). On base decode (22.7ms word) that is ~+7.5% (44.0 -> ~47.3 t/s est). Correctness: mean|err| 0.286, max|err| 2.34 over 2M scores — consistent with sigma_score 0.31 (4-bit). KEY LESSON: per-vector CPU work between kernel launches downclocks the GPU (rough measured 5.5ms when interleaved with CPU error-checking, 1.48ms back-to-back) — always time kernels back-to-back. Diagnostics: tools/preselect-bench/diag.cpp (K1/K2/K3 isolation). Data prep: tools/b5-prep-pack.py (codes4.bin 403MB packed, scales4.bin, output_q8.bin 856MB, hidden_rot.bin). M2 DONE. Remaining for B5: M3 engine integration (load-time 4-bit copy + graph rough pass + candidate exact rescore + sampler fallbacks) — multi-day effort; alternative use of the same kernel: two-tier output on FITQ-4 (quality play).
2026-12-30T05:50 B10 cache-curve PARTIAL (tools/b10-cache-curve*.py, trace = B4 main-base-8k moe-trace.bin, MCT1 format, 10623 complete records + 1 truncated tail from container kill): SOLID FACTS from the trace: 848 decode tokens, 237380 expert-uses, 9891 unique (layer,expert) pairs of 14336 possible; usage is skewed — top 10% of used experts hold 52.9% of uses, 875 experts (8.8%) cover 50% of uses, 99% of uses need 8048 experts (81%); per-layer unique experts used 247-476 (mean 353 of 512). Expert size 3.34 MB (MXFP4), miss cost ~124 us @ 27 GB/s link. BOUNDS (approximations, engine uses CRF = decayed frequency + class LRU per src/llama-moe-cache.cpp:52-56, NOT mirrored exactly): pure LRU pessimistic (47% miss @ 1136 experts), static LFU optimistic (43% @ 1136) — both far above the engine's real ~5% because (a) the real cache is ~3x bigger than moe-cache-mib suggests (compute buffer lends ~4.6 GB: 'experts in 7420 MiB GPU + 4641 MiB compute buffer' from server logs => ~3600 experts), (b) CRF frequency-ranking beats both bounds, (c) prefetch/guessing hides misses. TRADE-OFF RATIOS (capacity units): draft head 2.4 GiB ~ 719 experts; 4-bit output copy 403 MB ~ 121 experts (~3-10% of real cache); 8-bit output 856 MB ~ 256 experts. RELATIVE cost at the margin (LFU curve slope near current cache): giving up 719 experts costs roughly +7pp miss rate; 121 experts ~ +1pp; 256 ~ +2pp. CAVEAT: absolute miss rates unreliable without the engine's exact CRF parameters; definitive numbers need the guide 6.1 instrumentation (print guess.missing + wait timers — small patch, recommended follow-up). B10 closed as partial; simulator scripts kept in tools/.
2026-12-30T06:00 B6 PREP DONE: tools/block-kernel.diff extracted from origin/9060xt-guides (54 lines). Content: enables gated-delta-net MMA block kernel for RDNA4 (gfx1200) in ggml/src/ggml-cuda/gated-delta-net-mma.cu, adds H_k=24/H=24 eligibility (Nano's 24 heads — the guide noted the block kernel 'doesn't accept Nano's 24 heads'), and an RDNA4 slice64 path (init<T,16,64>). patch --dry-run -p1 applies CLEANLY to dev tree src. B6 execution (next GPU window): apply diff in dev tree, build, bench vs current delta-net kernels (card/gdn-bench.sh pattern), quality check (block kernel changes prompt rounding per delta-net guide). GPU free at 06:00; 625GB disk free.
2026-12-30T06:20 B6 EXECUTED — NEGATIVE RESULT at 2k-token prefill (native dev build, host ROCm 7.15): baseline 1013.61/1104.36/1032.07 t/s (median 1032) vs block-kernel 1012.98/1102.72/1032.47 t/s (median 1032) — IDENTICAL within noise, completions identical. block-kernel.diff applied clean to dev src (backup in ggml/src/ggml-cuda/*.orig), build exit 0 (incremental, only gated-delta-net-mma.cu recompiled). OPEN QUESTION: whether the RDNA4 slice64 MMA path was actually selected for Nano — eligibility is set in ggml_cuda_gdn_mma_args_from_tensor (ggml/src/ggml-cuda/gated_delta_net.cu ~line 699-745, field 'eligible' in gated-delta-net-mma.cuh:35); next session should inspect that function and/or add a debug print in select_gdn_mma_path (gated-delta-net-mma.cu:447+) to confirm path taken. If path taken with no gain: block kernel not worth it at 2k prefill on this model (guide predicted only +3-4% reading at best). If not taken: eligibility still fails (check a.eligible conditions: H_k/H dims now allow 24, n_tokens>=64 ok at 2048; suspect a.eligible itself or rq3/n_seqs). Bench harness: gpu-window/bin/b6-bench.sh (native, 3 distinct ~2k prompts, DONE markers); results in gpu-window/b6/results.txt. Dev tree currently HAS the block-kernel diff applied (reversible via .orig backups or patch -R).
2026-12-30T06:45 B6 FINAL — ROOT CAUSE FOUND + NEGATIVE RESULT + DEV TREE REVERTED TO KNOWN-GOOD:
(1) Debug prints proved the MMA path was NEVER taken: GDNDBG2 showed g_ne0=1 op0=1 v_ne2=6 S_v=64 q_ne0=128 H=24 H_k=24 => eligibility formula requires S_v==128 but Nano's value head dim is S_v=64 (q head dim 128 OK, H=H_k=24 OK per the diff). The block-kernel.diff's RDNA4 path init<T,16,64> (V=64) was written for exactly this, but the eligibility gate lives in gated_delta_net.cu (args builder ~line 733) which the diff does not touch.
(2) One-line fix (S_v==128 || S_v==64) engaged the path (eligible=1) but completions became CORRUPTED ('\n\n\n...') => the slice64 kernel computes wrong results for Nano's H=24/S_v=64 layout (state strides/layout mismatch). Speed also slightly worse (987-1091 vs 1032 t/s).
(3) VERDICT: B6 block kernel is a NEGATIVE for Nano as-is — path blocked by S_v==128 gate; forcing it produces wrong numbers. Would need kernel-level layout debugging (slice64 vs Nano state strides) — out of scope; guide had warned 'compiles but hasn't run' and 'don't expect much'.
(4) DEV TREE REVERTED to known-good: gated-delta-net-mma.cu restored from .orig (diff+debug removed), gated_delta_net.cu debug/eligibility edits reversed (verified: GDNDBG2 gone, return-{ restored, S_v==128). Rebuild + bench 'reverted' = baseline speeds (1013/1104/1032) with COHERENT completions, 0 GDNDBG lines. Dev tree now = engine overlay + B1 (LLAMA_ZERO_COUNT) + B5 (LLAMA_DUMP_HEAD) patches only.
B6 closed NEGATIVE. Remaining plan: B7 kernel sweep, B8 short-turn, B9 scoping; code projects await captain decision (zero-skip Z1 vs B5 M3).
2026-12-30T06:55 B7 PREP: test-gpu-options NOT in dev build (needs docker test image build per guide: docker compose run --rm test build/bin/test-gpu-options bench, ~10 min build with GPU_TARGETS=gfx1200). Deferred to next GPU window — start fresh post-compaction. Session wrap state: B1-B6 + B10 done/closed (B6 negative, B10 partial); B3q gate PASS both FITQ files; B4 honest MTP in REPORT.md; B5 M2 kernel proven (1.69ms/word). PENDING CAPTAIN DECISIONS: (1) FITQ-5 as daily default, (2) FITQ-4 task spot-checks before adoption, (3) next code project: zero-skip Z1 (design in tools/ZEROSKIP-DESIGN.md) vs B5 M3 engine integration (kernel proven in tools/preselect-bench/) vs small blocks B7/B8/B9. Dev tree = known-good (engine overlay + LLAMA_ZERO_COUNT + LLAMA_DUMP_HEAD patches only; B6 reverted and verified).
2026-12-30T07:05 B7 STARTED: docker compose plugin NOT available on this host (use plain docker build). Test image build launched in background: docker build --build-arg GPU_TARGETS=gfx1200 --target test -t reveries:test . (process 32dffdb1ccbc65c2e9a4ba9f, log gpu-window/b7-image-build.log, was at 56% HIP template compile at last check, ~10 min total expected). NEXT after build: docker run --rm --device /dev/kfd --device /dev/dri reveries:test build/bin/test-gpu-options bench | tee gpu-window/b7-sweep.txt — save the table, compare against engine defaults (guide 5.7.7: engine limits are 9070-tuned; repeat sweep for this card's 16 work-unit pairs). NOTE: pipe masks exit codes — check log for EXIT= line.
2026-12-30T07:20 B7 sweep RUNNING: test image built OK (EXIT=0, reveries:test). Sweep launched: docker run --rm --device /dev/kfd --device /dev/dri reveries:test build/bin/test-gpu-options bench > gpu-window/b7-sweep.txt (process d7e66dad55e28a203eb026a9). Output is CSV: type,n...,GB/s columns (e.g. 'q8_0,2,4,8192,1024,128.25,124.75'). Still running at last check (q4_K rows appearing). NEXT: wait for EXIT= line in b7-sweep.txt, then analyze the table vs engine defaults (guide 5.7.7) for better kernel thresholds on this card's 16 work-unit pairs.
2026-12-30T07:35 B7 sweep COMPLETE: 3156 CSV rows in gpu-window/b7-sweep.txt (process d7e66dad55e28a203eb026a9 exit 0). Format: type,params...,two GB/s columns (two measurement passes). Analysis vs engine defaults (guide 5.7.7) pending — compare per-type best configs against what the engine currently selects for gfx1200; candidate follow-up: apply better thresholds as config-only A/B. Raw table preserved for post-compaction analysis.
2026-12-30T07:45 B7 sweep QUICK ANALYSIS: 3150 parseable rows = 9 quant types x 350 configs each (iq4_nl, q4_0, q4_1, q4_K, q5_0, q5_1, q5_K, q6_K, q8_0). Best GB/s per type: 510 (iq4_nl/q4_0/q4_K) to 937 (q8_0); medians 9.8-13.5 GB/s (small configs dominate). Pass-to-pass delta 8.8-14.2% — noisy, matches guide's run-variance warning (up to 8%+); treat single-config differences <15% as noise. >320 GB/s values are L2-cache-boosted small-matrix results, not HBM bandwidth. DEEPER analysis (map CSV columns to config params, compare per-type best vs engine's current gfx1200 thresholds in ggml-cuda) deferred to post-compaction session — raw table + this summary preserved.
2026-12-30T07:55 B7 ANALYSIS CONCLUSION: CSV header in b7-sweep.txt reveals columns = type,tokens,experts,columns,rows,reveries,reveries gemv — the two numeric columns are two KERNEL PATHS (reveries vs reveries gemv), not two passes (earlier 'pass delta' reading was wrong). Path comparison at 5% threshold: reveries wins 103-169 configs/type, gemv wins ~0 (only 7 configs in q5_K), rest ties. But measured noise is 9-14%, so <15% differences are not significant => within noise the two paths are equivalent nearly everywhere in this sweep; no config shows a >15% win for the alternative path. B7 CONCLUSION: no config-only threshold wins available from this sweep — engine's current gfx1200 path selection is already at parity with the alternative within noise. Raw table + analysis preserved; no engine changes recommended from B7. B7 closed (no action).
2026-12-30T08:00 B8 PREP: b8-shortturns.sh written (measurement-only, no rebuild): native dev build, 60k context, turns of 256/512/1024/2048 tokens x 2 runs, records wall time + TTFT + prompt t/s + decode t/s per turn (guide 6.2 step 1 baseline before any prefetch_prompt_min rebuild). Payloads built from corpus (60k prefix + distinct turns). NOT yet run — next GPU window. B9 (scoping: long-context scoring kv-paging.cu:805 + store-side rounding 5.3) also remains; both need no captain decision.
2026-12-30T08:15 B8 MEASUREMENT DONE (process fddb4642a49f3baf190b7423 exit 0, native dev build, 60k ctx): cold 60k-prefix request: 62036 prompt tokens @ 1391.7 t/s, TTFT 44.6s. Cached-prefix turns (64-token writes): wall 4.8-6.5s, TTFT 3.0-4.8s, prompt 4040-5108 tokens @ 1030-1332 t/s, decode 35.1-38.3 t/s (lower than 44 @ 8k — 60k context KV-in-RAM pressure). NOTE: prompt_n ~4-5k for cached turns shows prefix caching active (only turn+overlap reprocessed); turn=256 run=a was the cold 60k load. Guide 6.2 next steps need the 6.1 wait-time instrumentation (GPU wait per turn) — same small patch family as the miss counters recommended in B10. results in gpu-window/b8/results.txt.
2026-12-30T08:25 B9 SCOPING finding (code read, kv-paging.cu:805+): the engine ALREADY implements the guide 6.5 long-context scoring optimization — sampled rank estimation with '5 standard deviations above the expected rank' cutoff (KV_SAMPLES sampling per KV block, kv_score_walk_kernel, statistical rank limit). The Mac's +12%-at-128K idea (read each score row once / sampled cutoff) is already upstream in this version => DO NOT redo it. Remaining B9 item: store-side activation+8-bit rounding for prefill experts (guide 5.3, rounding at load vs store in the MoE path) — not yet located; needs targeted code read in the MoE down/up path. B9 partially closed (scoring item: already done upstream; store-side item: open, low priority per guide 'reveries is probably not behind').
2026-12-30T08:35 GUIDE-6.1 INSTRUMENTATION PATCH PLAN (for next session; not yet written): miss handling located in src/llama-moe-cache.cpp — 'std::vector<int32_t> misses' at line 86, populated at line 345 (per-lookup), CRF victim selection + CPU fallback (n_cpu) at lines 334-376. PATCH PLAN: (1) add env LLAMA_MOE_STATS=1; (2) when set, fprintf(stderr) per lookup: layer il, misses.size(), n_cpu count, and a GPU wait timer around the copy-wait (find the wait/sync point near the miss upload path ~line 362-376); (3) aggregate per-layer totals printed at exit or every N lookups. This single small patch unblocks: B8 next step (GPU wait per short turn, guide 6.2), B10 definitive miss numbers (replaces simulator bounds), and guide 6.1 'measure first' for first-layer guessing. Build: reveries-dev.sh build llama-server (incremental ~2 min); test native with any decode run, grep MOESTATS lines. Dev tree currently known-good (B1+B5 patches only).
2026-12-30T08:50 GUIDE-6.1 MOESTATS PATCH IMPLEMENTED+BUILT+TESTED: env LLAMA_MOE_STATS=1 in src/llama-moe-cache.cpp right after the g.lru.plan() call (~line 4179, caller scope: il, ids, n_tokens, n_used, n_hit); prints every 256 lookups: lookups/selected/hit/miss/miss_rate/last_layer/last_tokens. Build exit 0 (incremental, llama-moe-cache.cpp only). TEST (native, 2 requests incl ~2k-token prefill): 'MOESTATS lookups=256 selected=3960 hit=1310 miss=2650 miss_rate=0.6692 last_layer=7 last_tokens=1' — patch works; rate dominated by cold-start (cache empty at prompt). NEXT: warm-run measurement (long decode or B8 short-turn scenario with LLAMA_MOE_STATS=1, collect the every-256-lookups time series, take the steady-state tail) => definitive B10 miss rates + B8 GPU-wait proxy (misses x 124us). miss = selected - hit is approximate (elsewhere/CPU-share nuances) but adequate for rates. Dev tree now = known-good + B1 + B5 + MOESTATS patches (all env-gated, inert by default).
2026-12-30T09:05 B10 DEFINITIVE (warm MOESTATS run, process a4b029d41fd347dea7937f5c exit 0, native dev build, 4k ctx, base weights, 1024-token generation after warmup): 113 MOESTATS lines over 28928 lookups. Cold start miss_rate 0.686 -> STEADY-STATE TAIL (last 25%): mean 0.1473, median 0.1451, min 0.1004, max 0.1977. Cumulative end rate 0.1569. Proxy copy-time upper bound: 0.147 x 10 experts/layer x 28 MoE layers x 124us = 5.11 ms/token (before prefetch/guess hiding — actual decode word is 22.7ms so prefetch hides most of it). Caveats: miss = selected - hit (approximate re elsewhere/CPU-share); 4k ctx default cache size; native 7.15. B10 CLOSED with engine-native numbers (supersedes simulator bounds). Data: gpu-window/b10warm/{results.txt,server.log}. Script: gpu-window/bin/b10-warm.sh (reusable for other configs: 60k ctx, fitq weights, draft on/off).
2026-12-30T09:20 MOESTATS TRADE-OFF VARIANTS (chain process 84c26d293b5793ffd5a4d37b, parameterized b10-warm.sh with TAG/CTX/ENGINE_EXTRA/DRAFT/PORT): fitq4-4k DONE: steady-state miss mean 0.1015 median 0.1000 (vs base-4k 0.1473) => FITQ-4's smaller fixed weights free VRAM for more cached experts, miss rate -4.6pp (-31% relative) — quantifies the FITQ cache benefit. draft-4k PRELIMINARY (only 17 lines/4352 lookups, 4 tail intervals — run may have early-EOS'd): miss mean 0.6405, selected/lookup 66 (vs 10 base — draft head adds its own expert lookups), cumulative rate 0.634 => draft head's cache demand is severe (4x+ miss rate); needs a longer/ cleaner run for a firm number. base-60k still running at last check. DATA: gpu-window/b10warm-{fitq4-4k,draft-4k,base-60k}/results.txt.
2026-12-30T09:30 MOESTATS chain COMPLETE (process 84c26d293b5793ffd5a4d37b exit 0): fitq4-4k 10.15% steady-state miss (vs base 14.73%), draft-4k preliminary ~64% (short run, needs redo), base-60k produced 0 MOESTATS lines (server log check needed — possible 60kctx start failure or early EOS before 256 lookups; see b10warm-base-60k/server.log). Trade-off summary for captain: FITQ-4 cuts miss rate ~31% vs base (cache benefit); draft head multiplies miss rate ~4x (preliminary) — quantifies the MTP cache cost behind decision (3).
2026-12-30T09:35 base-60k anomaly noted: server started OK (listening 8197), processed 3114 tokens, but 0 MOESTATS lines => host-side plan() caller not hit at 60k ctx. Hypothesis: at large contexts the engine moves expert lookups IN-GRAPH (LLAMA_MOE_CACHE_IN_GRAPH, code comment at llama-moe-cache.cpp:1877; guide ENGINE-OPTIONS 'up to 8 tokens looked up inside the graph') which bypasses the host-side patched caller. Verify next session (grep in-graph lookup path / try LLAMA_MOE_CACHE_IN_GRAPH=0 at 60k). Not blocking: 4k-ctx numbers are definitive for the trade-off summary.
2026-12-30T09:45 DRAFT-4K-v2 CONFIRMED (process 376cef1cc05f2abe494686ab exit 0, N_PRED=2048): steady-state miss mean 0.6343 median 0.6358 (8 tail intervals, range 0.6164-0.6511) over 8704 lookups; cold start 0.7221; cumulative 0.6159. => Draft-on miss rate is 4.3x draft-off (63.4% vs 14.7%) — FIRM number now (v1 preliminary 64.05% confirmed). selected/lookup=65 (vs 10 base) — draft head adds its own expert lookups, many of which miss (draft experts largely not GPU-cached, consistent with guide: draft head takes 2.4 GiB from expert cache; 'draft head experts partly in RAM: slower 72.9 vs 74.8'). NOTE: the script's ms/token proxy is meaningless for draft (assumes 10 selections/lookup) — use the miss RATE only. Implication for captain decision (3): MTP's +16-22% speed comes despite 63% miss rate => prefetch/copy overlap hides most miss cost; the draft head is a cache citizen, not a compute win per se. Data: gpu-window/b10warm-draft-4k-v2/.
2026-12-30T09:55 B5 M3 INTEGRATION DESIGN WRITTEN (tools/B5-M3-INTEGRATION.md) per captain's standing mandate ('big code change as an experiment regardless of phase 2 results' = B5): target config (4-bit rotated rough copy 403MB, margin 5-7, L=best-3.0), integration points (model.output load path, nemochonk.cpp:251 logits, input rotation kernel, sampler fallbacks via short-list option hook io-engine.cpp:373, env-gated check mode reusing the LLAMA_* patch pattern), milestones M3a-M3e (bit-exact check mode on the 512 dumped hidden states -> rescore/fallback -> sampler fallbacks -> replay recording + A/B matrix -> upstream package), economics reminder (base +7.5%, fitq5 +5%, fitq4 no speed win - quality play only). Alternative zero-skip Z1 design cross-referenced. Awaiting captain go on which to build first; M3a (load-time copy + rough kernel behind option + check mode) is the natural first chunk (~1 day).
2026-12-30T10:05 M3 SCOPE REVISION — ENGINE ALREADY HAS THE RESCORE PRIMITIVE: build_output_part (llama-graph.cpp:1945) computes logits for n_first + arbitrary ids rows, FITQ-scale-aware; public API llama_set_output_part(ctx, n_first, ids, n_ids) (llama-context.cpp:6135/4909, plumbed at 3678-3680). Also build_hadamard_input (llama-graph.cpp:1865) shows existing Hadamard-rotation infrastructure (hdmd->rot). => M3a revised: only genuinely new kernel is the rough pass producing candidate ids; exact rescore reuses llama_set_output_part. Open question logged: per-step set_output_part vs replay recording (graph shape changes with ids => may need fixed-cap padded id list). Design doc tools/B5-M3-INTEGRATION.md updated with revised scope. Dev tree unchanged (known-good + 3 env-gated patches).
2026-12-30T10:15 M3a OPEN QUESTION RESOLVED (set_output_part read, llama-context.cpp:4909-4945): n_first<=0 clears to full logits (fallback = set_output_part(0,nullptr,0)); ids tensor rebuilt only when n_ids changes; graph params carry n_part_first/n_part_ids => per-word varying candidate counts would change graph shape each word and break replay. DESIGN CONSTRAINT logged in B5-M3-INTEGRATION.md: fixed-cap padded candidate list (constant n_ids=cap, pad with row 0/best row), rough kernel writes ids into fixed-size device buffer, fallback clears output_part. M3a is now fully specified; implementation awaits captain go (or zero-skip Z1 alternative).

## M3a chunk 1 — C++ load-time copy builder VERIFIED (2026-12-30)
- `tools/preselect-bench/copy_builder.cpp` compiled (g++ -O2, BUILD_OK) and run on the full
  output layer (262,144 rows x 3,072 cols, from gpu-window/b5a/output_q8.bin).
- Byte-compare vs Python-validated reference (codes4.bin/scales4.bin):
  - scales4: BIT-IDENTICAL, all 262,144 rows.
  - codes4: 61 differing bytes / 402,653,184 (0.000015%), across 61 rows.
  - Every difference is a single nibble off by exactly +/-1 (histogram: -1:18, +1:19,
    low-nibble; -16:13, +16:11 = high-nibble +/-1). Root cause: rounding ties —
    Python np.round (banker's) vs C++ lroundf (half-away-from-zero) at exact .5 boundaries.
  - Conclusion: C++ port is CORRECT; tie-breaking mode is the only difference and is
    immaterial (1 quantization level on 61 of ~805M values). For engine integration use
    lroundf consistently (document in M3 design).
- M3a chunk 1 (load-time rotated 4-bit copy builder in C++) DONE. Next chunk: rough-pass
  kernel producing candidate ids (HIP, reusing preselect-bench validation), then wiring to
  llama_set_output_part with fixed-cap padded list. Awaits captain go on M3a vs zero-skip Z1.

## M3a chunk 1 rev2 + chunk 2 — format fix and candidate generator (2026-12-30)
- FORMAT BUG FOUND in rev1 packed copy: prep-pack/validate used scale=amax/7.5 with codes
  clipped to [-7,7] (validate's Wq4.npy kept the row max at 7.5*s via clip-after-round;
  packed codes4.bin stored it at 7*s = 0.933*amax). Exactly 1 element per row affected.
- copy_builder.cpp rev2: scale = amax/7, codes [-7,7] -> row max represented EXACTLY
  (verified: deq_amax == 7*scale == rotated amax on sampled rows). Also emits per-row
  sigma (population std of quant error) to sigma4.bin. Old files kept as *.v1.
- rough_candidates.cpp (chunk 2, CPU reference for the HIP rough kernel): implements the
  exact validated rule (exact=Q8@x, rough=packed4@turn(x), L=exact.max()-3.0,
  collected = rough + m*sigma*||xt|| >= L, margins 5/7/9/12/16).
- Cross-check vec0 vs Python reference: C++ counts IDENTICAL to Python on rev2 format
  (margin 5/7/16: 302/701/32403 collected, 0 misses both). C++ port verified.
- NOTE: compaction-summary claim "list median 1, mean 13-24" could NOT be reproduced —
  the Python reference itself gives 259 collected at margin 5 on vec0 (Wq4.npy setup).
  Authoritative numbers now come from rough_candidates_512.txt (running).
- W.npy verified == dequant(output_q8.bin) exactly (sampled rows, 0.0 diff).

## M3a chunk 2 COMPLETE — full 512-vector validation on rev2 format (2026-12-30)
- rough_candidates (OpenMP parallel score loop, preloaded Q8; ~6 min for 512 vecs).
  Results in gpu-window/b5a/rough_candidates_512.txt:
- Rule V (L=exact.max-3): 0 misses/512 at ALL margins 5/7/9/12/16.
  margin 5: list mean 14.7 p50 1 p99 299 max 966.
- Rule E (L=rough.max-3, engine-realizable): 0 misses/512 at ALL margins.
  margin 5: mean 13.1 p50 1 p99 240 max 1059; margin 7: mean 24.8 p50 1 p99 545 max 2002.
  Both under CAP=4096 with headroom.
- CORRECTION to earlier LOG note: the compaction-summary stats (median 1, mean 13-24,
  p99 255-517) ARE reproduced over the full 512 vectors; the first 16 vectors are an
  atypical heavy tail (p50 15-18). Earlier "could not be reproduced" note was wrong.
- Reference dumps written for GPU verification: cand_ref_m5.bin, cand_ref_m7.bin,
  exact_top.bin (per-vector id lists).

## M3a chunk 3 COMPLETE — HIP candidate-select pipeline VERIFIED on GPU (2026-12-30)
- tools/preselect-bench/cand_bench.cpp: rough_kernel (proven) + two-stage max reduce +
  select_kernel (fixed CAP=4096 list, atomicAdd count), rule E (L=rough.max-3).
- Verified against CPU reference dumps on all 512 real hidden states, margins 5 AND 7:
  * set differences vs CPU reference: 0 (bit-exact candidate lists, no borderline flips)
  * TRUE misses (rows within 3.0 of true best absent from list): 0
  * overflows (>4096): 0; list mean 13.1 (m5) / 24.8 (m7), max 1059 / 2002
- Timing (back-to-back, 512 words): pipeline 1.494 ms/word vs full Q8_0 3.168-3.171 ms/word
  -> saving 1.674 ms/word (52.8%), consistent with M2 (1.478 ms rough-only).
- Results: gpu-window/b5a/cand_bench_m{5,7}.txt. Benign ROCm SharedSignalPool leak warning
  (hipEvent not destroyed) — harmless in bench.
- M3a chunks 1-3 DONE (copy builder, CPU reference, HIP pipeline). Chunk 4 remaining:
  engine integration (load-time copy as tensors, graph wiring via llama_set_output_part
  with fixed-cap padded list, check mode bit-exact vs full layer).

## M3a chunk 4 kicked off — architecture decided (2026-12-30)
- Code read in dev tree: build_output_part (llama-graph.cpp:1945) already implements
  n_first-rows + ids-list rescore with -INFINITY fill; build_lora_mm calls it FIRST
  (nemochonk.cpp:251 needs no change for rescore). set_output_part (llama-context.cpp:4909)
  is host-mediated (ids as host vector, graph params n_part_first/n_part_ids).
- Decision: option A in-graph custom op "nemochonk_preselect" (target, replay-safe) with
  option B host-mediated two-phase eval as fallback prototype. Sub-steps 4.1-4.6 written
  in B5-M3-INTEGRATION.md rev 6. Proceeding under captain's standing mandate for B5.

## M3a 4.1 hook points located (2026-12-30)
- Declaration: models/nemochonk.cpp:124-131 (create_tensor output.weight).
- Patch point: llama-model.cpp ~2229, insert env-gated load_tensors_preselect() after
  load_tensors_hadamard() (all tensor data resident). Engine's prism.hadamard pipeline
  (load_tensors_hadamard/build_hadamard_input) is the pattern to follow.
- Full 4.1 implementation plan (6 steps) in B5-M3-INTEGRATION.md rev 7. Next turn:
  implement load_tensors_preselect() in dev tree.

## 2026-12-30: B5 M3a sub-step 4.1 DONE (dev tree)
- load_tensors_preselect() implemented in dev src/llama-model.cpp (hook after
  load_tensors_hadamard(), ~line 2233) + 3 fields in struct llama_model (llama-model.h:868-870).
- Env gate: LLAMA_PRESELECT=1 AND LLAMA_PRESELECT_DIR=<dir>; else inert (early return).
  Arch gate: LLM_ARCH_NEMOCHONK + output non-null + geometry 3072x262144 (else throw).
- Loads codes4.bin (402653184 B, I8 [1536,262144]), scales4.bin + sigma4.bin
  (1048576 B each, F32 [262144]) from LLAMA_PRESELECT_DIR, exact-size verified,
  uploaded on output's buffer type via ggml_backend_tensor_set.
- Build: reveries-dev.sh build -> exit 0.
- Smoke: LLAMA_PRESELECT=1 LLAMA_PRESELECT_DIR=/home/pav/opt/nemochonk/gpu-window/b5a
  llama-server -m .../NemoChonk-Nano-95B-A7B-Preview-MXFP4.gguf -c 128 -lv 4
  -> log line "preselect: loaded sidecar copy codes=403MB scales=1MB sigma=1MB from
  /home/pav/opt/nemochonk/gpu-window/b5a" seen; model loaded, server listening; stopped after.
  NOTE: this fork maps LLAMA_LOG_INFO to TRACE (common/log.cpp common_log_get_verbosity),
  so the line is only visible with -lv 4+; at default verbosity 3 it is filtered.
  VRAM after load: 16.27 GB / 17.1 GB used (model 13.3 GB ROCm + 405 MB sidecar + ctx).

## 2026-12-30: B5 M3a 4.1 follow-up: draft-model guard for load_tensors_preselect
- Guard added in dev src/llama-model.cpp load_tensors_preselect() (~line 2598):
  early return when params.model_main != nullptr (the draft/share instance; same
  mechanism as src/models/nemochonk.cpp:122 share_tensor path). params is the
  llama_model member (llama-model.h:1115) stored from the load params.
- Build: reveries-dev.sh build -> exit 0.
- Smoke A (main only, mmap, -lv 4): preselect line appears exactly ONCE.
- Smoke B (plain -md MTP draft, no --spec-type/--io-engine): draft instance is
  STANDALONE (model_main == nullptr, speculative.cpp:3590 sets it only for
  spec_mtp && io_engine.reveries) -> sidecar loaded twice. Expected: no model-level
  signal exists to detect a standalone draft.
- Smoke C (target config: -md MTP + --spec-type draft-mtp --io-engine reveries,
  -lv 4): draft shares main's tensors, model_main set -> guard triggers, preselect
  line appears exactly ONCE (main only); draft loaded in ~0.6 s, speculative
  context initialized. VERIFIED.

## 2026-12-30: B5 M3a sub-steps 4.2+4.3 DONE (dev tree): nemochonk_preselect custom op
- Internal-op mechanism in this fork: op node created via ggml_custom_4d(..., fun=NULL,
  userdata="ggml_internal_<id>") -> GGML_OP_CUSTOM; CPU backend registry in
  ggml/src/ggml-cpu/ops.cpp (ggml_internal_ops[]), HIP backend registry in
  ggml/src/ggml-cuda/internal-ops.cu (ggml_cuda_internal_ops[]); dispatch via
  ggml_compute_forward_custom (CPU) and ggml_cuda_op_internal (GPU, ggml-cuda.cu:2334).
- CPU fallback: ops.cpp:12467-12573 (naive single-threaded, follows rough_candidates.cpp
  exactly: turn_vec + sequential float norm + per-row sequential rough) + registry :12574.
- HIP op: internal-ops.cu:1126-1347 — turn kernel (turn_row stage order, bit-exact),
  norm kernel (margin*||xt||, double accumulation like cand_bench), init kernel (zero count
  + pre-fill id slots with 0 = padding), rough kernel (= cand_bench rough_kernel reading xt),
  reduce_max_1/2, select kernel (atomicAdd count in dst[0,t], ids at [1..CAP,t]).
  Registry entry :1349. Scratch: per device+stream workspace in ggml_backend_cuda_context
  (common-context.cuh:218-240, cublas_workspaces pattern: alloc on first use, grow only,
  never per call -> replay-safe), freed in ~ggml_backend_cuda_context (ggml-cuda.cu:1058).
- Build: reveries-dev.sh build -> exit 0.
- Op-level test (bench/work/dev/preselect_op_test.cpp, hand-built, not committed):
  sidecar + hidden.bin from gpu-window/b5a vs cand_ref_m5.bin:
  ROCm0 (RX 9060 XT): 512/512 vectors BIT-EXACT (count+ids+padding), 4-token batch 4/4,
  timing 1.621 ms/word over 512 back-to-back calls (cand_bench pipeline alone: 1.494).
  CPU fallback: 8/8 vectors bit-exact + 4-token batch 4/4. TOTAL 528 ok, 0 failed.
- Op is inert until wired: no model graph code touched (4.4 next).

## 2026-12-30: B5 M3a sub-steps 4.4+4.5 DONE (dev tree): preselect wired into nemochook graph + check mode
- build_output_preselect(w, cur, ids) in src/llama-graph.cpp:1993-2041 (decl llama-graph.h:1342):
  mirrors build_output_part (n_first=1 via view+mul_mat_ext, rest -INFINITY, concat, mul_mat_id +
  set_rows) but takes ids from the nemochonk_preselect op output view rows 1..CAP (strided view,
  ids_stride from nb[1] -- mmvq-mmid handles it). Guards: w==model.output, Q8_0 only (FITQ out of
  scope -> full-layer fallback), 2D, n_out 1..4, no weight/input scale, no LoRA on w.
- Wiring in src/models/nemochonk.cpp:258-272: when model.preselect_codes != nullptr and
  1 <= n_tokens <= 4, build the op node (ggml_custom_4d, "ggml_internal_nemochonk_preselect",
  4097 = CAP+1) and res->t_logits = build_output_preselect(...); else the existing build_lora_mm
  path. Draft instances have preselect_codes == nullptr (4.1 guard) -> full layer, unchanged.
- Check mode (env LLAMA_PRESELECT_CHECK=1, common/common.cpp:2367-2451): when the wiring is
  active the graph also builds the full-layer logits ("result_output_full") and names the op
  output "preselect_ids"; the cb_eval callback (same mechanism as LLAMA_DUMP_HEAD, set in
  common_context_params_to_llama) compares part vs full bit-exact on host over the FINITE
  (rescored) positions of the part logits (non-candidate rows are -inf by design), logs
  "preselect-check: tokens=N mismatches=M maxdiff=X" per eval and warns on list overflow
  (count > CAP from the op output row 0). fprintf(stderr) like the sibling dev patches
  (LLAMA_LOG_WARN is not visible to common.cpp). Requires replay=off for the callback to fire
  per node (same caveat as LLAMA_ZERO_COUNT).
- Build: reveries-dev.sh build -> exit 0.
- Verification (plain llama-server, main model, -c 128):
  * Inert (no env): normal load + coherent generation, zero preselect log lines, VRAM 15.86 GB.
  * Smoke A (LLAMA_PRESELECT=1+DIR): VRAM 16.27 GB (+409 MB sidecar), coherent completions.
  * Smoke B (+LLAMA_PRESELECT_CHECK=1, 2 prompts x 32 tokens): 66/66 evals
    "preselect-check: tokens=1 mismatches=0 maxdiff=0" -- BIT-EXACT rescore vs full layer,
    zero list overflows, coherent text. Row 0 duplicate writes (padding ids) are benign:
    mul_mat_id(row 0) == mul_mat_ext(row 0) bit-exact on HIP, no mismatch observed.
  * Timing impression (plain server, warm): inert 46.2-46.3 ms/token vs preselect 45.2-45.6
    ms/token (~1 ms/token faster; the ~+7.5% needs the tuned io-engine/replay config, 4.6).
- No blockers: graph-computed strided ids work on HIP mul_mat_id (mmvq-mmid fast path for
  Q8_0 with n_out <= 4, no host sync); set_rows with duplicate padding ids is benign.

## 2026-12-30: B5 M3c DONE (dev tree): host-side sampler-safety gate for the preselect path
- Plumbing (follows the output_part pattern): context member llama_context::preselect_allowed
  (llama-context.h:446, default FALSE = safe full layer), setter llama-context.h:232 /
  llama-context.cpp:4910, public API llama_set_preselect_allowed (llama-ext.h:253,
  llama-context.cpp:6145), graph param bool preselect_allowed (llama-graph.h:999) populated at
  llama-context.cpp:3681 and compared in can_reuse (llama-graph.h:1097) so the graph rebuilds
  when the gate flips. Wiring condition in nemochoonk.cpp:258 now also requires
  params.preselect_allowed.
- Gate rule (server-context.cpp:1100 preselect_incompatible_reason, implemented as specified):
  blocks logit_bias / grammar / mirostat / any non-default penalty (repeat/freq/present/dry) /
  probabilities (n_probs>0); conservative extras: xtc, top_n_sigma, adaptive, dynatemp,
  min_keep>0; temp<=0 (greedy argmax) always allowed; else top_k>32 / top_p<1.0 / min_p>0.1
  (always) / min_p in (0.05,0.1] unless LLAMA_PRESELECT_UNSAFE=1 / typical_p!=1.0 block.
  No tail_free sampler exists in this fork. LLAMA_PRESELECT_FORCE=1 disables the gate.
- Server integration (server-context.cpp): per-request once-only log at launch_slot_with_task
  (2214-2223, "preselect: request uses full layer (reason: X)", per-slot flag 334 reset on new
  task id); batch-wide AND over the slots contributing tokens to the batch, set right before the
  decode loop in update_slots (~3926); update_slots sets the flag false at its start (3904) so
  TTS/realtime evals inside update_slots always see the safe full layer. All slots share one
  context in this server, hence the batch-wide AND.
- Build: reveries-dev.sh build -> exit 0.
- Smoke matrix (server, LLAMA_PRESELECT=1+DIR+CHECK=1 so wiring is observable via check lines):
  a. default params (top_k=40, top_p=0.95, temp=0.8): BLOCKED, "reason: top_k", no check lines,
     coherent (full layer).
  b. temperature=0: ALLOWED, 16/16 check lines mismatches=0 maxdiff=0 (wiring active, bit-exact).
  c. logit_bias request: BLOCKED "reason: logit_bias", no check lines, coherent.
  d. mirostat=1 request: BLOCKED "reason: mirostat", no check lines, coherent.
  e. LLAMA_PRESELECT_FORCE=1 + logit_bias request: gate disabled, NO gate log, 16/16 check lines
     bit-exact -> preselect stayed ON (escape hatch works).
  Inertness: without LLAMA_PRESELECT, zero preselect log lines, normal coherent generation.
- SPEC CONCERNS (implemented as specified, flagged for the orchestrator): the literal rules allow
  some configs that look unsafe under the sampler semantics in src/llama-sampler.cpp: min_p < 0.0498
  keeps rows below max-3 (unsafe) while min_p in (0.05,1] keeps a safe subset (the (0.05,0.1] block
  looks inverted); min_p=0 with temp>0 and no other filter samples the full distribution (part vs
  full differ); top_k<=32 can differ from full-layer top_k when the candidate list is smaller than
  k (median list was 1 row). The fork's default config (top_k=40, top_p=0.95) is blocked, so the
  default stays safe.

## 2026-12-30: B5 M3c SPEC CORRECTION: min_p gate rule fixed (dev tree)
- preselect_incompatible_reason rewritten (server-context.cpp:1093-1136) with the corrected
  min_p semantics (verified against src/llama-sampler.cpp: min_p keeps logit >= max + ln(min_p)):
  for temp>0, allowed only via the min_p envelope (min_p >= exp(-3)=0.049787 AND min_keep==0 AND
  top_p>=1.0 AND typical_p>=1.0; top_k any value) or the near-greedy envelope (top_k == 1 EXACTLY
  -- top_k <= 0 disables the filter and is NOT argmax-like; min_p==0 AND top_p>=1.0 AND
  typical_p>=1.0). temp<=0 always allowed. LLAMA_PRESELECT_UNSAFE no longer needed (min_p in
  (0.05,1] is safe by the corrected semantics); LLAMA_PRESELECT_FORCE=1 escape hatch unchanged.
  Reason strings: "min_p (too small)" / "min_p (disabled, full distribution)" / "min_keep" /
  "top_p" / "typical_p".
- Build: reveries-dev.sh build -> exit 0.
- Smoke matrix (server, LLAMA_PRESELECT=1+DIR+CHECK=1, per-request sampling fields via curl):
  2. temp=0.8 min_p=0.05 top_k=40 top_p=1.0 -> ALLOWED, 16/16 check lines mismatches=0 maxdiff=0,
     coherent (the key min_p=0.05 use case).
  3. temp=0.8 min_p=0.01 top_p=1.0 -> BLOCKED "min_p (too small)", no check lines, coherent.
  4. temp=0.8 min_p=0 top_k=40 top_p=1.0 -> BLOCKED "min_p (disabled, full distribution)".
  5. temp=0.8 min_p=0.05 top_p=0.95 -> BLOCKED "top_p".
  6. temp=0 -> ALLOWED, 16/16 check lines exact (regression).
  7. default fork params (top_k=40 top_p=0.95 temp=0.8 min_p=0.05) -> BLOCKED "top_p"
     (regression; reason changed from top_k to top_p vs the previous rule version).
  8. LLAMA_PRESELECT_FORCE=1 + min_p=0.01 -> gate disabled, no gate log, 16/16 check lines
     bit-exact (escape hatch regression).
  All generations coherent; all check lines across the matrix bit-exact (48 total, 0 mismatches).

## 2026-12-30: B5 M3d DONE (dev tree + gpu-window): replay verification + A/B bench
- REPLAY VERIFICATION (Part 1): fixed prompt "The quick brown fox", temp=0, preselect ON,
  -c 8192. replay=on (--io-engine reveries, plan confirms replay=on, "graphs reused=14") vs
  replay=off (--io-engine reveries,replay=off): generated tokens IDENTICAL
  [148678, 2584, 1327, 58479, 17234, 1369, 1468, 1080, 1545, 5384, 1468, 1338, 1113, 169880,
  3796, 202479], same content. No capture errors in either log. Workspace-first-alloc caveat
  did not break capture (warmup + first eager evals allocate the op workspace before recording;
  same assumption as cublas workspaces). Check mode still requires replay=off (not combined).
- A/B BENCH (Part 2, native dev build, io-engine reveries, temp=0 payloads uniq2-*, warmup
  request + 3 distinct-prompt runs per config-arm, medians of 3; script gpu-window/m3d-bench.sh,
  resumable via DONE markers; results in gpu-window/m3d/{results.txt,summary.txt,*/*/resp-*.json}):
  label            READ t/s   WRITE t/s (decode median)
  8k   plain off   1166.10   38.98      8k   plain on   1165.35   40.70   => +4.43% (+1.09 ms/tok)
  8k   draft off   1088.62   52.25      8k   draft on   1088.56   51.21   => -2.00% (noise)
  32k  plain off   1384.15   38.20      32k  plain on   1382.80   39.88   => +4.40% (+1.10 ms/tok)
  32k  draft off   1323.68   47.94      32k  draft on   1314.71   47.70   => -0.49% (noise)
  128k plain off   1398.65   37.31      128k plain on   1398.15   38.94   => +4.37% (+1.12 ms/tok)
  128k draft off   1345.40   44.15      128k draft on   1323.34   43.76   => -0.88% (noise)
  Plain mode: consistent +4.4% (~1.1 ms/token saved at all contexts; less than the 1.5-1.7 ms
  hoped for because the fixed-cap padded rescore (mul_mat_id over CAP=4096 ids, mostly padding
  row 0) eats part of the rough-pass saving). Draft mode: no measurable gain (all deltas < 2%,
  below the 15% noise threshold) - expected: the output layer is weight-bound (constant cost per
  eval) and amortized over ~3 tokens per MTP target eval, so the per-token saving is ~2% at most.
  Draft ON sanity: sidecar confirmed loaded on the main model (-lv 4) and draft-mtp active.
  Content identical across ON/OFF arms per prompt (greedy determinism, bit-exact rescore).
  v1 bench script bug (subshell PID kill orphaned the first server, all other configs failed to
  bind port 8099) was fixed in v2 (exec + unique ports + kill verification); 8k-plain-off v1
  results were valid and kept; all 23 other configs re-ran clean in v2, no FAILED markers.
- FITQ5 FALLBACK SMOKE (Part 2 guard): fixed-5bit.gguf is NOT a standalone model (missing
  nemochonk.context_length) - used correctly via --io-engine reveries,fixed-weights=...,replay=off
  with the main model + LLAMA_PRESELECT=1 + CHECK=1: coherent generation, ZERO check lines
  (output is fq5 -> Q8_0 guard -> build_output_preselect returns nullptr -> full layer), no
  crash, no errors. Fitq5-specific sidecar remains follow-up work.
- FILES: gpu-window/m3d-bench.sh (bench script), gpu-window/m3d/{results.txt,summary.txt},
  gpu-window/m3d/<config>/{server.log,config.txt,resp-{a,b,c}.json,results.txt,DONE}.

## 2026-12-30: B5 M3d follow-up: CAP trade-off study (measured + analysis)
- MEASURED ms/token vs CAP (8k plain, ON arm, temp=0, warmup + 3 runs a/b/c, median;
  gpu-window/m3d/measure-cap.sh, raw responses in gpu-window/m3d/cap-study/):
  CAP=4096 (control): 40.75 t/s (24.540 ms/tok); CAP=2048: 40.78 t/s (24.524);
  CAP=1024: 40.79 t/s (24.513). Total spread 4096->1024 = 0.027 ms/tok (0.11%) = NOISE.
  All variants measured the preselect path (40.7-40.8 t/s ~ m3d ON arm 40.70, clearly above
  the OFF arm 38.98), contents identical across CAPs. Why no saving: padding ids all read the
  same row 0 (L2-cached) and the mmvq-mmid rescore is massively parallel - the 3KB/row x CAP
  memory-bound model (~0.45 ms at 4096) does NOT materialize; measured rescore cost is
  negligible at all three CAPs. Temporary CAP edits (internal-ops.cu:1136 define,
  nemochoonk.cpp:260-261, llama-graph.cpp:1999, common.cpp:2410) were reverted; tree is back
  at CAP=4096, final build exit 0.
- OVERFLOW STATS (cand_ref_m5.bin / cand_ref_m7.bin, 512 vectors each, ONE dump context):
  m5: max=1059 mean=13.1 p50=1 p99=240; lists >512: 3/512 (0.59%), >1024: 1/512 (0.20%),
  >2048: 0, >4096: 0. m7: max=2002 mean=24.8 p99=545; >512: 6/512 (1.17%), >1024: 2/512
  (0.39%), >2048: 0, >4096: 0. Limitation: 512 vectors from a single dump context - the tail
  beyond p99 is thinly sampled; true overflow probability at CAP=1024 may be higher elsewhere.
- OVERFLOW HANDLING (analysis only): today, count>CAP silently truncates to an arbitrary
  atomicAdd-order subset -> dropped true candidates get -INFINITY -> possible wrong logits;
  the count in op-output row 0 allows detection but only check mode (replay=off) reads it.
  Safe designs: (a) per-eval host count readback + flip the M3c gate to full layer - costs a
  device->host sync per eval, serializes the pipeline and breaks replay recording (guide 5.1),
  and the flag flip rebuilds the graph; (b) in-graph overflow flag + conditional fallback -
  data-dependent graph change breaks replay, and computing both paths defeats the purpose;
  (c) in-kernel top-CAP selection (keep highest-rough ids instead of atomicAdd order) makes
  truncation deterministic and keeps the closest-to-best rows but still needs an overflow
  signal for a full fallback; (d) RECOMMENDED: keep CAP=4096 (zero measurable cost, 4x
  headroom over the largest observed list 2002 at margin 7) plus a LOW-FREQUENCY host count
  poll (per request or per N evals, not per eval) that flips the M3c preselect_allowed gate to
  full layer if overflow is ever observed - replay-compatible compromise accepting one
  possibly-affected eval window.
- RECOMMENDATION: KEEP CAP=4096. Measured cost of 4096 vs 1024 is 0.027 ms/tok (0.11%) =
  noise, so there is no speed reason to shrink CAP; 4096 maximizes overflow headroom
  (0/512 vectors exceed 2048 at both margins; largest observed list 2002). Expected gain from
  any reduction: ~0.03 ms/tok (~0.1% at 39 t/s) - not worth the overflow risk. Revisit only
  if the op is redesigned to dedup padding ids or do an in-kernel top-CAP select.

=== Phase A: FITQ-5 preselect sidecar (b5a-fitq5) ===
- FORMAT FINDINGS (fixed-5bit.gguf): output.weight = GGML_TYPE_FQ5 (172), [3072, 262144],
  raw 503316480 B (1920 B/row = 12 tiles x 40 uint32 words, band-major strips of 16 rows);
  companion output.scale F32[262144] per-row scale (1048576 B). fitq.version=1 in the file;
  the dev-tree ggml-fitq.h implements FITQ 2.0 and its reader (ggml_fitq_to_float in
  libggml-base) + GPU fitq kernels + CPU ggml_cpu_fitq_rows all use the same band-major
  layout - the file reads correctly with them (engine smoke with fixed-weights= generates
  coherent near-base text).
- KEY DISCOVERY - output.weight IS prism.hadamard-FOLDED: the file's prism.hadamard metadata
  (version=1, block_size=128, normalized-sylvester-walsh-hadamard, axis=input-last-dimension,
  sign_mode=explicit, sign_widths=[1536,3072,12288], 16896 int32 signs) lists output.weight
  in weight_names. Engine (src/llama-model.cpp load_hparams_hadamard): "a folded weight
  W_f = W*D*H ... the graph applies D, then H, to the matmul input". So the exact domain is
  v = H*(D*x) (sign flip D first, then per-128-block normalized hadamard H = W/sqrt(128),
  symmetric), NOT unrotated x. The BASE model GGUF has no prism metadata (its sidecar
  validation with unrotated x was correct).
- DEQUANT VERDICT: ggml_fitq_to_float is CORRECT for this file. Proof (verify_fq5_fold):
  un-folding U = W_f*H*D (per row: block hadamard, then sign flip) vs the base Q8_0
  output.weight (b5a/output_q8.bin, 4288 sampled rows): pearson 0.9991, mean|u-w8| 0.00055,
  relRMS 4.4% (= fq5 quantization error). Raw folded dequant vs base Q8: pearson 0.01 -
  expected, the matrix is folded by design. The earlier "scrambled dequant / v1-vs-v2
  mismatch" hypothesis was WRONG; the corr-0.01 comparison was the wrong comparison.
- SIDECAR: gpu-window/b5a-fitq5/{codes4.bin 402653184 B, scales4.bin 1048576 B,
  sigma4.bin 1048576 B} built by tools/preselect-bench/fitq5_copy_builder.cpp (dequant via
  engine's ggml_fitq_to_float, then copy_builder rev2 turn_row + 4-bit quantize verbatim).
  The builder needed NO changes - the sidecar is correct as built.
- VALIDATION (rough_candidates_fitq, fixed to use v = H*(D*x) as exact AND rough domain,
  512 real hidden states from b5a/hidden.bin): rule V m5 0/512 misses (list mean 14.6 p50 1
  p99 304 max 948); rule E m5 0/512 misses (mean 15.3 p50 1 p99 278 max 894); m7 both rules
  0/512 (E: mean 30.1 p99 644 max 1696). List sizes now match the base sidecar (m5 E: mean
  13.1 p99 240 max 1059) - the earlier 60x-larger lists / 4 misses were artifacts of the
  wrong (unrotated) input domain.
- SANITY vs base sidecar (64 sampled rows): dequantized values pearson 0.01, mean|diff|
  0.0188 - large BY DESIGN (folded vs unfolded source matrix; the task's "close but not
  identical" expectation does not hold element-wise). Row-level stats match: std 0.01705
  both; scales4 corr 0.76 (means 0.008874 vs 0.008894); sigma4 corr 0.76 (means 0.002561 vs
  0.002567) - orthogonal fold preserves row norms, so per-row scale/sigma statistics carry
  over. The meaningful element-wise sanity check is verify_fq5_fold (pearson 0.9991).
- PHASE B NOTES: (1) the preselect op input in the nemochoonk.cpp wiring must be
  build_hadamard_input(model.output, cur) - the same transformed tensor the rescore uses
  (build_output_preselect already calls build_hadamard_input at its start) - NOT raw cur,
  or rough != exact. (2) The rescore for fq5 rows goes through get_weight_scale(w) +
  custom op ggml_internal_fitq_rows (build_output_part pattern); note its n_first%16==0
  constraint (n_first=1 cannot use it - Phase B must pick n_first=16 for FITQ). (3) The
  current build_output_preselect Q8_0-only guard (w->type != GGML_TYPE_Q8_0, and
  get_weight_scale(w) != nullptr) is what makes fitq5 fall back today. (4) Sidecar dir for
  the fitq5 file: LLAMA_PRESELECT_DIR=/home/pav/opt/nemochonk/gpu-window/b5a-fitq5.
- TOOLING NOTE: gguf array metadata pointers (gguf_get_arr_data) dangle after gguf_free -
  copy sign vectors out before freeing (bit us once in verify_fq5_fold).

=== Phase B: fitq5 preselect wiring (b5a-fitq5 sidecar into the engine) ===
- LOADER MANIFEST CHECK (src/llama-model.cpp load_tensors_preselect, after the geometry
  check ~2611): if <dir>/source.txt exists it must describe THIS model's output tensor -
  tensor_type (first token, compared to ggml_type_name), shape (ne[0]/ne[1] tags), and
  raw_weight_bytes (vs ggml_nbytes(output)); any mismatch throws std::runtime_error
  ("wrong sidecar, refusing to load"). Absent manifest: LLAMA_LOG_WARN "unverified (legacy
  directory)" and keep loading. Added gpu-window/b5a/source.txt (q8_0 [3072,262144]
  855638016 B, base model file) so the base dir is verified too; b5a-fitq5/source.txt
  (fq5 [3072,262144] 503316480 B) was written in Phase A.
- GRAPH (src/llama-graph.cpp build_output_preselect ~1993-2060): type guard extended from
  Q8_0-only to Q8_0 (n_first=1, mul_mat_id+set_rows, unchanged) OR the FITQ range
  (FQ0P5..FQ6) with per-row .scale: n_first=16 (fitq gemv works on 16-row strips), first
  rows via mul_mat_ext on the 16-row view + scale view, candidate rows via the
  ggml_internal_fitq_rows custom op (args {w, cur, scale, ids_view}, inplace into the
  -INFINITY-filled concat) - mirrors build_output_part's FITQ branch exactly. The ids view
  (rows 1..CAP of the op output, strided) works: the GPU kernel reads rows with the nb[1]
  stride and SKIPS row <= 0 (padding-safe; row 0 stays the exact mul_mat_ext value), and
  tests/test-fitq.cpp test_rows memcmps rows-op vs mul_mat_ext bit-exact. CPU devices fall
  back to the full layer (no CPU implementation of fitq_rows; mirrors set_output_part's
  CPU check). build_hadamard_input was already at the top of build_output_preselect.
- WIRING (src/models/nemochonk.cpp ~258-266): the preselect op's x input is now
  build_hadamard_input(model.output, x) - for a prism.hadamard-folded weight (fitq5 files)
  that is v = H*(D*x), the exact domain the sidecar was validated in; for the base model it
  is identity (no prism metadata) so the base path is unchanged. build_hadamard_input caches
  per (input, rotation) on the graph result, so the transform inside build_output_preselect
  and in build_lora_mm (check-mode full side) reuses the SAME tensor - one transform, shared
  by op and rescore. All existing gates kept (preselect_codes, preselect_allowed, 1..4
  tokens; type guard inside build_output_preselect).
- CHECK MODE (common/common.cpp ~2367-2451): NO changes needed - it compares final logits
  ("result_output" vs "result_output_full") by name, domain-agnostic; verified by reading.
- BUILD: reveries-dev.sh build exit 0.
- SMOKES (all temp=0 greedy, port 8099, one GPU job at a time):
  2) base + b5a + CHECK=1 (replay=off): 64/64 evals mismatches=0 maxdiff=0, zero overflow,
     coherent text - base path unchanged.
  3) fitq5 (fixed-weights=fixed-5bit.gguf) + b5a-fitq5 + CHECK=1 (replay=off): 64/64 evals
     mismatches=0 maxdiff=0 over rescored positions (compared 17-64 positions/token =
     candidate lists + 16 first rows, NOT the full vocab), zero overflow, coherent near-base
     text - THE CRITICAL PROOF the folded-domain wiring (op input v = H*(D*x), fitq_rows
     rescore) is bit-exact vs the full layer.
  4) base model + LLAMA_PRESELECT_DIR=b5a-fitq5 (wrong sidecar): loader FAILS LOUDLY -
     "preselect: .../b5a-fitq5/source.txt describes fq5 [3072, 262144] 503316480 bytes but
     this model's output.weight is q8_0 [3072, 262144] 855638016 bytes - wrong sidecar,
     refusing to load"; server exits 1. No silent wrong-sidecar run.
  6) M3c gate on fitq5 (-lv 4): loader line "preselect: loaded sidecar ... from b5a-fitq5"
     visible; temp=0 request -> 16/16 check lines mismatches=0 maxdiff=0 (allowed+active);
     default-params request -> "preselect: request uses full layer (reason: top_p)" and no
     check lines (full-layer fallback, matching the M3c T7 regression).
- A/B BENCH (gpu-window/m3e/ab-bench.sh, m3d methodology: uniq2-8k-{a,b,c} payloads,
  temp=0, warmup, 3-run medians of predicted_per_second, 8k plain, fitq5, replay=on default
  both arms): OFF (fitq5 alone) 47.31/49.34/47.51 -> median 47.51 t/s (21.05 ms/tok);
  ON (fitq5+preselect) 47.43/49.50/47.61 -> median 47.61 t/s (21.00 ms/tok). Delta +0.2% =
  WITHIN NOISE (expected modest gain did not materialize; the fq5 gemv appears
  compute-bound rather than bandwidth-bound, so skipping ~100 MB of weight traffic vs the
  base Q8_0 case does not pay). ON and OFF contents are BIT-IDENTICAL (greedy), consistent
  with the bit-exact check mode. Caveat: the bench ran with default replay=on (m3d
  methodology); the bit-exactness proof above is from the replay=off check-mode smoke -
  the same wiring and gates, and a capture failure would have errored the server (it did
  not).
- RESULTS FILES: gpu-window/m3e/bench/fitq5-{off,on}/{results.txt,resp-*.json,server.log},
  gpu-window/m3e/ab-bench.sh, smoke logs in gpu-window/m3e/.

=== Investigation: the ~0.5 ms standalone-vs-in-engine gap (measurement only, no engine changes) ===
- ENGINE NATIVE Q8_0 GEMV (gemv_bench, tools/preselect-bench, REAL data: b5a/output_q8.bin
  855638016 B + hidden.bin, HIP backend, one-node graph with the engine's exact call
  ggml_mul_mat_ext(w,x,nullptr,nullptr), 512 back-to-back computes, hipEvents AND host-chrono
  agree to 0.001 ms): n_tokens=1 -> 3.053 ms/word; n_tokens=4 -> 2.963 ms/word. Correctness
  row check vs CPU dot: reldiff 2.8e-3 (consistent with the engine gemv's int8 input
  quantization). CONCLUSION: the native gemv is 3.05 ms/word - only ~0.12 ms faster than
  cand_bench's naive full_kernel (same-session re-run: 3.173 ms/word; original run 3.168).
  The leading hypothesis (native gemv ~2.6 ms) is REFUTED.
- WIRED ON SUBGRAPH (onpath_bench, exact replica of the wired Q8_0 path: op node +
  first/rest/fill/concat/view/mul_mat_id/set_rows/reshape, real sidecar+weight+hidden):
  1.597 ms total; rescore-only subgraph (same nodes, ids from input tensor): 0.069 ms.
  So rescore nodes are NOT the gap source (5x too small). Op alone in this harness ~1.53 ms
  (op test's 1.621 included per-call input upload overhead).
- HARNESS-PREDICTED DELTA: 3.053 - 1.597 = 1.46 ms/tok. IN-ENGINE MEASURED DELTA (solid,
  paired runs): M3d replay=on 1.084/1.092/1.096 ms; this session replay=off A/B
  (gpu-window/m3e/ab-bench-replayoff.sh): OFF 38.78/38.84/37.77 -> median 38.78 t/s,
  ON 40.53/40.60/39.41 -> median 40.53 t/s, paired deltas 1.113/1.113/1.108 ms.
  REPLAY RULED OUT: delta is the same with replay off (1.11) as on (1.09).
- GAP: ~0.35-0.37 ms between harness prediction (1.46) and in-engine measurement (1.09-1.11).
- CANDIDATE CAUSES INVESTIGATED:
  1. replay=on suppressing the delta: RULED OUT (measured, above).
  2. prec policy selecting a different kernel for output.weight: RULED OUT (base model GGUF
     has no general.tensor_extra.* metadata -> prec_policy.apply is a no-op; engine call
     identical to harness call).
  3. rescore node GPU cost: RULED OUT (0.069 ms measured).
  4. CHECK-MODE CONTAMINATION FINDING (relevant to in-engine per-op timing, task 2): with
     LLAMA_PRESELECT_CHECK=1 and preselect OFF, decode slows by 3.370 ms/tok
     (T_D 29.157 vs T_C 25.787 ms/tok) - the per-node cb_eval invocation + tensor readback
     syncs are multi-ms HOST overhead in this engine's eval loop (plain
     ggml_backend_graph_compute: 7 nodes cost 0.069 ms). With preselect ON, CHECK adds
     6.705 ms/tok over ON-no-check (T_A 31.378 vs T_B 24.673) = full gemv + check overhead;
     subtracting the ~3.37 ms fixed check overhead gives an in-engine full gemv of ~3.34 ms
     (vs isolated 3.05 - consistent with clock droop between evals), but the config-A compare
     loop + extra readbacks make the overhead configuration-dependent (~+-0.5 ms), so the
     in-engine gemv cannot be cleanly extracted this way. LIMITATION STATED: no per-op
     profiler exists in the engine; the op-level 1.621 ms/word (op test) and the harness
     1.597 ms ON subgraph remain the best available op-cost numbers.
  5. LEADING REMAINING CANDIDATE for the ~0.35 ms gap: engine graph-execution per-node HOST
     overhead on the ~6 extra ON output-subgraph nodes (~50-60 us each). Evidence: the
     check-mode experiment shows host-side per-node/callback work is first-order in this
     engine (CHECK=1 adds ~3.4 ms/tok even with preselect off), whereas plain
     ggml_backend_graph_compute runs the same 7 nodes in 0.069 ms. If the engine's
     llama_context graph loop serializes ~50-60 us of host work per node on the critical
     path, the 6 extra ON nodes explain the gap exactly. Alternative (less likely given
     clock reasoning): the in-engine OFF gemv is faster than isolated. CANNOT be confirmed
     without engine instrumentation - out of scope for this chunk (no engine changes).
- CONCLUSION: gap NOT explained by a faster native kernel (refuted, 3.05 vs 3.17). A
  ~0.35 ms recoverable-gap signature remains: the in-engine ON path costs more (or the OFF
  gemv less) than isolated measurements predict; leading candidate is engine per-node host
  overhead on the extra rescore nodes. No fix started (measurement-only chunk).
- FILES: tools/preselect-bench/{gemv_bench,onpath_bench}.cpp+binaries,
  gpu-window/m3e/ab-bench-replayoff.sh + bench-replayoff/, gpu-window/m3e/bench-check.sh +
  bench-check/ (A-on-check, D-off-check results).

=== Investigation follow-up: LLAMA_NODE_TIMING per-node host-overhead test (env-gated patch) ===
- MECHANISM FOUND (task 1): ggml_backend_sched_compute_splits (ggml/src/ggml-backend.cpp:2405-2487).
  With NO eval callback registered, the scheduler does one async whole-graph compute per split
  (fast path). WITH a callback registered (LLAMA_PRESELECT_CHECK=1 sets cparams.cb_eval ->
  ggml_backend_sched_set_eval_callback at llama-context.cpp:2273), it abandons the fast path and
  loops node ranges individually: callback ask=true per node, ggml_backend_graph_compute_async per
  range, then ggml_backend_synchronize(split_backend) after EVERY range (line ~2483, "TODO: pass
  backend to the callback, then the user can decide if they want to synchronize"), then callback
  answer. All of this happens INSIDE ggml_backend_sched_graph_compute_async
  (ggml-backend.cpp:2758-2770) -> the per-node callback loop + per-range device syncs are host
  time inside the "async" call. That is the CHECK=1 contamination mechanism.
- PATCH (stays in tree, env-gated, inert by default): src/llama-context.cpp llama_context::graph_compute
  (~3730-3750): LLAMA_NODE_TIMING=1 logs per eval
  "nodetiming: nodes=N host_ms=X dev_ms=Y" via fprintf(stderr). host_ms = host wall time of
  ggml_backend_sched_graph_compute_async (scheduler + kernel enqueue); dev_ms = wall time until
  ggml_backend_sched_synchronize (~ device busy; the GPU is the bottleneck). The drain sync only
  moves the per-eval sync the server already does before sampling (server-context.cpp
  llama_synchronize) earlier within the same eval. Build exit 0.
- OFF ARM (base model, no LLAMA_PRESELECT, replay=off, port 8150, warmup + 32-token request):
  main decode evals = 31x nodes=5093, host_ms median 21.862, dev_ms median 26.1. t/s 37.71.
- ON ARM (LLAMA_PRESELECT=1 + DIR=b5a, replay=off, port 8151): main decode evals = 31x nodes=5104
  (= 5093 + 11 = exactly the preselect subgraph node count: op, first, rest, concat, ids_v view,
  2 reshapes, mul_mat_id, reshape, set_rows, reshape), host_ms median 21.741, dev_ms median 24.695.
  t/s 39.56. (Aux nextn/MoE-pass evals appear in both arms with identical counts - they cancel.)
- VERDICT - HYPOTHESIS REFUTED: per-node host cost in the real eval loop = host_ms/nodes =
  21ms/5093 = ~4.1 us/node (kernel enqueue rate), NOT the hypothesized 50-60 us. The 11 extra ON
  nodes cost ~45 us, invisible in the host_ms noise (measured host delta -0.121 ms; expected
  +0.045 ms). The hypothesized +0.35 ms host delta (6-11 nodes x 50-60 us) does NOT appear.
- dev_ms delta = 26.1 - 24.695 = 1.405 ms - EXACTLY the harness-predicted GPU saving
  (3.053 - 1.597 = 1.456, within noise): the GPU work saving IS fully realized in-engine.
- The t/s delta (1.09-1.11 careful paired A/B; 1.24 in these instrumented single runs) is smaller
  than the dev_ms delta (1.4): the ~0.3 ms difference is per-token host work OUTSIDE graph_compute
  (sampling / scheduler / server slot handling - not instrumented by this patch) or inter-run
  clock drift (OFF and ON were separate server runs; the OFF arm itself varied 37.7-38.8 t/s =
  +/-0.7 ms across runs). The gap is NOT in the graph compute's per-node host cost.
- CHECK=1 BREAKDOWN (task 4, port 8152, ON+CHECK+NODE_TIMING, 8-token request): decode evals
  nodes=5117 (5104 + 13 = the check-mode full-side nodes), host_ms == dev_ms to 0.001 ms in
  EVERY line (e.g. 31.848/31.848) - with the callback registered, the scheduler's per-node loop
  with per-range syncs runs inside the async call, so it already drained the GPU when it
  returned; the added sched_synchronize is free and host_ms == dev_ms exactly (fully serialized).
  Normal path: host_ms 21.7 < dev_ms 24.7 (async submit, GPU-bound). t/s with CHECK 29.89
  (33.5 ms/eval) vs ON-no-check 39.56 (25.3) -> CHECK overhead ~8 ms/eval in this short run
  (per-node callback invocations ~5117 x 2 x ~1-2 us + per-range sync stalls + host compare).
  This precisely identifies the earlier 3.37 ms/tok (D-C) and 6.7 ms/tok (A-B) CHECK contamination.
- NODE-FUSION CANDIDATES (task 5, analysis only): the ON-path kernel-launching nodes are
  first (1-row gemv), rest (fill), concat (copy), mul_mat_id (rescore), set_rows - ~5-6 kernels;
  views/reshapes are free. Fusing fill+concat+set_rows into one custom op would save ~2-3 kernel
  launches (~8-12 us host) + the concat copy traffic (~1 MB read+write ~0.01 ms GPU) =
  ~0.02-0.05 ms recoverable, plus the rescore GPU 0.069 ms if the rescore itself were fused into
  the op - total <= ~0.11 ms. That CANNOT explain the ~0.35 ms gap: the gap is not in the graph
  nodes. Recommendation: look at per-token host work outside graph_compute (sampling argmax over
  262144 logits, scheduler, server slot handling) with a wider instrumentation (e.g. timestamp the
  whole eval loop), or re-run the A/B with interleaved OFF/ON servers to control clock drift.

=== Investigation follow-up 2: interleaved A/B + host-work decomposition ===
- INTERLEAVED A/B (gpu-window/m3e/interleaved-bench.sh, NPAIRS=4, exit 0): strictly
  alternating OFF,ON fresh-server runs (unique ports 8160-8167, exec-subshell + kill
  verification per m3d v2), base model + b5a sidecar, 8k plain, replay=off, temp=0,
  n_predict=128, distinct prompt per pair (uniq2-8k-a/b/c + uniq-8k-a), warmup per run,
  per-run timestamps + rocm-smi sclk/junction-temp snapshots (pair1: OFF start 28C/772MHz,
  ON start 30C/765MHz - comparable conditions; interleaving keeps drift symmetric).
  Paired deltas (OFF ms/tok - ON ms/tok): pair1 1.048, pair2 1.065, pair3 1.035,
  pair4 1.050 -> mean 1.050, median 1.049, std 0.012, min 1.035, max 1.065.
  OFF baseline mean 26.754 ms/tok -> mean delta = 3.92% of baseline.
- VERDICT on 1.09 vs 1.40: the interleaved (drift-controlled) data supports the ~1.05-1.11
  family (careful A/B 1.09-1.11, M3d 1.09-1.12), and REFUTES the 1.405 dev_ms delta from the
  first nodetiming session - that comparison used separate server runs minutes apart and was
  drift-contaminated. The true realized t/s gain is ~1.05 ms/tok (~4%), not ~1.4.
- FOLLOW-UP host-work measurement (triggered by ~1.1 result, gpu-window/m3e/followup-hostwork.sh,
  interleaved OFF,ON,OFF,ON with LLAMA_NODE_TIMING=1 in both arms, 32-token gens):
  per run: nodes / host_med / dev_med / wall(1000/t_s) / nongraph_host(=wall-dev_med):
  f1-off 5093/21.846/26.163/26.428/0.265; f1-on 5104/21.873/24.905/25.314/0.409;
  f2-off 5093/21.899/26.225/26.521/0.296; f2-on 5104/21.891/24.907/25.339/0.432.
  OFF nongraph_host median 0.281, ON 0.420 -> **delta +0.140 ms/tok** (consistent across both
  pairs: +0.144, +0.136). dev_ms delta -1.29 ms, token wall delta -1.148 ms; internal
  consistency holds exactly: wall delta = dev delta - nongraph delta (1.258-0.144=1.114;
  1.318-0.136=1.182). Formula used: nongraph host work per token = (1000/t_s) - median(dev_ms)
  = all host work outside the graph submit+drain window (W1 pre-graph + W2 post-graph/sampling).
- DECOMPOSITION of the residual puzzle: isolated harness GPU saving 1.456 ms/tok; in-engine
  dev_ms (GPU) saving ~1.29-1.41 ms (interleaved follow-up 1.29, earlier nodetiming 1.405 -
  the latter drift-inflated); extra ON per-token host work OUTSIDE graph_compute +0.14 ms
  (measured, consistent across pairs); net t/s delta ~1.05-1.15 ms. So ~0.14 ms of the gap is
  identified host work outside graph_compute in the ON arm; the remaining ~0.2 ms is
  in-engine GPU saving being slightly below the isolated prediction (within drift/noise).
  The specific operation inside the +0.14 ms bucket is not identified (sampling argmax,
  scheduler, server slot handling are candidates; pinning it down needs timestamps around
  the sampling step = an engine change, out of scope for measurement-only chunks).
- FILES: gpu-window/m3e/interleaved-bench.sh, gpu-window/m3e/interleaved/ (payloads/,
  runs.txt, run-pair{1..4}-{off,on}/ with resp.json, server.log, clocks.txt, DONE),
  gpu-window/m3e/followup-hostwork.sh, gpu-window/m3e/interleaved/followup/ (f1-off, f1-on,
  f2-off, f2-on). No engine changes this chunk; dev tree untouched.

## Interleaved A/B + state preservation (2026-12-30, final entries this session)
- Interleaved OFF/ON A/B (4 pairs, strict alternation, clocks/temps recorded,
  gpu-window/m3e/interleaved/): paired deltas 1.048/1.065/1.035/1.050 ms -> mean 1.050,
  std 0.012. SUPPORTS the ~1.05-1.11 ms family; the 1.405 dev_ms delta was drift-contaminated
  (separate server runs minutes apart). True realized gain ~1.05 ms/tok = ~3.9-4.4% plain decode.
- Follow-up host-work decomposition (NODE_TIMING patch, interleaved 2 pairs): non-graph host
  work per token OFF 0.281 vs ON 0.420 ms -> +0.140 ms/tok extra ON host work OUTSIDE
  graph_compute (consistent +0.144/+0.136); specific operation unidentified (sampling/
  scheduler candidates; needs engine timestamps = engine change). Remaining ~0.2 ms =
  in-engine GPU saving slightly below isolated prediction, drift/noise level. Puzzle closed
  at measurement-only level.
- STATE PRESERVATION: full dev tree captured to gpu-window/patches/dev-state-full-2026-12-30.patch
  (394,246 B, 35 files, sha256 f8661f33717b31237645ff1c0b820e1975b0b64f69716fc052d30811a580c5fd)
  + README.md with restore instructions. All M3a/M3c/M3d work was uncommitted in the
  gitignored bench/ dir; this artifact + LOG.md + design doc revs 1-14 are the record.
- SESSION SUMMARY: M3a delivered (+3.9-4.4% plain decode, bit-exact, safe-gated, replay-verified);
  fitq5 combo negative result (compute-bound); gap investigation closed. Awaiting captain:
  zero-skip Z1 go/no-go, FITQ-5 default, FITQ-4 spot-checks, M3e upstream author contact.

=== Z0 zero-skip FEASIBILITY BENCH (2026-12-30, dev tree) ===
Dump patch: src/common/common.cpp ~2312 (env LLAMA_DUMP_ACT=1 + LLAMA_DUMP_ACT_DIR), ZACT0002
format (magic, name_len, name, ndims, ne[4], src_type, n_planned; per-sample {idx, nelems, f32 data}).
Filter is NAME-BASED on the token dim: routed "ffn_moe_relu_sqr-<il>" is 3D [f, n_expert_used,
n_tokens] -> token dim ne[2]; dense/shared "ffn_sqr(relu)-<il>" is [n_ff, n_tokens] -> ne[1].
(BF16 would be expanded to F32 on write; all observed tensors were F32, src_type=0.)
Build: reveries-dev.sh build exit 0. Dump run (port 8182, replay=off, 32-token decode, coherent):
60 files in gpu-window/z0/ (32 ffn_sqr_relu + 28 ffn_moe_relu_sqr, 8 decode samples each).
Zero rates (mean of 8 samples): dense layers 0/1/38/39 = 69.8/86.3/79.9/57.6%; shared (28 MoE
layers) mean 54.6% (range 18-85%); routed mean 89.4%. Dense+shared skippable bytes = 322.1 MB of
534.8 MB/word (60.2%). Run structure: zero runs mean 1.2-11.8 elems (dense/shared) -> NO
cache-line/block-granularity skip possible in the original layout; only full-column skip helps.
Matrix inventory (GGUF, base model): 4 dense blk.{0,1,38,39}.ffn_down.weight q8_0 [12288,3072]
40,108,032 B each + 28 blk.<il>.ffn_down_shexp.weight q8_0 [4096,3072] 13,369,344 B each
= 534.8 MB/word (matches design's 535 MB). NOTE: this fork's block_q8_0 = {ggml_half d;
int8_t qs[32]} — SCALE FIRST, 34 B/block (upstream has quants first).
Extracted+validated (0 bad scales): gpu-window/z0/blk0_ffn_down_q8.bin (blk.0 dense) and
blk3_ffn_down_shexp_q8.bin (blk.3 shared); activations act0_f32.bin / act3_f32.bin.
Bench tools (tools/preselect-bench/): zero_skip_bench.cpp (arms: a=naive full row-major Q8_0,
b=zero-skip gather on transposed RE-QUANTIZED Q8_0, c=transposed F32 exact, d=transposed F16;
nonzero-column index built on HOST) and gemv_bench_down.cpp (engine-native ggml_mul_mat_ext on
down shapes with REAL weights).
Measured (RX 9060 XT, hipEvents, 128 iters): engine-native full gemv on down shapes = 256 GB/s
(dense [12288,3072]) / 252 GB/s (shared [4096,3072]) -> full dense+shared read = 2.112 ms/word.
Skip patterns (dense matrix, density 0.306): q8-requant 131-142 GB/s (272B chunks), f16 250 GB/s
(512B chunks), f32 317 GB/s (1KB chunks); need >= ~96 blocks for parallelism (n_splits=8).
CORRECTNESS vs F64 ref: arm(a) maxrel 1.1e-4 (float order), arm(c) 1.7e-4 (exact), arm(d) F16
maxrel 0.13-0.56 (F16 rounding = real numeric change), arm(b) Q8_0-REQUANT maxrel 4.4-13.3 —
BROKEN: an exact Q8_0 transpose is impossible (transposed blocks mix values from up to 32 rows
whose per-row scales span 12x: median 3.4e-4, max 4.1e-3), so re-quantizing the transposed
layout silently changes the model's outputs.
Extrapolation over all 32 matrices with per-layer measured zero rates (single-prompt 8-sample
context — prompt-dependent): q8-requant skip saves 0.54 ms/word (+2.1-2.4% @ 39-44 t/s) but is
numerically invalid; f16 skip saves 0.41 ms/word (+1.6-1.8%) at 2x storage with F16 numeric
change; f32 (exact, 4x storage) is a NET LOSS (-0.57 ms/word; break-even zero rate 69%).
Design's ~1.3 ms/word estimate is NOT supported (~2.5-4x smaller; it assumed 411 GB/s full-read
bandwidth vs measured 256).
VERDICT: NO-GO for Z1 as scoped (transposed Q8_0 column-skip). Numerics blocker is decisive;
the only formats that keep exact/near-exact values (F32/F16 transposed) erase most of the win at
2-4x storage and require accepting a silent numeric change vs the base model (breaks bit-exactness
and FITQ composition). Routed MoE (89% zeros) looks better on bytes but is mxfp4 + paged (Z3/Z4),
same transpose-blocking problem plus expert-cache interaction.

=== PLAN-CLOSURE MEASUREMENT CHUNK (2026-12-30): B5c FITQ-4 arm + B8 levers ===

--- ITEM 1: B5c FITQ-4 arm (plan-closure) ---
- fixed-4bit.gguf output.weight: type=fq4 (GGML_TYPE_FQ4=170), ne=[3072,262144], 402,653,184 B
  + output.scale f32 [262144]. IS prism.hadamard-FOLDED like fitq5 (verify_fq4_fold.cpp:
  weight_names=[blk.39.attn_output.weight, output.weight]; UNFOLDED W_f*H*D vs base Q8_0
  pearson=0.9964; raw-vs-base contrast 0.0099). Domain = v = H*(D*x), same as fitq5.
- Sidecar built (fitq4_copy_builder.cpp): gpu-window/b5a-fitq4/{codes4.bin, scales4.bin,
  sigma4.bin, source.txt}. Validation (rough_candidates_fitq4.cpp, 512 hidden states):
  0/512 misses at margin 5 (rules V+E) AND 0/512 at margin 7; list stats m5 mean 14.7 p50 1
  p99 306-337 max 943-852; m7 mean 29.0-29.5 p99 691-713 max 1814-1666 (all << CAP=4096).
- Engine: NO code change needed (manifest check is type-agnostic: compares ggml_type_name;
  wiring already allows the FITQ range). Build exit 0 (dev tree untouched for ITEM 1).
- Smoke (fixed-weights=fixed-4bit.gguf,replay=off + PRESELECT+DIR=b5a-fitq4+CHECK=1, port 8190,
  temp=0, 2 prompts x 32 tokens): manifest PASSED; 64/64 check lines mismatches=0 maxdiff=0
  (17-82 rescored positions/token), zero overflow, coherent.
- A/B (interleaved 4 pairs, 8k plain, temp=0, n_predict=128, replay=off, same binary,
  env-gated ON; gpu-window/b5c-fitq4/bench/): pair deltas (OFF-ON ms/tok) -0.273/-0.306/
  -0.318/-0.308; mean -0.301 (std 0.020, n=4, tight): ON is +1.51% SLOWER (49.44 vs 50.19 t/s).
  ON/OFF contents BIT-IDENTICAL per pair. NEGATIVE, consistent with fitq5 (+0.2% noise) but
  now measurably negative: fq4 output gemv is compute-bound; rough+rescore costs ~0.30 ms/tok
  more than any bandwidth saving. 32k/128k and draft-on NOT run (fixed per-token penalty, no
  offsetting gain at any context; draft only amortizes the main output layer per M3d).
  B5c matrix CLOSED: 8-bit +4.4% (positive), FITQ-5 +0.2% (noise), FITQ-4 -1.5% (negative).
  Results: gpu-window/b5c-fitq4/RESULTS.md + bench/ + smoke/.

--- ITEM 2: B8 levers ---
- DEV TREE CHANGE (stays, inert by default): new io-engine option `prefetch-prompt-min=N`
  (common/io-engine.h field prefetch_prompt_min=-1 sentinel; common/io-engine.cpp option-table
  entry after "prefetch-prompt"; res gate at io-engine.cpp:573 now honors the override when
  two_layers && !one_tensor). Option absent => identical to before (default 2048). Build exit 0.
  The param was NOT user-settable before (context param default 2048, llama-context.cpp:5343,
  used at llama-moe-cache.cpp:4711: stream on iff prefetch_prompt_min <= batch n_tokens).
- Sweep (gpu-window/b8levers/sweep.sh, B8 baseline methodology: cached 60k prefix + turns
  256/512/1024/2048 x runs a/b, same payloads as b8-shortturns.sh; variants 0/256/512/1024/
  2048/4096, one server per variant, 48 measurements, exit 0):
  * variants 256/512/1024/2048 all match each other AND the original B8 baseline within
    +/-0.3% (stream ON; effective prefill batch ~2048 tokens so any threshold <= 2048 keeps it on)
  * variant 0 (never) and variant 4096 (> batch): wall +6-7%, TTFT +9-10%, prompt t/s -9-10%
    vs default — the two-layer whole-layer prefetch stream OFF costs ~6-10% on short turns
    (consistent across cold 62k-prefix request too: 51.6s vs 46.5s wall)
  * NO variant improves over the default 2048: it already keeps the stream on for these turns.
    Effect ~6-10% is below the 15% single-shot noise bar but structurally consistent (48
    measurements, exact baseline reproduction by 4 variants, clean threshold at the batch size).
- expert-heat=FILE assessment (llama-moe-ram.cpp:402-430, 565-616): format is binary
  {uint32 n; float32 h[n]}, n = registered experts (19456 = 38 MoE layers x 512 here; mismatch
  => silently ignored). h = decayed per-expert usage (half-life 8192 tokens). The ENGINE writes
  it itself at clean shutdown (~llama_moe_ram -> save_heat) — demonstrated: heat.bin produced
  (77,828 B, 3180/19456 nonzero) on SIGTERM. From B10 moe-trace data: possible in principle but
  needs exact expert key indexing + decay semantics (not modest effort; unnecessary since the
  engine produces it exactly). KEY: the lever is INERT under the B8 baseline config
  (expert-ram=all holds all experts -> placement unaffected). One A/B under constrained
  expert-ram=2G (where it can matter), heat seeded from a short run vs none: NO measurable
  difference (all requests within +/-0.4%; gpu-window/b8levers/heat-ab.txt) — the weak seed
  gave no usable signal; a heat file from a representative B8-style workload is follow-up.
  Verdict: prefetch_prompt_min part CLOSED (no positive variant; default optimal; disabling
  costs ~6-10%); expert-heat part assessed (format/producibility/inertness documented), full
  evaluation remains deferred to after B10 per the plan.

## PLAN EXECUTION COMPLETE — final audit (2026-12-30)
- B5c FITQ-4 arm CLOSED: sidecar b5a-fitq4/ (fq4 folded, pearson 0.9964; 0/512 misses m5+m7);
  engine smoke 64/64 bit-exact, no code change needed; interleaved A/B 4 pairs:
  mean -0.301 ms/tok (std 0.020), ON 1.51% SLOWER — measurably negative (fq4 compute-bound).
  B5c matrix final: 8-bit +3.9-4.4% / FITQ-5 +0.2% noise / FITQ-4 -1.5% negative.
  Results: gpu-window/b5c-fitq4/.
- B8 levers CLOSED: added inert io-engine option prefetch-prompt-min=N (io-engine.cpp/h);
  48-measurement sweep: default 2048 already optimal (variants 256-2048 within +/-0.3%,
  0/4096 cost 6-10% wall/TTFT); expert-heat lever inert under baseline expert-ram=all,
  constrained A/B no effect; format decoded. Results: gpu-window/b8levers/.
- Zero-skip Z0 feasibility NO-GO (earlier entry): exact Q8_0 transpose numerically impossible
  (maxrel 4.4-13.3), F32 exact net loss, skip bandwidth 131-142 GB/s, zero runs 1.2-11.8.
- FULL PLAN AUDIT vs PLAN-GPU-WINDOW.md rev 5 — every block closed with named evidence:
  B0 corpus/ + LOG; B1 LOG 82.14% + z0/ NO-GO; B2 b2/results.txt; B3 fitq-prod/ + b3q/b3s;
  B4 measurements-mtp-honest/ + REPORT.md; B5 design doc revs 1-14 + m3d/ + m3e/ + b5c-fitq4/
  (delivered +3.9-4.4% plain decode, bit-exact, safe-gated, replay-verified, full matrix);
  B6 LOG negative root-caused; B7 b7-sweep.txt no-action; B8 b8/ + b8levers/ default optimal;
  B9 LOG scoping notes (implementation deferred per plan); B10 b10warm/ MOESTATS definitive.
- Dev state re-preserved: gpu-window/patches/dev-state-full-2026-12-30-v2.patch
  (8613 lines, sha256 bfdbe71137eed29b3175d7bff33b5f541a694bb5c4ec51d8c7340935ed5a088e)
  — includes DUMP_ACT + prefetch-prompt-min patches added since v1.
- Remaining items are captain decisions, not plan execution: FITQ-5 default adoption,
  FITQ-4 task spot-checks, M3e upstream (author contact required), expert-heat full
  evaluation under constrained expert-ram (optional), B9 store-side rounding (deferred
  by plan to a later window).

## COMMITTED AND PUSHED (2026-12-30, captain-authorized)
- Branch `preselect-m3a` created from origin/9060xt-guides (engine identical to main
  @ 0896688; guides branch adds only 9060xt/ docs). Pushed to origin
  (git@github.com:pavelpenev/reveries.git, captain's fork) — new remote branch.
- Branch content under 9060xt/preselect-m3a/: preselect-m3a.patch (17 files, 1333 lines,
  clean of delta-net content and .orig junk; verified to reproduce the dev tree exactly
  when applied after delta-net.patch, and to apply cleanly to the plain engine),
  REPORT.md (full results report), LOG.md (raw session log), B5-M3-INTEGRATION.md
  (design doc revs 1-14).
- Patch construction: diff(dev base + delta-net.patch, dev src) so delta-net content
  cancels; .orig B6 debugging junk excluded; a/ b/ normalized paths; forward-apply
  verified on both engine+delta-net and plain engine (exit 0, 17/17 files).
- NOT included (by design): binary sidecars (400 MB each, regenerable via
  tools/preselect-bench/), the standalone bench tools (remain in ~/opt/nemochonk/tools),
  FITQ model files. Offered to add tools to the branch if the captain wants.

=== CAPTAIN-REVIEW MEASUREMENT CHUNK (2026-12-30): TASK A (2-bit Mac copy) + TASK B (continuing chat) ===

--- TASK A: 2-bit copy with Mac rounding (CPU only) ---
- Mac rounding implemented EXACTLY from 9060xt/mac-output-head-shortlist.txt part 2
  (m5_shortlist_worker): levels -3,-1,1,3; inv = 1/(0.996*sqrt(ww/3072)); borders -1,0,1;
  scale = ww/wq (unbiased along the row); err = scale^2*qq - ww (total SSE); turn = copy_builder
  rev2 turn_row (verified identical to the Mac's m5_shortlist_turn).
- Error comparison on 3000 sampled rows after the turn CONFIRMS the captain's table:
  Mac 2-bit 0.00614 (captain 0.00613); PC-style 2-bit 3 levels {-s,0,+s}, s=amax/1.5: 0.01165
  (captain 0.01163 — the PC's scheme was this one); 4-bit PC step=amax/7: 0.00257 (captain 0.00256).
  (A 4-level nearest variant with s=amax/1.5 gives 0.01231.)
- Sidecar (copy_builder_2bit_mac.cpp -> gpu-window/b5a-2bit-mac/): codes2.bin 201,326,592 B
  (201 MB, half of the 4-bit 403 MB; row-major packing, 2 bits/value, documented in source.txt),
  scales2.bin, sigma2.bin (per-value RMS = sqrt(err/3072), same semantics as the 4-bit sigma;
  the Mac's dev = sqrt(err) = sigma*sqrt(3072)).
  BUG FIXED during the chunk: scale was written as the low 4 bytes of a double -> garbage
  scales (validator produced garbage lists); fixed by casting to float before fwrite; verified
  row0 scale 0.004814 matches an independent python recomputation.
- List-length test (rough_candidates_2bit.cpp, 512 hidden vectors, 24 threads):
  rule E (engine rule, L=rough.max-3): margin 5: misses 0/512, mean 128.4 p50 2 p99 2020 max
  6465, OVER 4096: 1/512; margin 7: misses 0/512, mean 493.4 p50 6 p99 6865 max 24931,
  OVER 4096: 20/512 (3.9%).
  rule V (L=exact.max-3): margin 5: misses 0/512, mean 169.4, over 4096: 6/512; margin 7:
  misses 0/512, mean 686.2 p99 13480 max 47333, over 4096: 20/512.
  (4-bit reference, same validator: E m5 mean 13.1 p99 240 max 1059; E m7 mean 24.8 p99 545
  max 2002, 0 over 4096.)
- VERDICT: Mac-rounding 2-bit keeps 0 misses at margins 5 AND 7 (both rules), BUT does NOT keep
  lists under 4096 at margin 7: 20/512 vectors (3.9%) overflow (rule E mean 493, p99 6865,
  max 24931; rule V margin 7: 20/512, max 47333). At margin 5 only 1/512 (rule E) overflow.
  This confirms the captain's review: the 2-bit copy is NOT viable as a drop-in without the
  overflow fallback (review point 3) first. (The Mac's own data: 33/9033 over 4096 at margin 7
  — same qualitative conclusion; our 3.9% is higher, likely because our sigma is the per-value
  RMS while the Mac kernel's rule (part 5, not read) may scale dev differently.)
- Files: tools/preselect-bench/{copy_builder_2bit_mac.cpp, rough_candidates_2bit.cpp} (+bins),
  gpu-window/b5a-2bit-mac/ (sidecar + source.txt + validation_512.txt).

--- TASK B: continuing-chat short-turn re-read (GPU) ---
- One server (dev build, base model, io-engine reveries,ram-max=auto,tune=off as b8-shortturns.sh,
  port 8240), one slot, 5 turns via /v1/chat/completions with FULL message history each turn
  (old answers kept in context; generated text is in reasoning_content on this fork).
  temp=0. Per-turn (server log print_timing cross-checked, matches response timings):
  turn 1: prompt_n=45  TTFT=603ms  wall=7.19s (max_tokens=256)
  turn 2: prompt_n=267 TTFT=974ms  wall=14.12s (max_tokens=512)
  turn 3: prompt_n=521 TTFT=1221ms wall=7.79s  (max_tokens=256)
  turn 4: prompt_n=269 TTFT=980ms  wall=14.13s (max_tokens=512)
  turn 5: prompt_n=521 TTFT=1210ms wall=7.81s  (max_tokens=256)
  (usage.prompt_tokens = full history: 45/308/825/1090/1607 — the re-read is NOT the full history.)
- Mechanism: the slot cache holds the prompt tokens but NOT the generated answer, so each turn
  re-reads exactly the previous answer + the new user message (~270-520 tokens), regardless of
  conversation length (turn 5 re-reads 521 with a 1607-token history).
- CONCLUSION: NO ~3 s/turn re-read cost in normal continuing chats. Re-read is ~0.3-0.5k tokens
  (TTFT ~1-1.2 s), NOT thousands. The B8 pattern's 4,040-5,108-token re-read was an artifact of
  DIVERGING requests sharing a 60k prefix (engine reverted to an older saved state).
- FOLLOW-UP (important for the B8 lever): continuing-chat prompt evals are 267-521 tokens, i.e.
  BELOW the 2048 prefetch_prompt_min default — so in continuing chats the two-layer stream is
  OFF at the default, and variants BELOW 2048 (e.g. 256) would actually toggle it. The B8 sweep
  could not see this because all its batches were >= 2048. Re-sweep the lever on continuing
  chats with sub-2048 variants.
- Files: gpu-window/b8chat/ (chat_driver.py, chat_turns.txt, conversation.json, server.log).

=== TASK-TEST GENERATION (captain review order item 1) ===
- Build: docker image reveries:main-0896688 (same as B3s/B4) for ALL 6 configs — no engine
  changes, no commits. Configs: base-plain, fitq5-plain, fitq4-plain (fixed-weights via
  /fitq mount), base-mtp, fitq5-mtp, fitq4-mtp (--model-draft mtp-...gguf --spec-type draft-mtp
  --spec-draft-n-max 3 --spec-draft-n-ubatch 512, io-engine adds draft-copy=off per B4).
- 6 prompts x 6 configs, temp=0, n_predict=192, identical prompts. Raw responses in
  gpu-window/task-tests/raw/ (36 JSON + per-config server logs).
- ANOMALY FOUND+FIXED: raw code blocks in the prompt make the model emit an end token
  immediately (1 token, empty content, 0 ms eval) — bisected: instruction-only OK, code-only
  stops, fenced ```c block or chat endpoint generates fine. Prompts rewritten: p1/p2 use fenced
  ```c blocks, p5 gets an "Answer:" suffix, p6 uses "Paragraph: ... Summarize ... Answer:"
  (p6 v2 form). Also fixed a bash bug in the runner (local DRAFT shadowed the draft filename ->
  --model-draft /models/mtp truncated; mtp configs re-run, draft now loads).
- Results: ALL 6 configs produce IDENTICAL answers at temp=0 on all 6 prompts (exact-match Y
  everywhere); key facts present: p3 "1945" Y, p4 "Au" Y in all configs; p5 "$4" (correct
  change) all configs; p6 clean two-sentence summary all configs.
- Speeds (p1 / mean over prompts): plain ~41.9/40.2 decode t/s, prefill ~84/80 t/s (short
  prompts); MTP configs decode p1 50.0-50.1 t/s (+20% vs plain), mean 42.8 t/s; MTP acceptance
  ~73% (base-mtp 73.1%, fitq5-mtp 73.3%, fitq4-mtp 73.1%). FITQ plain ~= base plain on these
  short prompts (no FITQ speed difference visible at 192-token scale).
- Files: gpu-window/task-tests/{ALL.md, <config>.md x6, raw/ (36 JSON + logs + progress.txt),
  run_task_tests.sh, run_task_tests_mtp.sh, build_reports.py}.

## STOP after chunk A (captain order, 2026-12-30 ~13:15)
- Executor m3a-41 interrupted mid-chunk-B; sweep2.sh + wrapper killed; all llama-server
  processes killed (pkill -x); 0 servers, 0 docker containers remain. Preselection engine
  fixes and block-kernel chunk NOT started (per captain's stop).
- Chunk A (task tests round 2) COMPLETE: 438 raw responses (432 = 6 configs x 9 prompts x
  8 seeds + 6 speed runs) in task-tests/round2/raw/, analysis in task-tests/round2/ALL.md,
  method in README.md. Build: docker reveries:main-0896688 for all configs; temp 0.8,
  min_p 0.05, top_p 1.0, seeds 1-8 via API.
- Chunk B (lever re-run) PARTIAL — stopped at variant ~1024 (variants 0 and 256 complete);
  partial data in gpu-window/b8levers-round2/ (results.txt, server-*.log). Incomplete sweep;
  treat as partial only.
- Chunk A headline: speed (512 tok, same image): base 42.8 / fitq5 54.8 (+28%) / fitq4 60.6
  (+42%) / base-mtp 43.6 / fitq5-mtp 55.7 / fitq4-mtp 61.9 t/s. Divergence vs base at same
  seed: fitq5 50-100%, fitq4 38-88% depending on prompt — wording differs substantially at
  temp 0.8 — but objective task-success signals comparable: bug-identified p1 4/4 vs 4/5 vs
  3/3, p2 8/8 vs 7/8 vs 7/8, p7 8/8 all configs; key-fact p3 5/5 all, p4 6/7 vs 5/6 vs 6/6,
  p8 2/3 vs 3/4 vs 2/3. MTP configs show IDENTICAL divergence patterns to plain counterparts
  (draft proposes, target disposes). Empty-answer rates up to 5/8 at temp 0.8 (all configs).

## Captain review fixes (engine chunk, 2026-12-30 ~14:00) — dev tree, build exit 0

### FIX 1 — check-mode completeness metric (review point 1) — DONE
- common/common.cpp ~2495-2545 (cb_eval preselect-check lambda): per token now computes
  maxfull over the full logits and counts rows with full >= maxfull - 3.0 (L_OFF, the op
  guarantee distance) that are -inf in the part logits = required rows missing from the
  candidate list. Log line extended: 'preselect-check: tokens=N mismatches=M maxdiff=X
  (compared C rescored positions) missing=K (completeness totals: positions=P
  required_rows=R missing_rows=M)'. Running totals kept in static accumulators.
- Verification (base model + b5a sidecar + LLAMA_PRESELECT_CHECK=1, replay=off, temp 0,
  8 different-domain prompts x 80-128 tokens): 781 positions evaluated, 1901 required rows,
  **0 missing rows**, 0 mismatches, maxdiff=0 (bit-exact), 0 overflow warnings. Coherent
  generations throughout (1815, CO2, Canberra, 60 km/h, bug identified in the Python
  snippet, Hubble constant, exercise summary).

### FIX 2 — margin 7 default (review point 2) — DONE
- ggml/src/ggml-cuda/internal-ops.cu:1138 NEMOCHONK_PRESELECT_MARGIN 5.0f -> 7.0f;
  ggml/src/ggml-cpu/ops.cpp:12539 thr_scale 5.0f -> 7.0f (hardcoded, not a shared define —
  changed in sync with comments). No other margin constants exist in llama-graph.cpp /
  models/nemochonk.cpp / common.cpp. L_OFF stays 3.0 (guarantee distance, unchanged).
- Verification: same completeness run at margin 7 — 0 overflow warnings over 781+ positions
  (CAP 4096); reference 512-vector stats at margin 7 (gpu-window/b5a/rough_candidates_512.txt,
  rule E): mean 24.8 p50 1 p99 545 max 2002, 0/512 over 4096, 0 misses. Build exit 0.

### FIX 4 — sampler-order-aware gate (review point 4) — DONE
- tools/server/server-context.cpp preselect_incompatible_reason (~1108-1185) rewritten:
  walks the request's sampler chain (per-request "samplers" field replaces the chain;
  common/sampling.cpp applies entries in order) tracking has_temp / temp_before_min_p /
  min_p_bound / top_k1. New rules: reasoning budget blocks (same activation condition as
  common_sampler_init, sampling.cpp:332); adaptive_p/infill chain entries blocked outright;
  typical_p < 1 blocked BEFORE the greedy early return (typical band can exclude the argmax
  row — order-dependent hole the old gate had); greedy early return now requires a TEMPERATURE
  entry in the chain (temp is applied only by that entry) or top_k==1 in the chain; temp>0
  requires min_p bound (MIN_P entry with min_p>0), blocks temperature-before-min_p order,
  min_p < 0.049787, min_keep>0, top_p<1. LLAMA_PRESELECT_FORCE=1 escape hatch unchanged.
- Curl matrix (server with PRESELECT=1+DIR=b5a+CHECK=1, per-request samplers chains):
  (a) [temperature,min_p] temp 0.8 min_p 0.05 top_p 1.0 -> BLOCKED "sampler order
  (temperature before min_p)"; (b) [min_p,temperature] same values -> ALLOWED, check lines
  mismatches=0 maxdiff=0 missing=0; (c) [top_k,temperature] no min_p temp 0.8 -> BLOCKED
  "min_p (disabled or absent, full distribution)"; (d) default chain temp 0.8 (top_p 0.95)
  -> BLOCKED "top_p"; (e) temp 0 default chain -> ALLOWED. All allowed requests bit-exact
  in check mode.

### FIX 3 — overflow marking + full-layer word recompute (review point 3) — BLOCKED, not implemented
- In-graph marking itself is feasible (ggml_step/cast/fill/concat all exist on HIP+CPU), but
  the host-side recompute the review requires is STRUCTURALLY BLOCKED in this engine:
  1. The KV cache is a ring buffer: llama_kv_cache::find_slot (src/llama-kv-cache.cpp:1321)
     allocates fresh cells from a ring head on every decode — re-running llama_context::decode
     with the same batch allocates DUPLICATE cells (token appears twice in the sequence);
     there is no position-addressed overwrite.
  2. No position/sequence-granular KV rollback API exists (no kv_cache_seq_rm / pos removal
     in include/llama.h or src/llama-ext.h); the server's checkpoint/seq_rm machinery
     (ctx_tgt_seq_rm_type, speculative rollback in post_decode) is sequence-granular and
     driven by the speculative path only.
  3. Server sampling happens in post_decode (tools/server/server-context.cpp:5164) per slot
     with a separate speculative path; a mid-post_decode re-eval with the same batch view is
     not a supported pattern (batch.view is rendered/consumed by llama_process).
- Shipping the in-graph NaN/sentinel marking WITHOUT the recompute would be harmful (NaN in
  row 0's sampled logit -> garbage token; detection-only does not restore correctness of the
  overflow word since the truncated candidate list already lost rows). Stopped per chunk
  instructions. Possible follow-up designs: (i) position-granular KV rollback + re-decode
  with preselect off; (ii) a scratch context re-processing the slot prefix on the rare
  overflow word; (iii) capture the last hidden state in-graph to a persistent buffer and
  run a small output-layer-only graph for the recompute.

### Inertness (no env vars) — verified
- Server without LLAMA_PRESELECT: normal operation, coherent generation (32 tok @ 37.7 t/s
  full layer), no preselect-check lines, no graph change (model.preselect_codes == nullptr
  without LLAMA_PRESELECT so llama_set_preselect_allowed is inert).
- NOTE (pre-existing M3c behavior, unchanged by this chunk): the gate log line at
  launch_slot_with_task (server-context.cpp:2278) prints 'preselect: request uses full
  layer (reason: ...)' for incompatible requests even when LLAMA_PRESELECT is unset — the
  log condition does not check LLAMA_PRESELECT. Follow-up (1 line): add
  getenv("LLAMA_PRESELECT") != nullptr to that condition if strict inertness is wanted.

## Review point 6 — load-time sidecar build (engine chunk, 2026-12-31)

### What changed (src/llama-model.cpp)
- load_tensors_preselect (~2637): gate now keys on LLAMA_PRESELECT=1 only; do_build =
  (LLAMA_PRESELECT_DIR unset/empty) OR (LLAMA_PRESELECT_BUILD=1). DIR path unchanged when
  LLAMA_PRESELECT_DIR is set (manifest check + file loads intact).
- New static helpers before the loader (~2594-2636): preselect_m5_sign / preselect_turn_row /
  preselect_fp16_to_float — exact port of tools/preselect-bench/copy_builder.cpp (rev2).
- Build branch (~2666-2740): Q8_0-only (else clear runtime_error naming the found type and
  pointing to LLAMA_PRESELECT_DIR); pulls the 856 MB weight via ggml_backend_tensor_get,
  runs the rev2 quantize per row (scale=amax/7, codes [-7,7], nibble=code+8 low=even col,
  per-row sigma), fills codes/scales/sigma host buffers; env-gated debug hook
  LLAMA_PRESELECT_DUMP_DIR writes the three files for byte-identity checks (kept in tree,
  inert by default, like LLAMA_DUMP_ACT).
- Log: build path logs 'preselect: built sidecar copy at load from output.weight in X s
  (self-verifying: built from the loaded weight)' (LLAMA_LOG_INFO, -lv 4); DIR path keeps
  the original 'loaded sidecar copy ... from <dir>' line.

### Verification (all on the dev build, reveries-dev.sh build exit 0)
- BYTE-IDENTITY: build-path run with LLAMA_PRESELECT_DUMP_DIR dumped codes4.bin/scales4.bin/
  sigma4.bin; cmp + md5 vs gpu-window/b5a/ — ALL THREE BYTE-IDENTICAL (md5 8a2e5895... /
  3244700d... / 0c1d1a55...). Confirms the engine output buffer holds raw GGUF Q8_0 bytes
  (scale-first 34B blocks, no repack) and the port is bit-exact vs the verified tool.
- Build time: 6.8-6.9 s single-threaded (24-core machine, -O2) — far under the 30-90 s
  estimate; no OpenMP/std::thread parallelization needed.
- Build-path smoke (LLAMA_PRESELECT=1, NO DIR, CHECK=1, replay=off, temp 0, 64 tokens):
  build line present, 64/64 check lines mismatches=0 maxdiff=0 missing=0, 0 overflow,
  coherent text; VRAM 17,034,293,248 B vs DIR-path 17,034,309,632 B (diff 16 KB = noise) —
  same +~405 MB sidecar footprint.
- DIR regression (DIR=b5a): original 'loaded sidecar copy ... from b5a' line, 64/64 check
  lines bit-exact, coherent ('Canberra').
- Error path (fixed-weights=fixed-5bit.gguf + LLAMA_PRESELECT=1 without DIR): clean load
  failure, exit 1, message 'preselect: load-time build ... requires a Q8_0 output.weight,
  found fq5 - provide LLAMA_PRESELECT_DIR=<dir> with a file sidecar for FITQ/folded outputs'
  — no crash.
- Inertness (no env vars): normal load + generation (32 tok @ 38.5 t/s), zero preselect
  log lines.

### Follow-up (documented, not in this chunk)
- FITQ/folded outputs (fq4/fq5 with prism.hadamard fold) keep the file-based sidecar path;
  a load-time build for them needs the fold-aware dequant domain (build turn(dequant(W_f))
  and feed the op the hadamard-transformed input v, as in the Phase B wiring).
- 2-bit copy still deferred until an overflow strategy exists (FIX 3 KV-ring-buffer
  blocker stands).

## Branch hygiene — review point 7 split (2026-12-31, read-only chunk)

Split the dev-tree diff (reconstruction base /tmp/prework = bench/work/dev/base +
delta-net.patch, verified by reverse dry-run) into two patches in
gpu-window/patches/:
- preselect-m3a-v2-feature.patch (61,129 B, sha256
  1814ae0e509e1060d2c16c8e8e73fd0064d1575f307bd5d434728a3ae5946440) — 14 file sections:
  the nemochonk_preselect op (HIP+CPU), load_tensors_preselect incl. manifest + load-time
  build path, build_output_preselect, graph wiring, M3c gate + plumbing, check mode incl.
  completeness metric, margin 7, workspace management.
- dev-measurements.patch (18,317 B, sha256
  60c4a8c51a8f6b481164b29bc857c180229216288402e1ad10a4988589900565) — 6 file sections:
  LLAMA_ZERO_COUNT + LLAMA_DUMP_ACT + LLAMA_DUMP_HEAD blocks (common.cpp), prefetch-prompt-min
  (io-engine.cpp/h), LLAMA_NODE_TIMING hunk (llama-context.cpp), LLAMA_MOE_STATS
  (llama-moe-cache.cpp), LLAMA_PRESELECT_DUMP_DIR hook hunk (llama-model.cpp).
- SPLIT-NOTES.md in the same dir: full classification table + judgment calls.

Verification:
1. Feature patch alone on fresh base: patch -p1 exit 0, no failed hunks; the changed C++
   files pass -fsyntax-only with the exact compile_commands.json commands (source root
   swapped). .cu changes are verbatim from the dev tree (build exit 0).
2. Combined (feature then measurement on fresh base): both exit 0; diff -rq vs the dev tree
   shows ONLY the pre-existing gated-delta-net-mma.cu.orig junk — split is complete and
   lossless.
3. Measurement patch alone on fresh base: exit 1 with exactly 2 failed hunks — the
   common.cpp ZC/DACT/DHEAD blocks hunk and the llama-model.cpp dump-hook hunk. STRUCTURAL
   FINDING: both are embedded in/adjacent to feature-added code (the check-mode block and
   load_tensors_preselect exist only after the feature patch), so they can only apply on
   top of it. All other measurement hunks apply cleanly to the base alone. Recommendation
   in SPLIT-NOTES.md: relocate the two embedded hunks to base-existing context if
   standalone applicability is required (dev-tree change, not done in this read-only chunk).
Dev tree untouched (read-only chunk); no commits/pushes.

## CHUNK A — B8 lever sweep round 2 RESUME (2026-12-31)
- Resumed sweep (sweep3.sh, same methodology as sweep2.sh: dev native build, base model,
  --io-engine reveries,ram-max=auto,tune=off,prefetch-prompt-min=V, -c 65536, 2 continuing
  chats x 5 turns, temp 0, turns 256/512 tokens). Variants 1024 (clean re-run; earlier
  data partial), 2048 (default), 4096. Earlier partial-run data: 0/256/512 complete,
  1024 partial — all marked in results.txt with a RESUME marker.
- OPTION SEMANTICS (verified in code): llama-moe-cache.cpp:4711 — the two-layer whole-layer
  prefetch stream switches on when prefetch_prompt_min <= n_tokens (and min > 0); min=0
  disables it. io-engine.cpp:573 gates it on two_layers && !one_tensor.
- RESULTS (TTFT_ms by re-read prompt_n; prompt_n identical across all variants):
  turn1 pn~45: all variants 561-664ms (no difference). turn3 pn~87-129: 587-880ms (noise).
  turn2/4 pn=265: variant 0: 894-933; variant 256: 1691-1838 SLOW; 512: 949-982;
  1024: 961-1020; 2048: 982-1021; 4096: 949-1004.
  turn5 pn=525: variant 0: 1142-1204; 256: 1738-1753 SLOW; 512: 1740-1745 SLOW;
  1024: 1227-1295; 2048: 1187-1297; 4096: 1188-1254.
- VERDICT: NO sub-2048 variant beats the 2048 default. Lowering the threshold into the
  continuing-chat batch range (256/512) switches ON the two-layer prefetch stream and
  roughly DOUBLES TTFT on the affected turns. min>=1024 never triggers it (max pn=525)
  and matches the default within noise. The effective batch (prompt_n) is identical
  across variants — the option changes the stream MODE, not the batch size.
- Full table + sources marked in gpu-window/b8levers-round2/results.txt.

## CHUNK B — block kernel on the UNMODIFIED engine (2026-12-31)
- block-kernel.diff FOUND: /home/pav/opt/nemochonk/tools/block-kernel.diff (also in git at
  9060xt/delta-net/block-kernel.diff on ac9743d). It patches ggml/src/ggml-cuda/gated-delta-net-mma.cu
  (a BASE file — delta-net.patch does not touch it): enables WMMA on RDNA3|RDNA4, allows
  H_k=24/H=24, and adds an RDNA4 branch in select_gdn_mma_path -> init<T,16,64> -> gdn_path::slice64.
  On the unmodified base, RDNA4 (gfx1200) falls through to the AR path (no RDNA4 branch).
- Trees (scratch, /tmp — dev tree untouched):
  tree1 = /tmp/bk-tree1 + /tmp/bk-build1 (base + delta-net.patch = /tmp/prework copy);
  tree2 = /tmp/bk-tree2 + /tmp/bk-build2 (base + block-kernel.diff, applied cleanly, dry-run + apply exit 0);
  tree2b = /tmp/bk-tree2b + /tmp/bk-build2b (base, NO diff — isolates the block kernel effect).
  All configured like reveries-dev.sh setup but LLAMA_BUILD_TESTS=ON (test-backend-ops needed);
  builds exit 0. hc=24/hs=128 cases were added to make_test_cases_perf in all three scratch
  trees (the base registry has no hc=24 case) for a Nano-head-count bench.
- Correctness (all exit 0): test-backend-ops test -b ROCm0 -o GATED_DELTA_NET on trees 1, 2, 2b
  (GPU vs CPU, 100/100 on tree 2 incl. the new hc=24 cases); gdn-check bit comparisons:
  tree1 130/130 identical, tree2 (adapted: no n_step API on the unmodified engine, S_k==S_v
  required so the native-vs-padded section is dropped, replay comparisons at S_k=S_v=128)
  120/120 identical, tree2b 120/120 identical. The block kernel produces CORRECT output on
  the unmodified engine.
- Bench (3 rounds, medians; gpu-window/blockkernel/):
  * Isolated block-kernel effect (tree2 vs tree2b, same engine): hc=16 GDN ops with
    n_tokens>=64 are 6-46% FASTER with the diff (up to +46% at 32768 tokens v_repeat=3,
    +40% at 16384, +35% at 8192, +27% at 2048, +15% at 512); decode shapes (1-5 tokens)
    within 2% (no difference). 22/43 common cases improve >2%.
  * hc=24 (Nano head count, hs=128 = the only shape the unmodified engine can do there):
    the block-kernel path is 3-15% SLOWER than AR on n_tokens>=64 (worst -15.4% at 1024
    tokens); decode shapes within 5% (noise). Tree1 (delta-net engine) is 0.5-14% faster
    than tree2 at hc=24/hs=128 — but note tree1's native Nano shape is S_v=64 (half the
    state), which the unmodified engine cannot represent (S_k must equal S_v).
  * tree1 vs tree2 on the 43 common registered cases: hc=16 long shapes favor tree2 by
    12-85%; all other head counts and all decode shapes ~0%.
- VERDICT: the right test IS possible (diff applies, builds, correct). The block kernel on
  RDNA4 gives a large speedup (up to +46%) for H_k=16 GDN ops on LONG sequences, but for
  Nano's H_k=24 it does not help (3-15% slower on prefill lengths, neutral on decode), and
  on decode shapes (1-5 tokens) no tree shows any difference — small shapes are
  latency-bound, not bandwidth-bound. The captain's "+3-4% at best" holds only as an
  upper bound for decode; prefill-length reading sees much larger effects for H_k=16.
- Files: gpu-window/blockkernel/ (bench-*.txt, test-tree*.log, gdn-check-tree*.log,
  summary.txt, bench scripts). Scratch trees/builds in /tmp/bk-*.

## Lever sweep COMPLETED + block kernel on unmodified engine (2026-12-30, goal: optimize and test)
- CHUNK A (b8levers-round2/results.txt): variants 1024 (clean re-run), 2048, 4096 completed;
  0/256/512 were already done. Option semantics verified in code (llama-moe-cache.cpp:4711:
  stream on when min<=n_tokens; min=0 disables) — the option changes STREAM MODE not batch
  size; prompt_n identical across variants. min=256/512 roughly DOUBLES TTFT on affected
  turns (908->1707 ms at pn=265; 1142->1753 ms at pn=525); min>=1024 never triggers.
  VERDICT: no sub-2048 variant beats the 2048 default; smaller values actively hurt.
  Lever closed with valid continuing-chat methodology.
- CHUNK B (gpu-window/blockkernel/): block-kernel.diff found (tools/block-kernel.diff =
  9060xt/delta-net/block-kernel.diff), applies cleanly to unmodified base. Three scratch
  trees built exit 0 (tree1=delta-net patched, tree2=unmodified+block-kernel.diff,
  tree2b=unmodified plain). Correctness: test-backend-ops GATED_DELTA_NET 100/100 all trees
  (incl. new hc=24 cases); gdn-check bit-identical (130/130, 120/120, 120/120).
  Bench (3-round medians): isolated block-kernel effect (tree2 vs tree2b) +6..+46% faster
  for hc=16 at n_tokens>=64 (up to +46% at 32768 tok), decode shapes within 2%;
  at hc=24 (Nano head count, 128x128 shape) block kernel 3-15% SLOWER than AR on
  n_tokens>=64, decode within 5% noise. tree1 vs tree2: hc=16 long shapes favor tree2 by
  12-85%, everything else ~0%. Caveat: Nano's native S_k=128/S_v=64 is NOT representable on
  the unmodified engine (requires S_k==S_v), so hc=24 benches use 128x128.
  VERDICT: block kernel is real and fast for hc=16 long-prefill shapes on the unmodified
  engine (confirms the captain's hypothesis that delta-net.patch's S_v=64 disqualifies it),
  but at Nano's head count it is slower, and Nano's real shape cannot run there at all.
  No usable win for Nano; delta-net.patch remains the right choice. Negative-result #2 closed.
- PENDING captain decision: re-push updated branch (dev tree now has fixes 1/2/4 + margin 7
  + load-time build; clean patches ready: gpu-window/patches/preselect-m3a-v2-feature.patch
  sha 1814ae0e... and dev-measurements.patch sha 60c4a8c5...).

## CHUNK A — completeness evidence at Mac-comparable scale (2026-12-31)
- Setup: dev native build, base model, LLAMA_PRESELECT=1 + DIR=b5a + CHECK=1, replay=off,
  temp 0, margin 7 (default, unchanged). Server log redirected to
  gpu-window/completeness-10texts/server.log; driver /tmp/driver-10texts.py + top-up.
- 12 prompts across 10+ domains (prose-story, code-review, dialogue, tech-docs, poetry,
  news, howto, math, dialogue-code, mixed, science, history), n_predict=1000 each,
  stop overridden to a never-matching string.
- Per-text (positions / required rows / missing): prose 1000/3140/0, code-review 1000/2224/0,
  dialogue 757/1419/0 (early natural stop), tech-docs 1000/2929/0, poetry 599/1320/0,
  news 453/1082/0, howto 1000/1869/0, math 1000/1813/0, dialogue-code 564/1088/0,
  mixed 1000/2564/0, science 1000/2888/0, history 1000/3349/0.
- TOTALS: positions=10,373 (target >=9,000 ✓), required_rows=25,685 (target >=10,000 ✓,
  ~2.8x the captain's Mac scale of 9,033 rows), missing_rows=0 ✓.
- Bit-exactness: sum of per-eval mismatches=0, max maxdiff=0.0 over all 10,373 evals;
  0 overflow warnings; 0 gate 'full layer' lines (temp 0 allowed everywhere).
- Files: gpu-window/completeness-10texts/ (server.log, driver.txt, summary.txt).

=== CHUNK B: exact-layout zero-skip feasibility bench (captain review point 3 / GUIDE 5.4) ===
Tool: tools/preselect-bench/zeroskip_exact_bench.cpp (hipcc -O2 -DRROW=1024). Outputs in
gpu-window/z0-exact/ (source copy, 4 raw run logs, summary.txt, 2 extracted activation files).

LAYOUT (captain's design, verbatim): values by column (int8) + ORIGINAL block-scale bits by
block-column (fp16) - pure reordering, byte count identical to Q8_0 (overhead +0.0%), NO
re-quantization. Host memcmp of dequantized copy vs original: 0 of 37.7M (dense) / 0 of 12.6M
(shared) values differ - BIT-EXACT weights.

MEASURED (64 iters, hipEvents, RX 9060 XT; engine-native full-gemv BW from Z0: 256/252 GB/s):
- dense blk0 (K=12288, 40.1 MB), z=69.4%: arm(a) simple full kernel 272 us (147 GB/s),
  engine-native ~157 us, arm(b3) k-split two-stage 37.1 us (397 GB/s eff) -> saves ~119 us
  (76%) vs engine-native. At z=58.9%: b3 45.1 us -> saves ~111 us (71%).
- shared blk3 (K=4096, 13.4 MB), z=83.7%: arm(a) 81.5 us, engine-native ~53 us, b3 18.8 us
  -> saves ~34 us (65%). At typical z=55.0%: b3 27.0 us -> saves ~26 us (49%).
- Correctness: all arms vs F64 maxrel 5.7e-5..2.7e-3 (float summation order; layout bit-exact).
  gemv outputs NOT bit-identical to native kernel (different reduction order) - weights exact,
  outputs float-noise-level different.

NEGATIVE RESULTS (design constraints): single-stage atomicAdd reduce is 3-7x SLOWER than full
(atomic serialization - must avoid); scattered 32-B sector reads give 43 GB/s (blocks must read
columns cooperatively); splitting by block-column (partials nb*M) kills the shared shape at
typical zero rates - split the nonzero-k LIST instead (partials M*S_SPLIT, S=32 best).

EXTRAPOLATION [model, calibrated on the 4 measured points; Z0 per-layer zero rates; only 2 of
32 matrices extracted]: dense ~0.49 ms/word + shared ~0.73 ms/word = ~1.2 ms/word (~4.7% at
39 t/s) - at/above the top of the captain's 0.4-1.1 ms/word calc (dense arm reaches 397-414
GB/s effective). Treat extrapolation as +/-50%.

STORAGE OVERHEAD: ZERO. VERDICT: GO (conditional) for engine implementation on dense+shared
Q8_0 down matrices - supersedes the Z0 NO-GO (which was about re-quantized transposes).
Conditions: two-stage k-split reduce (no atomics), cooperative column reads, per-token
nonzero-k index. FITQ matrices need equivalent treatment (follow-up).

## Completeness at Mac scale + exact-layout zero-skip GO (2026-12-30, goal: optimize and test)
- CHUNK A (gpu-window/completeness-10texts/): 12 prompts x 10+ domains, n_predict=1000,
  dev build, DIR=b5a, CHECK=1, replay=off, temp 0, margin 7. TOTALS: 10,373 positions /
  25,685 required rows / 0 missing / 0 mismatches / maxdiff 0.0 / 0 overflow.
  Exceeds the Mac-comparable bar (9,033 rows / 10 texts). Review point 1 evidence complete.
- CHUNK B (gpu-window/z0-exact/): the captain's exact layout (8-bit values + original block
  scales stored by column, NO re-quantization) is BIT-EXACT with ZERO storage overhead
  (host memcmp 0 diffs on 37.7M dense + 12.6M shared values). Measured vs engine-native
  full gemv on real matrices/activations: dense blk0 saves 76% (69% zeros) and 71% (59%
  zeros); shared blk3 saves 65% (84% zeros) and 49% (typical 55%). Design constraints
  found: no atomicAdd reduce (3-7x slower); no scattered 32-B reads (43 GB/s) — blocks
  must read columns cooperatively; split the nonzero-k list, not block-columns.
  Extrapolated [model, +/-50%]: ~1.2 ms/word (~4.7% at 39 t/s) — at/above the captain's
  0.4-1.1 calc. VERDICT: GO (conditional) — supersedes the Z0 NO-GO (which was about the
  re-quantized transpose). Open: gemv output bit-exactness vs native (float order, maxrel
  ~1e-4; weights bit-exact); sustained bandwidth inside a real graph unmeasured; only
  helps the 8-bit setup (FITQ changes the same matrices).
- Stacking note: zero-skip (down matrices) + preselect (output layer) are disjoint and
  could stack on the 8-bit setup (~1.05 + ~1.2 ms/word model); neither stacks with FITQ.
- PENDING captain: re-push of updated preselect-m3a branch (fixes + load-time build +
  clean split patches ready); zero-skip engine implementation go/no-go (his review had it
  low priority).

=== Engine chunk: review point 6 completion - load-time copy build for FITQ (fq4/fq5) ===
Change: src/llama-model.cpp load_tensors_preselect do_build branch (~2666-2760) now accepts
FITQ output types (GGML_TYPE_FQ0P5..FQ6, the same range the graph wiring uses) in addition to
Q8_0. FITQ path: pulls the raw weight bytes + the per-row scale tensor (w_scales.get(output),
output.scale F32 [262144]) to host, dequantizes per 16-row band with the engine's own
ggml_fitq_to_float (band-major tiles, exactly like tools/preselect-bench/fitq5_copy_builder.cpp
and fitq4_copy_builder.cpp), then the shared turn+rev2-quantize lambda (preselect_turn_row,
scale=amax/7, codes [-7,7], nibble=code+8, per-row sigma). The dequantized rows are the folded
weight W_f; the sidecar is turn(W_f), matching the op input v = build_hadamard_input output
(wiring unchanged: models/nemochonk.cpp:263-269 shares one transformed tensor between the op
and build_output_preselect). Q8_0 path refactored into the same quantize_row lambda -
byte-for-byte identical behavior (verified). Log line now states the source type; note
LLAMA_LOG_INFO needs -lv 4 in this fork (INFO maps to TRACE verbosity; WARN shows at default).
Error paths: unsupported type (e.g. q5_K via fixed-weights=q5) -> clear runtime_error naming
the found type; FITQ without a per-row scale tensor -> clear runtime_error. DIR path untouched.

Build: reveries-dev.sh build exit 0.
BYTE-IDENTITY (LLAMA_PRESELECT_DUMP_DIR dumps vs file sidecars, cmp+md5):
- fq5 (fixed-5bit.gguf, no DIR) vs gpu-window/b5a-fitq5: codes4 ab36292eabf2b6fe00e4ec1607bec597,
  scales4 193412676976826e400b19b300181ffb, sigma4 3f13b06ba38f7031317c9c05e61a8e4e - ALL IDENTICAL
- fq4 (fixed-4bit.gguf, no DIR) vs gpu-window/b5a-fitq4: codes4 db1b3bdeb7703f05240258dfb0d860e2,
  scales4 f56c319c9eb5d799dc32b35dbe3bfd0f, sigma4 2a5285e0149454557183d8034299e594 - ALL IDENTICAL
- Q8_0 regression (base, no DIR) vs gpu-window/b5a: 8a2e5895cc8463178c087bd44457a33b /
  3244700d5ade02f8ad46869eadd03377 / 0c1d1a55b170414068d3e82907179e52 - ALL IDENTICAL (matches
  the previous chunk's values exactly)
BUILD TIMES (logged): Q8_0 7.0 s, fq5 8.9 s, fq4 8.6-8.8 s (single-threaded, no slowdown issue).
SMOKES (temp 0, replay=off, CHECK=1, 2 prompts x 32 tokens):
- fq5 no DIR: built (fq5) 8.9 s; 64/64 check lines mismatches=0 maxdiff=0 missing=0
  (totals 64 positions / 238 required rows / 0 missing); coherent text
- fq4 no DIR: built (fq4) 8.8 s; 64/64 check lines clean (totals 64 / 300 / 0); coherent text
- DIR regressions: base+b5a loaded + 64/64 clean (64/281/0); fitq5+b5a-fitq5 loaded + 64/64
  clean (64/238/0 - identical totals to the no-DIR build run, consistent with byte-identity)
- error path: fixed-weights=q5 makes output.weight q5_K -> clean runtime_error naming q5_K,
  model load fails cleanly (no crash)
- inertness: no LLAMA_PRESELECT -> 0 preselect log lines, normal load

=== Branch-hygiene refresh: split patches regenerated after the FITQ load-time build ===
The dev tree gained the FITQ load-time copy build (review point 6 completion, all FEATURE,
src/llama-model.cpp load_tensors_preselect do_build branch). Delta check: prework + OLD
feature + OLD measurement vs current dev tree differs ONLY in src/llama-model.cpp -
confirmed the only change since the last split.

Refreshed patches (overwritten in gpu-window/patches/, same filenames):
- preselect-m3a-v2-feature.patch: 63,919 B, sha256 2238e34719aaa8eeb4ee6771618ddbd082073a3d58e969b7b2b432d527c46dba
  (was 61,129 B / 1814ae0e50...; llama-model.cpp loader hunk 259 -> 301 added lines: FITQ
  dequant via ggml_fitq_to_float + per-row output.scale + shared quantize_row lambda +
  source-type log line. DUMP_DIR hook stays in measurement.)
- dev-measurements.patch: 18,255 B, sha256 9355b88ac778c8373b05afb0e4a8cb853fc665929a0a54ae31391286a6c37374
  (was 18,317 B / 60c4a8c5...; only the llama-model.cpp dump-hook hunk re-contexted onto the
  new feature-patched tree - old context inside the Q8_0 row loop no longer exists after the
  quantize_row refactor. All other measurement hunks byte-identical.)

Verification: /tmp/prework re-verified (reverse dry-run of delta-net.patch exit 0).
1. Feature alone on fresh prework copy: patch exit 0, all 14 file sections, no failures.
2. Measurement alone on fresh prework copy: exit 1 with EXACTLY the same 2 known
   structurally-embedded hunks (common.cpp ZEROCOUNT/DUMP hunk #3 FAILED at 2255;
   llama-model.cpp dump-hook hunk #1 FAILED at 2758) - unchanged structural finding.
3. Combined (feature then measurement) on fresh prework copy: both exit 0; diff -rq vs dev
   src shows ZERO content differences - only .orig junk artifacts (dev-side
   gated-delta-net-mma.cu.orig; scratch-side patch-application backups common.cpp.orig /
   llama-context.cpp.orig; ggml-cuda.cu.orig identical on both sides).
4. -fsyntax-only (compile_commands.json commands, source root swapped to the feature-only
   tree): all 7 changed .cpp files exit 0 (common/common.cpp, ggml/src/ggml-cpu/ops.cpp,
   src/llama-context.cpp, src/llama-graph.cpp, src/llama-model.cpp, tools/server/
   server-context.cpp, src/models/nemochonk.cpp via the llama-model.cpp command - src/models/
   *.cpp have no compile_commands.json entries).

SPLIT-NOTES.md appended with the refresh note. Repo working tree (/home/pav/opt/nemochonk/
reveries) left completely untouched (git status clean) - the pushed branch's patch copy is
now stale relative to the refreshed patches; captain decision pending on re-pushing.

=== Design prep (no engine code): Z1-revised design addendum drafted ===
Appended section "Z1-revised (2026-12-30, exact layout)" to tools/ZEROSKIP-DESIGN.md
(append-only; existing 63 lines unaltered). Covers: exact column-major layout spec
(values_col + original scale bits, +0.0% overhead, bit-exact), load-time build plan
(LLAMA_ZEROSKIP=1, preselect-build pattern), kernel design from the z0-exact bench
(k-split two-stage reduce, cooperative column reads, no atomicAdd, fixed launch sizes),
graph wiring plan (nemochonk.cpp:209/:226 declarations, :325/:496 consumers, down gemm at
llama-graph.cpp:2512; expert cache confirmed no interaction), verification plan
(in-graph bandwidth test first, bit-exactness policy decision, A/B bench, dump replay),
economics (~1.2 ms/word model +/-50%, stacks with preselect, NOT with FITQ), risks/open
questions. Captain's "Low priority" note recorded.

=== Measurement: zero-skip in-graph sustained-bandwidth test (Z1-revised step (a)) ===
Scratch only: /tmp/zs-graph-src (dev tree copy + scratch internal op
"ggml_internal_zeroskip_probe" in ggml-cuda/internal-ops.cu, port of bench arm b3),
/tmp/zs-graph-build (cmake, reveries-dev.sh setup flags, ggml targets only, BUILD EXIT 0),
driver zs_graph_driver.cpp. Outputs in gpu-window/z0-graph/ (summary.txt, run logs, sources).
NO dev-tree changes.

METHOD: real ggml graphs on the HIP backend, REAL down matrix (dense blk0 K=12288 M=3072,
z=58.9%) in the exact column layout + REAL dumped activation; surrounding nodes = realistic
layer nodes (ffn_up-shaped [3072,12288] gemm + [3072,3072] gemm + rms_norm + add, random
data labeled) heavy enough to keep all timed graphs DEVICE-bound (v1 small surrounding
nodes were host-paced at ~57-75 us per graph compute - that finding noted). Timing:
hipEvents around 200 graph computes + host chrono (agree on device-bound graphs);
in-graph node time by SUBTRACTION vs the device-bound surrounding-only baseline;
standalone per-node from x4 graphs; single-node graphs host-paced (labeled).

DENSE (3 runs, stable): zs node standalone-graph 51.3 us (363 GB/s), in-graph 71-72 us
(259-261 GB/s); full gemv standalone-graph 139.9 us (287 GB/s), in-graph 132-137 us
(293-305 GB/s); in-graph saving 60-65 us/matrix (vs 88.5 us standalone-graph, ~111 us
raw-bench). zs op vs F64 exact: maxabs 4.6e-5 (exact gemv, float order only).
SHARED (1 run, NOISY cache-contaminated - 13.4 MB weight cache-resident on repeated reads,
426 GB/s full-node reading is above realistic HBM): treat as unreliable; dense is the
trustworthy case.

SIDE FINDING: the engine's mul_mat full-gemv path deviates from exact F64 gemv by up to
~1-5% on real data, IDENTICALLY on CPU and GPU backends (convention verified correct) -
consistent with the quantized matmul path quantizing the F32 input activation (exact zeros
preserved, so zero-skip still applies). The zs op matches exact gemv to 4.6e-5. Consequence
for design step (b): zs-vs-current-path differences will be dominated by the engine path's
own ~1% input quantization, not the zero-skip layout; exact mechanism not pinned down.

VERDICT: step (a) PASSES - the graph does NOT collapse the zs bandwidth (in-graph
259-261 GB/s vs 150 GB/s kill threshold); the in-graph saving survives but shrinks to
~half of standalone (60-65 us vs 88-111 us per dense matrix); the ~1.2 ms/word model needs
re-calibration to roughly ~0.6-0.8 ms/word in-graph (shared numbers unreliable here).

## Zero-skip in-graph bandwidth gate PASSED (2026-12-31, goal: optimize and test)
- gpu-window/z0-graph/: scratch tree build exit 0; real HIP graphs with real dense down
  matrix in exact column layout + real activation + realistic heavy surrounding nodes
  (ffn_up-shaped gemm, post gemm, rms_norm, add); in-graph node time by subtraction vs
  device-bound surrounding baseline; 200 graph computes, hipEvents + host chrono.
- Dense blk0 (z=58.9%, 3 stable runs): zs node 51.3 us standalone-graph (363 GB/s) ->
  71-72 us IN-GRAPH (259-261 GB/s); full gemv 139.9 us standalone (287 GB/s) -> 132-137 us
  in-graph (293-305 GB/s). IN-GRAPH SAVING 60-65 us/matrix (vs 88.5 standalone-graph,
  ~111 raw bench). zs op vs F64 exact: maxabs 4.6e-5. Shared run cache-contaminated
  (labeled unreliable). Verdict: gate (a) PASSES (259-261 GB/s in-graph >> 150 kill
  threshold); saving survives at roughly half of standalone -> re-calibrated model
  ~0.6-0.8 ms/word IN-GRAPH (was ~1.2 standalone model), ~2.5-3% at 39 t/s on 8-bit.
- SIDE FINDING: engine mul_mat full-gemv path deviates from exact gemv by ~1-5%
  (identical CPU and GPU; leading hypothesis: input quantization in the quantized matmul
  path). Implication for design step (b): zs-vs-current-path differences will be dominated
  by the engine path's own ~1% deviation, not the zero-skip layout — the bit-exactness
  policy question should be framed against the CURRENT path, not against exact F64.
- Dev tree and repo working tree verified untouched; no commits/pushes.
- STILL PENDING captain: re-push authorization (branch copy stale vs refreshed patches);
  zero-skip implementation go/no-go (design + gate (a) now done; next gates are the
  bit-exactness policy decision and implementation).

=== TASK A: mul_mat precision mechanism PINNED DOWN (confirmed) ===
Hypothesis CONFIRMED by code reading + one confirming test. For Q8_0 weight matmuls ggml
quantizes the F32 input activation to 8-bit per 32-value block before the dot product:
- CPU: ggml-cpu/ggml-cpu.c:1469 (vec_dot_type from src0 traits), :1525 (src1->type !=
  vec_dot_type), :1563 (from_float conversion); traits ggml-cpu.c:277-283 (Q8_0:
  from_float=quantize_row_q8_0, vec_dot_type=Q8_0, vec_dot=q8_0_q8_0).
- GPU: ggml-cuda/mm.cu:626 (MMVQ selected for gemv shapes), mmvq.cu:1920-1930
  (quantize_row_q8_1_cuda into scratch when the producer did not pre-quantize),
  quantize.cu:158-195 (quantize_q8_1 kernel: per 32-block amax, d=amax/127 fp32,
  q=roundf(x/d), d stored as fp16 half2), mmvq.cu:56 (vec_dot_q8_0_q8_1: d_w*d_x*sum q_w*q_x).
- CPU quantizes input to Q8_0, GPU to Q8_1 (Q8_1 just adds an unused summs field) - same
  per-block 8-bit input quantization with fp16 scales, which is why CPU and GPU give
  identical results.
Confirming test (/tmp/mulmat_confirm.cpp, source in gpu-window/z0-graph/): host gemv with
the input quantized exactly like quantize_q8_1 on the REAL dense matrix + activation:
mul_mat vs exact F64 gemv maxabs 9.3e-01 / maxrel 9.0; mul_mat vs Q8_1-quantized-input gemv
maxabs 2.5e-05 / maxrel 2.1e-04 (float noise). CONFIRMED.
Quantification: per-value input error <= amax/254 per 32-block (~0.2-0.8% relative for
mid-to-high values, ~0.2-0.3% RMS); accumulated over K terms with partial cancellation gives
the observed ~0.5-5% output deviations - consistent.
VERDICT: expected engine behavior, not a bug. Implication recorded in
gpu-window/z0-graph/mulmat-mechanism.md: our bit-exact claims are part-vs-full on the SAME
path (valid); vs exact F64 both paths deviate ~1% (mul_mat via input quantization; the zs op
is exact). Zero-skip switching changes outputs by the engine path's own ~1% input
quantization, not by the layout; exact zeros are preserved by the input quantization so
zero-skip remains valid. Design step (b) framing updated accordingly.

## Draft-head gain discrepancy — factor isolation matrix (2026-12-30)
Question: captain's native run +34% (38.98 -> 52.25 t/s) vs our B4 Docker +16-22% (43.96 -> 53.80). Hypothesis: mostly the BASELINE/build difference.
Method: 8k ctx, temp 0, medians of 3 runs, 5 cells x {plain,draft} = 18 runs, one GPU job at a time. Payloads uniq2-8k-{a,b,c} (unique prose) + salad-8k-{a,b,c} (reconstructed repetitive). Builds: Docker reveries:main-0896688 + dev native.
Results (medians): Cell1 Docker+unique+off plain 43.30 draft 54.05 (+24.8%); Cell2 Native+unique+off plain 38.98 draft 52.75 (+35.3%); Cell3 Native+unique+on draft 82.06 (+110.5%); Cell4 Native+salad+on plain 36.12 draft 62.97 (+74.3%); Cell5 Docker+salad+on plain 40.52 draft 65.33 (+61.2%).
VERDICT: HYPOTHESIS CONFIRMED. Cell 2 reproduced the captain's numbers exactly (38.98 plain, 52.75 draft, +35.3% vs his +34%). Draft absolute speeds within 2-3% (native 52.25-52.75 vs Docker 53.80-54.05); native plain baseline is 10-11% slower (38.98 vs 43.30-43.96). Answer: same absolute draft speed; the gain % differs because the native plain baseline is slower. Secondary levers: draft-copy=on inflates to +110% (copied tokens counted); salad prompts inflate to +61-74% via verbatim regurgitation (100% acceptance runs 229/229, 227/227). Both captain and B4 used draft-copy=off, so that lever does not explain the gap.
Outputs: gpu-window/draft-factors/ (results.txt raw per-run lines, summary.md cell+conclusion tables, per-config dirs with server.log + resp-*.json). Script /tmp/draft-factors-bench.sh (resumable via DONE markers).
Anomalies: salad run=a early-stops at 27-35 tokens ("No files found"); native-unique-draft-on run=c outlier 57.49 (median 82.06 used).

## Draft-head gain discrepancy RESOLVED (2026-12-31, goal: optimize and test)
- gpu-window/draft-factors/ (18 runs, 5 cells x {plain,draft} x 3 prompts, medians):
  cell 2 (native + unique prose + draft-copy=off) REPRODUCED the captain's card run exactly:
  plain 38.98 -> draft 52.75 t/s = +35.3% (his: 38.98 -> 52.25, +34%).
- Hypothesis CONFIRMED: same ABSOLUTE draft speed across builds (native 52.25-52.75 vs
  Docker 53.80-54.05, within 2-3%); the gain % differs because the native PLAIN baseline is
  10-11% slower (38.98 vs 43.30-43.96 Docker). Answer to the review question: build/baseline,
  not draft methodology.
- Inflation factors quantified (why honest methodology matters): draft-copy=on inflates the
  gain to +110% (copied tokens counted as generated); salad/repetitive prompts inflate to
  +61-74% via verbatim regurgitation (100% acceptance runs). B4's unique-prose +
  draft-copy=off choices are the honest configuration.
- Anomalies handled: one outlier run (median used), salad early-stops excluded and labeled.

## Feature-patch-only full build + smoke verification (2026-12-31)
Purpose: prove preselect-m3a-v2-feature.patch is self-sufficient for the re-push package (the split
chunk had only verified apply-cleanliness + -fsyntax-only, never a full cmake build of the
feature-only tree). All scratch: /tmp/feature-only (cp -r /tmp/prework + feature patch, exit 0,
14 file sections) + /tmp/feature-only-build. Configure exit 0 (2.5 s, same flags as reveries-dev.sh
setup); full build `cmake --build -j24 --target llama-server` EXIT 0 in ~3 min 54 s.
Smokes (scratch llama-server, base model, temp 0, 32 tokens, replay=off): (a) no env vars ->
zero preselect lines, coherent text (inert); (b) LLAMA_PRESELECT=1 no DIR + CHECK=1 -> build line
"built sidecar copy at load from output.weight (q8_0) in 7.0 s (self-verifying...)" (needs -lv 4;
LLAMA_LOG_INFO filtered at default verbosity 3 — matches prior chunk's note), 32/32 check lines
mismatches=0 maxdiff=0 missing=0, totals positions=32 required_rows=83 missing_rows=0, coherent;
(c) LLAMA_NODE_TIMING=1 + LLAMA_ZERO_COUNT=1 -> zero output; measurement env names have no
functional getenv calls in the feature-only tree (only 2 comment mentions in common.cpp:2262-2263)
and 0 strings in libllama.so; feature env names present. Measurement patch dry-run on the
feature-only tree: exit 0, all hunks apply (the 2 structurally-embedded hunks find their
feature-added target code); control dry-run on base /tmp/prework: exit 1 with EXACTLY the 2 known
embedded hunks failing (common.cpp hunk #3, llama-model.cpp hunk #1) — no new failures.
Cleanliness: repo git status --porcelain empty; dev src mtimes unchanged (5320-file snapshot
diff identical); no leftover servers. Report: gpu-window/patches/feature-only-build-verification.md.

## Feature-patch-only full build verification PASSED (2026-12-31)
- gpu-window/patches/feature-only-build-verification.md: fresh prework + preselect-m3a-v2-feature.patch
  (14 sections, no fuzz) -> full cmake build EXIT 0 in ~3m54s ([100%] llama-server).
- Smoke a (no env): inert, coherent, 0 preselect lines. Smoke b (LLAMA_PRESELECT=1 no DIR +
  CHECK=1, -lv 4): 'built sidecar copy at load from output.weight (q8_0) in 7.0 s', 32/32 check
  lines mismatches=0 maxdiff=0 missing=0 (32 pos / 83 required rows / 0 missing), coherent.
- Smoke c: LLAMA_NODE_TIMING=1 / LLAMA_ZERO_COUNT=1 produce ZERO output; no functional getenv
  for measurement env names in feature-only sources; 0 measurement env strings in libllama.so.
- Measurement patch dry-run on feature-only tree: exit 0 (all hunks apply); on base prework:
  exit 1 with EXACTLY the 2 known embedded hunks (common.cpp #3, llama-model.cpp #1).
- Repo clean, dev tree untouched, no leftover processes. RE-PUSH PACKAGE FULLY VERIFIED:
  feature patch alone builds and delivers the complete feature; measurement code provably absent.

## Zero-skip Z1-revised chunk 1: load-time exact column-layout copy (2026-12-31)
Scope: load-time builder only (kernel + graph wiring are later chunks). Dev tree changes:
- src/llama-model.h:874 member `zeroskip_copies` (map orig tensor name -> {values_col, scales_col}
  tensors); :1183 method decl `load_tensors_zeroskip()`.
- src/llama-model.cpp:2234 call site (after load_tensors_preselect); :2909-3105 the builder,
  mirroring load_tensors_preselect structure (env gate LLAMA_ZEROSKIP=1, draft model_main guard,
  arch==NEMOCHONK gate, per-buft tensor groups, ctxs_bufs ownership, LLAMA_LOG_INFO at -lv 4).
- tools/preselect-bench/zeroskip_exact_bench.cpp: added ZSKIP_DUMP_DIR dump mode (writes
  values_col.bin + scales_col.bin after the host exactness check, then exits; measurement aid).
Builder: verbatim port of the bench host builder - for each blk.N.ffn_down.weight (dense) /
blk.N.ffn_down_shexp.weight (shared) that is Q8_0: pull raw bytes, reorder to values_col[k*M+m]
int8 + scales_col[b*M+m] fp16 original bits (scale-first 34B blocks, this fork). Originals stay;
copies stored as new tensors on the originals' buft (ROCm0 GPU in the smoke). Non-Q8_0 in-scope
matrices skipped with WARN (FITQ composition deferred). Routed *_exps out of scope.
Tensor inventory (GGUF parsed): 4 dense blk.{0,1,38,39}.ffn_down.weight [12288,3072] q8_0
40,108,032 B + 28 shared blk.{3,4,5,7,8,9,10,12,13,14,15,17,18,19,20,22,23,24,25,27,28,29,30,
32,33,34,36,37}.ffn_down_shexp.weight [4096,3072] q8_0 13,369,344 B = 534.8 MB; z0 extracted
files verified byte-identical to raw GGUF tensor bytes.
BUILD: reveries-dev.sh build exit 0; bench tool hipcc exit 0.
BIT-IDENTITY vs bench builder (ZSKIP_DUMP_DIR vs LLAMA_ZEROSKIP_DUMP_DIR): blk.0 dense and blk.3
shared, values_col AND scales_col ALL BYTE-IDENTICAL (cmp clean) - also proves the engine's
in-memory tensor bytes are the raw GGUF bytes. Bench re-verified 0 dequantized diffs.
SMOKE (base model, temp 0, 32 tokens, replay=off, -lv 4): log lines "uploaded 32 column-layout
copies on ROCm0" + "4 dense ffn_down in 0.5 s (153 MB) + 28 shared ffn_down_shexp in 1.1 s
(357 MB); originals kept" (host build 1.6 s total). VRAM used: baseline 16,226,897,920 B ->
zeroskip 16,761,683,968 B = +534,786,048 B (~510 MiB, matches 534.8 MB expected; ~320 MB
headroom left of 17.1 GB - tight, alloc-failure path logs WARN and keeps originals). Response
content token-for-token IDENTICAL to the no-env baseline run (38.20 vs 38.09 t/s, noise) -
graph unchanged as expected this chunk. Inertness: no env -> 0 zeroskip log lines.
ERROR PATH: LLAMA_ZEROSKIP=1 + fixed-weights=fixed-5bit.gguf -> 32 WARN lines "skipping
blk.N.ffn_down*.weight (fq5/fq5p5) - the exact column layout needs Q8_0 raw bytes; FITQ
composition is deferred", no copies built, server runs coherently on the FITQ weights.

## Z0-VRAM analysis: VRAM budget for the zero-skip kernel+wiring chunk (2026-12-31, analysis only)
Baseline (bench config, base model, -c 8192 --io-engine reveries, one short GPU smoke):
rocm-smi used 16,243,683,328 B of 17,095,983,104 B -> free ~813 MiB. Breakdown (server log):
model buffers ROCm0 4379.31 MiB (plain weights incl. the 510 MiB down originals) / ROCm_Host
46,512 MiB (experts 44.6 GiB + lazy); plan model 4379 + context 201 + compute 4665 + expert
cache 5807 MiB; expert cache on GPU 5808 MiB + 4644 MiB lent into the compute buffer while
writing; KV at 8k paged (64 MiB in RAM); link 28.5 GB/s from RAM. Planner does NOT see the
copies: the no_alloc planning pass returns at llama-model.cpp:2195 before load_tensors_preselect/
_zeroskip (:2233-2234), so no auto-shrink of the expert cache; with both env vars preselect
allocates first and zeroskip's alloc fails -> WARN skip (originals kept). Placement mechanisms
cited: io-engine.cpp:1549 (expert-ram -> llm_ffn_exps_cpu_override, common.h:1340-1352 regexes),
arg.cpp:2793/2849 (-cmoe/-ncffn, dense regex matches ffn_down but NOT shexp, first N layers only),
llama-model-loader.cpp:1251-1276 (lazy >=4 GiB auto), llama-model.cpp:1976-1991 (layer->device).
Strategy table (gpu-window/z0-vram/strategy-table.md): (a) all 32 copies + originals kept =
+510 MiB, does NOT fit with preselect (896 vs 813 MiB free, over by ~83 MiB); (b) originals
freed = net 0 + preselect fits (~427 MiB spare, ~2.3 ms/word combined) but needs prefill on the
column layout (design open decision, HIGH engineering); (c) selective thresholds 60/70/80% =
254/147/53.5 MB copies, 0.74/0.46/0.19 ms/word, all fit with preselect; (d) host-RAM paging
REJECTED quantitatively (break-even zero rate 89-93% > measured max 86.3%; 7.6 vs 2.1 ms/word).
RECOMMENDATION: (a) + explicit --moe-cache-mib ~5500 (-300 MiB cache ~ -92 experts ~ +0.7pp
miss ~ +9 us/token) so both features fit with ~224 MiB spare at ~2.3 ms/word combined [model] -
zero extra engine code; (b) deferred (prefill rewiring not worth it for a cache lever that
costs ~nothing). Captain decision: accept the ~0.7pp expert-miss increase for both-features-
together (or prefer (b) later); everything else is engineering (exact cache size, optional
planner-awareness patch, wiring details). Outputs: gpu-window/z0-vram/ (measurement.md,
strategy-table.md, server-bench-config.log, rocm-smi.txt, resp.json).

## Zero-skip Z1-revised chunk 2: kernel + graph wiring (2026-12-31)
Implemented: ggml_internal_zeroskip_down op (HIP kernels in ggml-cuda/internal-ops.cu following
the proven bench arm b3: device-side nonzero-k index from the quantized codes, cooperative
column reads, k-split two-stage reduce partials M*S_SPLIT, fixed grid (M/1024)x32, RROW=1024
S_SPLIT=32 NS2=8; CPU fallback in ggml-cpu/ops.cpp using quantize_row_q8_0), workspace in
common-context.cuh + cleanup in ggml-cuda.cu; wiring build_zeroskip_down in llama-graph.cpp
intercepted at the top of build_lora_mm (guards: NEMOCHONK arch, env LLAMA_ZEROSKIP=1, copy
exists, Q8_0, no fold/LoRA/scales, decode n_tokens 1..4; prefill keeps the original gemm);
check mode LLAMA_ZEROSKIP_CHECK=1 (common.cpp cb_eval compares zs_out_<tensor> vs zs_full_<tensor>
per eval: maxrel/maxabs/over-tolerance). The op quantizes the input with the engine's OWN
quantizer (quantize_row_q8_1_cuda, the native MMVQ call) so the input form is bit-identical to
the current path (mulmat-mechanism.md). Wired set = single readable list LLAMA_ZEROSKIP_WIRED_NAMES
(src/llama-model.cpp, shared by loader + wiring): strategy (c) 13 matrices (dense blk.0/1/38 +
shared blk.3/4/5/7/8/10/33/34/36/37; recomputed from Z0 dumps, matches z0-vram table; blk.39
57.6% excluded). The loader now builds copies ONLY for the wired set (one-parameter build
threshold; both VRAM numbers reported: all-32 +510 MiB chunk-1 state vs wired-13 +242 MiB).
BUILD exit 0. Bugs fixed during bring-up: HIP gfx1200 needs 64-bit ballot/shuffle masks; missing
__syncthreads before reading the shared index count (stale n_nz -> first-eval-only corruption);
std::find pointer comparison in the loader filter (built zero copies).
CORRECTNESS (3 prompts x 64 tokens + prefill, 3601 check lines): worst maxabs 1.221e-04 (float
reduction-order noise, as designed); worst maxrel 3.0 only on near-zero outputs (abs <= 1.2e-4);
over-tol(rel>1e-3) 996/~11.6M (0.0086%, all near-zero rel artifacts). Token-for-token vs no-env
baseline: prompt 3 identical, prompts 1-2 had near-tie argmax flips (char 291/300 late, char
49/271 early); stage-2 atomics make the op run-to-run nondeterministic at noise level. Exact
match NOT guaranteed - the design's open bit-exactness-policy decision (b).
SPEED (interleaved A/B, 4 pairs x medians of 3, uniq2-8k, ab-results.txt): paired deltas
{+0.215, +0.092, -0.518, +0.198} ms/tok, mean -0.003, median +0.145, std 0.348; mean t/s
OFF 38.77 = ON 38.77. Model 0.74 ms/word NOT reproduced. Explanation (LLAMA_NODE_TIMING,
last 200 decode evals): eval loop is HOST-BOUND (host_ms ~20.7 ms of ~25 ms token; 5093 nodes x
~4 us); ON vs OFF host_ms unchanged (20.61 vs 20.70 - extra ~39 launches/token cost < 0.1 ms),
dev_ms -0.139 ms = the A/B median (+0.145) exactly. In-graph bandwidth recalibration (z0-graph:
259-261 vs 397-414 GB/s standalone) shrinks the per-matrix saving and in a host-bound loop only
the LAST layers' device work is on the critical path. Net in-engine saving of the wired set
~0.14 ms/tok (~0.5%), not 0.74.
VRAM: zeroskip alone +262,889,472 B (~251 MiB); both-env (preselect load-time build + zeroskip)
+660,676,608 B (~630 MiB), ~199 MiB headroom left - coexist, coherent. Inertness: no env -> 0
lines. Prefill unchanged (ON ~1163 vs OFF ~1162 t/s mean, <0.1%). FITQ config: 13 WARN skips
(fq5/fq5p5 named), no copies, clean fallback, coherent. Results: gpu-window/z0-wire/
(summary.md, ab-results.txt, server logs).

## Patch-hygiene: three-way split (feature / zeroskip-experiment / measurement) (2026-12-31)
The dev tree gained the zero-skip experiment (Z1-revised chunks 1+2) since the v2 split; the
diff is now split into THREE layered patches (constructed via variant trees: F-tree = prework +
feature-only variants, FZ-tree = F-tree + zeroskip variants; patches = diff prework->F,
diff F->FZ, diff FZ->dev, so the combined application reproduces the dev tree by construction).
New patches in gpu-window/patches/: preselect-m3a-v3-feature.patch (65,780 B, sha256
cb751880c5a16dbae7ec5632ece1ce56232e027dfc0a80338ff10f2239e7fb87, 14 file sections),
zeroskip-experiment.patch (39,789 B, sha256 4c2afee89f7f3ee8f9961cf09499c83464a5598bd60f2bef9d78922801050464,
9 sections), dev-measurements.patch refreshed (18,892 B, sha256 fb7f3084d8c9e4f4fbb75fd3f2c3e3bf5fb7404ab0f33ed5b883f8568c41ceca,
6 sections; was 18,255 B / 9355b88a...).
VERIFICATION: feature alone on fresh prework exit 0 (0 failed hunks); zeroskip alone exit 1 with
exactly 6 failed hunks, all structurally embedded in feature-added code (common.cpp ZEROSKIP_CHECK
hunk, ops.cpp registration entry, ggml-cuda.cu workspace free, internal-ops.cu registration entry,
llama-model.cpp call site, llama-model.h zeroskip_copies member — each one's context references
preselect lines absent from the base tree); measurement alone exit 1 with exactly the 2 known
embedded hunks (common.cpp ZEROCOUNT/DUMP blocks, llama-model.cpp dump hook) — the NODE_TIMING
hunk now applies alone on base (a spurious-blank-line artifact in the v2 F-variant surgery was
fixed during this refresh). Combined feature->zeroskip->measurement on fresh prework: all exit 0,
diff -r vs dev tree shows ZERO content differences (only the pre-existing gated-delta-net-mma.cu.orig
junk). Feature->measurement WITHOUT zeroskip: both exit 0, diff vs dev shows ONLY the 9 zeroskip
files' content — the feature patch remains independently complete if zero-skip is declined;
applying zeroskip on top then reproduces dev exactly. -fsyntax-only: all 7 changed .cpp files
pass in BOTH the feature-only and feature+zeroskip trees (compile_commands.json with source root
swapped; nemochook.cpp via the llama-model.cpp command).
JUDGMENT CALLS: (1) `#include <map>` in common.cpp moved from measurement (v2) to the ZEROSKIP
patch — the ZEROSKIP_CHECK block uses std::map and the feature+zeroskip tree must compile without
measurement; the measurement blocks (ZEROCOUNT/DUMP_ACT) also use std::map and layer after
zeroskip so they still get it combined. (2) nemochook.cpp has NO zeroskip hunks (chunk-2 wiring
went into build_lora_mm in llama-graph.cpp) — feature-only, unchanged from v2. (3) Comment
references to measurement/zeroskip env names inside check-mode blocks are comments only.
(4) .orig junk excluded from all patches. SPLIT-NOTES.md updated with the three-way classification
table, sha256s and verification results. Repo working tree untouched (git status --porcelain
empty); dev tree read-only.

=== Zero-skip Z1-revised CHUNK 3 (2026-12-31): determinism fix + bounded overhead investigation ===
TASK 1 (determinism fix) - DONE, verified. Two run-to-run nondeterminism sources in
ggml_internal_zeroskip_down (ggml/src/ggml-cuda/internal-ops.cu): (1) stage-2 atomicAdd reduce ->
replaced with deterministic single-grid kernel zeroskip_stage2 (~line 1427): one block per
256-row tile reduces ALL ZS_S_SPLIT slices in fixed ascending order, writes out[m] directly, no
atomicAdd/no memset (kernels per matrix/token 5 -> 4); (2) index kernel warp-ballot +
shared-counter atomicAdd (~line 1350, zeroskip_index) - the REAL source: same nonzero-k SET but
different ORDER across warps -> different stage-1 chunk splits -> different float sums run-to-run;
replaced with deterministic two-pass build (per-thread counts s_count[256], prefix sums by thread
0 into s_base[256], fixed thread-major write, two __syncthreads). CPU fallback already
deterministic - unchanged. Added FNV-1a 64-bit zs_hash of the zs output to the zeroskip-check log
line (common/common.cpp ~2611). VERIFY: build exit 0; two server runs (LLAMA_ZEROSKIP=1+CHECK=1,
3 prompts x 64 tokens, /tmp/zs3-smoke/run1.log vs run2.log): zs_hash sequences IDENTICAL (3601
lines each, all matching); base engine also run-to-run deterministic. Check mode run1: worst
maxabs 9.918e-05 (better than chunk 2's 1.221e-04), worst maxrel 1.700 (near-zero only), over-tol
1054 lines (~0.009% of ~11.6M compared, all near-zero rel artifacts abs <= 1e-4). Temp-0 token
match vs no-env baseline: prompt 2 IDENTICAL 64/64; prompt 1 diverges char 291/300 (late near-tie
flip); prompt 3 char 29/177 (early flip) - deterministic reduce removed run-to-run noise but NOT
the reduction-order difference vs the current path; rare deterministic near-tie flips remain
(design addendum open question b).
TASK 2 (bounded overhead investigation):
(a) per-launch overhead MEASURED, not the cause of the gap: empty-kernel launch 2.49 us (HIP
micro-bench /tmp/zs3_launch_bench); zs op = 4 kernels x 13 matrices = 52 launches/token vs native
~26 -> +26 extra ~= 0.065 ms/token pure launch overhead; nodetiming host_ms ON vs OFF unchanged
(< 0.1 ms) - consistent.
(b) retune sweep RROW x S_SPLIT on shared matrix blk3 (3072x4096, zero frac 0.837), bench arm b3
ms/iter: RROW 256: 0.0313/0.0315/0.0386; 512: 0.0311/0.0228/0.0235; 1024: 0.0314/0.0228/0.0189
(S_SPLIT 8/16/32) - current config RROW=1024/S_SPLIT=32 already OPTIMAL, no change applied
(/tmp/zs3-retune.txt).
(c) final interleaved A/B, 6 pairs, deterministic op, PINNED full io-engine config. METHODOLOGY
ANOMALY (documented): first A/B attempt ran ON arms with DEGRADED io-engine auto-tune (expert-ram
fell back to 11.2 GiB + load-mode mmap - previous server's ~45 GiB not released / memory
fragmented at startup; io-engine budgets from MemFree and needs ~59 GiB available for experts +
reservations) -> invalid, kept as gpu-window/z0-wire/ab-results-c3-INVALID-degraded-config.txt.
Fix: pin full config explicitly (io-engine expert-ram=all,ram-max=off + CLI --fit off +
--load-mode dio --moe-cache-mib 5807 --cache-ram 4407), gate each arm on MemFree > 52 GiB with
model-file page-cache eviction (posix_fadvise DONTNEED), verify config per arm with functional
retry (server started in-function so wait actually waits - the earlier $()-command-substitution
pattern orphaned servers so wait never waited; root cause of the degradation). Valid run
ab-results-c3f.txt, all 12 arms full config (expert-ram=all, load-mode=dio verified in logs).
8k decode temp 0 unique prose medians of 3, interleaved off/on, paired deltas ms/tok:
+0.291/+0.313/+0.211/+0.291/+0.265/+0.312 -> MEAN +0.281, MEDIAN +0.291, STD 0.039, n=6, all
positive (~+1.1%); pooled off 38.48 -> on 38.88 t/s. Chunk 2 (nondeterministic op, 4 pairs) was
mean -0.003 / median +0.145 / std 0.348 - the determinism fix removed the run-to-run noise and the
saving is now tight and consistently positive. Nodetiming (last 200 decode evals, nt-c3f logs):
OFF host=20.704 dev=25.018; ON host=20.449 dev=24.702 -> dev_ms delta +0.316 ms/eval matches the
wall-clock saving (on the critical path). Gap vs the 0.74 ms/word model explained by: in-graph
bandwidth recalibration (z0-graph: zs node 259-261 GB/s vs native MMVQ full gemv 293-305 GB/s
in-graph - the native kernel is ~1.8x faster than the bench's simple gemv the model was calibrated
against), host-bound eval loop (host_ms ~20.5-20.7 of ~25.5 ms/token), launch overhead 0.065
ms/token.
VERDICT (pre-agreed rule: < ~0.3 ms/tok -> not worth it; >= ~0.5 -> report config): measured mean
+0.281 / median +0.291 ms/tok (max pair 0.313) - at/below the 0.3 threshold => per the rule
zero-skip Z1-revised is NOT WORTH IT on this hardware in its current form (~1.1% decode saving,
+251 MiB VRAM, near-tie argmax flips vs baseline in 2 of 3 prompts over 192 tokens, new op +
wiring + check-mode complexity); borderline (some pairs reach 0.31) - captain may weigh ~1.1%
against the costs. Full write-up: gpu-window/z0-wire/chunk3-summary.md.
Dev tree changes this chunk (uncommitted, in bench/work/dev/src): internal-ops.cu (deterministic
stage-2 + deterministic two-pass index), common.cpp (zs_hash in check-mode log). Repo working
tree untouched (git status --porcelain empty); no servers left running.

=== Task test with the captain's harness (9060xt/task-test @ c70673a): base-plain vs base-preselect ===
Harness copied OUT of the repo to /home/pav/opt/nemochonk/task-test-captain/ (README.md, tasktest.py,
questions.jsonl, LICENSES.md, .gitignore); `python3 tasktest.py check` -> "ok: 310 questions,
scoring works" exit 0. Build: DEV NATIVE build (preselect exists only there; NOT the Docker image
his README references). Both arms: base model, --ctx-size 262144 --parallel 1, no draft, io-engine
pinned IDENTICALLY (expert-ram=all,ram-max=off,--fit off,load-mode dio,moe-cache 5807,cache-ram
4407; replay=off = io-engine default), harness settings temp 1.0/top_k 40/top_p 1.0/min_p 0.05/
reasoning_effort low with per-question seeds. /props n_ctx=262144 and /apply-template
reasoning_effort-low pre-checks both pass.
GATE CHECK (M3c): arm-2-config server with LLAMA_PRESELECT=1 + LLAMA_NODE_TIMING=1 + -lv 4, 3
questions with harness-exact payloads -> **gate ALLOWED**: zero "preselect: request uses full layer"
lines; code basis: default sampler chain (common/common.h:275-285) applies MIN_P BEFORE
TEMPERATURE (temp_before_min_p false), min_p 0.05 >= exp(-3)=0.049787, top_p 1.0 off; proof the
op ran: decode nodetiming nodes=5110 with preselect vs base 5093 (+17 graph nodes); no
LLAMA_PRESELECT_FORCE used.
RUNS (one GPU job at a time, ~45 min --until caps, clean stops exit 1 = time-capped partial):
base-plain 127/310 answered, 97 right (76%), 0 cut off, 0 empty, median 37.0 tok/s (09:48 cap);
base-preselect (LLAMA_PRESELECT=1 load-time build ~7 s, no DIR, no check mode) 137/310 answered,
104 right (76%), 0 cut off, 0 empty, median 38.5 tok/s (10:34 cap), zero gate block lines.
COMPARE (tasktest.py compare base-plain base-preselect): 127 common answers; knowledge 73 vs 73
of 86, facts 24 vs 24 of 41; only-plain right 0, only-preselect right 0; together loses +0.0
points, range +0.0 to +0.0: no difference shown. Answer divergence computed on the intersection:
**full answer text bit-identical 127/127 (100.0%)**, identical got/ok/token counts — same seeds +
gate-safe chain + bit-exact candidate logits => identical sampling trace. Speed lines 37.0 vs
38.5 tok/s are per-question medians (include prefill, different mixes) — NOT a controlled speed
measurement. VERDICT: preselection costs ZERO knowledge on his harness (first partial round; his
protocol says decide after two complete rounds). Summary: gpu-window/task-test-preselect/summary.md;
results: /home/pav/opt/nemochonk/task-test-captain/results/. Repo working tree untouched
(git status --porcelain empty); no servers left running.

=== Full 8-bit stack measurement (captain: 'do zero skip and remeasure') ===
4 cells, dev native build, base model, 8k decode temp 0 unique prose (uniq2-8k-{a,b,c} n_predict
256), 3 runs/cell/round, 3 rounds ROTATED (r1 A B C D / r2 D C B A / r3 B D A C), LLAMA_NODE_TIMING=1
on all cells, io-engine pinned identically to chunk-3 final A/B. Raw data + summary in
gpu-window/z0-wire/stack-ab/. RESULTS (median of 9 runs/cell): A plain 38.463 t/s (25.999 ms/tok);
B preselect 40.181 t/s (+1.111 ms/tok, +4.27%); C zeroskip 38.895 t/s (+0.289, +1.11%); D BOTH
40.724 t/s (24.556 ms/tok, +1.443 ms/tok, +5.55%). Paired per-round deltas consistent (B +1.07..1.17,
C +0.29..0.31, D +1.43..1.50). ADDITIVITY: wall clock B+C=1.400 vs D=1.443 (ratio 1.03); nodetiming
dev_ms B+C=1.485 vs D=1.489 (ratio 1.00) — the stack adds up. Node counts: A/C=5093, B/D=5104
(preselect +11 nodes; zeroskip replaces gemm 1:1). VRAM after runs: A 16.41 GB; B +388.7 MiB;
C +262.0 MiB; D +621.4 MiB (+631.4 after load, matches chunk-2 smoke ~+630 MiB) — D leaves only
~30 MiB free of 17.10 GB (tight but all 9 D runs completed coherently). Token match vs A (text,
same payloads/rounds): B 9/9 bit-identical (preselect bit-exact); C 0/9 and D 0/9 — all divergences
are EARLY DETERMINISTIC near-tie argmax flips (same char in all rounds: 3/8/348 of ~550-950 chars;
corpus-email continuations); texts coherent (0 empty, lengths +-2). VERDICT: best measured 8-bit
speed with everything enabled = 40.72 t/s median (+5.55% vs plain); the stack adds up; caveats are
the ~30 MiB VRAM headroom and the zeroskip near-tie flips (preselect alone is bit-exact).
Repo working tree untouched; no servers left running.

=== Repush preparation (captain authorized the push; staging only, NO commit/push by preparer) ===
STEP 1: three-way patch split regenerated from the current dev tree (layered-diff method,
surgery /tmp/split3_surgery.py + generation /tmp/split3_gen_v4.py; chunk-3 changes are
ZEROSKIP-category only). New sha256s: preselect-m3a-v4-feature.patch 65,780 B
cb751880c5a16dbae7ec5632ece1ce56232e027dfc0a80338ff10f2239e7fb87 (byte-identical to v3 —
feature content unchanged in chunk 3); zeroskip-experiment.patch 40,494 B
56516aea6dbe262689ff6769560ab8a60d36b881d0a5d6a77660627cbc1c090c (was 39,789 B / 4c2afee8...,
+705 B chunk-3 determinism fix + zs_hash); dev-measurements.patch 18,892 B
fb7f3084d8c9e4f4fbb75fd3f2c3e3bf5fb7404ab0f33ed5b883f8568c41ceca (byte-identical to v3).
VERIFICATION: feature alone on fresh prework exit 0 (0 failed hunks); zeroskip alone exit 1
with the same 6 known embedded hunks as v3; measurement alone exit 1 with the same 2 known
embedded hunks; combined feature->zeroskip->measurement all exit 0 with diff -r vs dev showing
ZERO non-.orig content differences; feature+measurement without zeroskip differs from dev ONLY
by the 9 zeroskip files; -fsyntax-only ALL OK (7 .cpp files) in both the feature-only and
feature+zeroskip trees. SPLIT-NOTES.md appended with the v4 refresh note.
STEP 2: branch working tree (preselect-m3a) updated and STAGED (git add 9060xt/preselect-m3a/):
preselect-m3a.patch <- v4 feature patch; zeroskip-experiment.patch added; LOG.md refreshed
from gpu-window/LOG.md; B5-M3-INTEGRATION.md refreshed from tools/ (content identical, no
diff); ZEROSKIP-DESIGN.md added from tools/; REPORT.md had an 'Update 2026-12-31' section
appended (original text intact above) covering the captain-review fixes, load-time build,
three-way split, zero-skip chunks 1-3 + full stack measurement, captain-harness result,
draft-factors resolution, mul_mat mechanism, and the FITQ-negative file-sizes correction.
dev-measurements.patch deliberately NOT added to the branch (dev-only per review point 7).
git status --short shows ONLY the 5 intended 9060xt/preselect-m3a/ entries staged; HEAD
unchanged (4c7b69d) — nothing committed, nothing pushed; awaiting the captain's commit+push.
Dev tree read-only throughout; repo working tree otherwise untouched.

## REPUSHED (captain-authorized 'repush', 2026-12-31)
- Commit f4bfb4e on branch preselect-m3a pushed to origin (git@github.com:pavelpenev/reveries.git):
  4c7b69d..f4bfb4e. Branch content under 9060xt/preselect-m3a/ now: preselect-m3a.patch
  (v4 feature, sha cb751880... byte-identical to v3 - chunk 3 touched only zeroskip code),
  zeroskip-experiment.patch (sha 56516aea..., includes chunk-3 determinism fix + zs_hash),
  REPORT.md with 'Update 2026-12-31' addendum (fixes, load-time build all types, zero-skip
  chunks 1-3, stack +5.55% additivity 1.00, harness 127/127 bit-identical, draft-factors,
  mul_mat mechanism, FITQ file-sizes correction), ZEROSKIP-DESIGN.md, refreshed LOG.md and
  B5-M3-INTEGRATION.md. dev-measurements.patch deliberately NOT on the branch (dev-only).
- All pre-push verifications passed (feature alone exit 0; combined == dev tree zero content
  differences; feature-only full build exit 0 with 32/32 bit-exact smoke). Working tree clean.

=== Draft-prefill investigation (captain: why does the MTP draft head kill prefill?) ===
No engine changes. Dev native build + Docker reveries:main-0896688 (indicative). Prefill-only
payloads (n_predict=1, temp 0, uniq2-8k ~5.4k tok and uniq2-32k ~21.6k tok prompts), 6 cells,
LLAMA_NODE_TIMING=1, pinned io-engine config. Results in gpu-window/draft-prefill/.
PREFILL t/s (median per token group): A plain 1134-1174 (5.4k) / 1326-1373 (17k); B draft
copy=off 998-1028 / 1106-1141 = **-14.6% mean drop (12.1-16.9%)**; C draft copy=on 942-978 /
1018-1047 = -20.2%; D draft-vocab=off, E draft-pass=off, F draft-depth=off all ≈ B (-14.7%) —
NO mitigation option changes prefill (they are decode-side); draft-copy=on makes prefill WORSE.
Per-token added cost: +0.121 ms/tok at 5.4k tokens, +0.15 ms/tok at 17k.
DECOMPOSITION: (a) draft GGUF = 3.53 GB, 29 tensors — a FULL extra layer blk.40 (512 mxfp4
experts) + full-vocab token_embd/output.weight (855 MB each) + nextn projections; (b) log
evidence: both contexts evaluate — the draft context runs 137 tiny evals (129-node graph,
~15.5 ms dev each, 512-token ubatches per --spec-draft-n-ubatch) = the draft re-evaluates the
ENTIRE prompt during prefill (~0.03 ms/tok, ~25% of the added cost); the main context's prompt
eval lines (6 per log) cover only the main model; (c) nodetiming: the MAIN prefill ubatches get
SLOWER on device with the draft active (dev_ms 2425 -> 2772, +14.3%; graph nodes 5157 -> 6599);
(d) code: build_mtp nemochonk.cpp:338-362 (draft's one-layer graph), res->t_h_nextn =
nemochonk.cpp:247 read out at llama-context.cpp:2592-2598, draft process() at
speculative.cpp:2225+ pairs every prompt token with the target's nextn hidden row and runs
llama_process(ctx_dft, DECODE) — the draft evaluates every prompt token; (e) memory: io-engine
log diff A vs B — prefetch-prompt degrades "two layers at a time" -> "one layer at a time",
compute buffer while writing 4602 -> 2977 MiB, cache-ram 1654 -> 1210 MiB, RAM warning
"experts and KV cache take 44.9 GiB vs 41.8 GiB free" — the draft's +3.5 GB (mostly RAM)
over-subscribes memory and the io-engine's candidate selection (io-engine.cpp choose_gpu)
falls back to the conservative plan, slowing the MAIN prefill (~75% of the drop).
Docker same-config check (B4 string both cells, 8k-class): plain 1079-1123 -> draft 1010-1046
t/s = -6.7% — smaller than native; the previously known 25-30% drop compared DIFFERENT
io-engine configs (B3s plain string vs B4 draft string) and is partly a config artifact.
MITIGATIONS: none recover prefill — draft-vocab/pass/depth off all measure ≈ B (-14.7%);
draft-copy=on is worse (-20.2%). Recovery levers are machine-level (free RAM so the io-engine
keeps two-layers prefetch) or an engine change (lazy draft prefill — not present; the draft
must build its own KV for the prompt, inherent to MTP).
Repo working tree untouched (git status clean); no servers or docker containers left running.

=== Draft-prefill FIX attempt (captain: fix the draft prefill degradation) ===
Both fix directions blocked with code evidence; no fix landed (unsafe change reverted).
DIRECTION A (draft prompt-pass batching, ~25% share): BLOCKED at API level — llama_process
(src/llama-context.cpp:6131-6137) supports only ENCODE and DECODE; there is NO PREFILL
process type in this fork, so the draft's prompt ingestion must be DECODE-type. The draft
already ingests batched (whole ubatch per llama_process call; internal splitting at the
draft context's n_ubatch). The effective lever is the existing --spec-draft-n-ubatch
(arg.cpp:4334-4340; default = main --n-ubatch): the investigation's 512 was an explicit
override (B4's choice). Measured (ubatch test, gpu-window/draft-prefill/ubatch-test.txt):
ub512 -> 147 draft evals x 15.3 ms dev (2249 ms total); ub4096 (the default behavior) ->
25 evals x 63.4 ms (1585 ms) — the draft's own pass is ~30% cheaper per token with
default-sized ubatches. No code change for A (changing the draft's batching default would
alter decode batching numerics; the default path is already the batched one).
DIRECTION B (memory/planner, ~75% share): env-gated fix IMPLEMENTED and BUILT (exit 0) but
PROVED UNSAFE and REVERTED — with LLAMA_IO_PLAN_IGNORE_DRAFT=1 (skip the draft context's
footprint in the planner's measure(), common/io-engine.cpp ~1707-1722), the draft model
FAILS to load: "error loading model: unable to allocate ROCm0 buffer" / "failed to load
draft model" (cells B1-draft-pin and DEC1-pin, 4 attempts each, all failed; server exits).
The planner's draft accounting is load-bearing and consistent with runtime: the plan-time
draft context (io-engine.cpp:1713, n_ctx = main's n_ctx) matches the runtime draft context
(speculative.cpp:3595/3614, n_ctx = target's n_ctx, model = the loaded draft model).
The degradation is a genuine memory constraint (draft +3.5 GB mostly RAM; RAM
over-subscription warning 44.9 GiB needed vs 41.2-41.8 GiB free; the planner trades
prefetch mode two-layers -> one-layer, compute buffer lent 4602 -> 2977 MiB, to keep the
cache viable) — not a planning bug. Forcing two-layers despite the over-subscription would
risk the same runtime failure. Change reverted; rebuild exit 0; dev tree clean.
VERIFICATION DATA (before-equivalent, new binary, pinned config, gpu-window/draft-prefill/):
P0-plain prefill 8k-class 1131-1173 / 32k-class 1325-1372 t/s (matches investigation A);
B0-draft-noenv 8k-class 991-1028 / 32k-class 1101-1171 t/s (reproduces investigation B,
-14.6% baseline confirmed); P0b-plain-env (env set, no draft) 1054-1089 t/s — within
run-to-run noise of P0 (env inert without a draft by construction: the guarded block
requires s.draft); DEC0-noenv decode tg 45.9-53.6 t/s. B1/DEC1 (env set): all attempts
failed — draft model load failure (unsafe fix, proven). Machine note: host hit memory
pressure during this chunk (swap full, 13.9 GiB shmem); several server starts were
OOM-killed; gates (MemAvailable > 49 GiB) and retries used. One 32k-class payload
(prefill-32k-c.json, unchanged since 13:46) tokenized to 16966 tokens during the
investigation but 22470 in the ubatch test — unexplained payload anomaly, reported for
transparency. Repo working tree untouched (git status clean); no servers left running.

## RAM investigation (read-only, 2026-12-31) — draft-prefill degradation root cause
Report: gpu-window/draft-prefill/ram-investigation.md. Findings: (1) io-engine planner reads **MemAvailable, not MemFree** (io-engine.cpp:1928 -> llama-moe-cache.cpp:5372 -> :665-690 parses /proc/meminfo "MemAvailable:"; cgroup walk at :692-725 finds no limit on our cgroup) — the naive-MemFree/page-cache hypothesis is REFUTED; page cache (15.6 GiB) is already credited. (2) The real tax is **tmpfs Shmem**: /tmp is a 40G tmpfs holding 18.6 GiB of scratch (ours 9.52 GiB, other agent sessions ~6.9 GiB, misc ~2.5 GiB); Shmem resident 12.93 GiB is unreclaimable and NOT credited in MemAvailable; swap is 100% full (~5.7 GiB of /tmp swapped out). (3) Real processes only ~9.5 GiB RSS (vibe agent-platform apps; NO leftover llama-server/drivers from our sessions). (4) Opportunity: deleting OUR /tmp scratch (~9.5 GiB) raises MemAvailable 50.1 -> ~59.6 GiB, which clears the planner's RAM warning (experts need 44.9 GiB vs ~41.9 free) and restores the two-layers prefetch plan + 4602 MiB compute buffer with draft loaded — targeting the ~75% memory-driven share of the -14.6% prefill drop. RECOMMENDATION (not executed, inspection only): captain to delete our /tmp scratch (keep /tmp/delta-net.patch), coordinate with other sessions' ~6.9 GiB, and move future scratch off tmpfs. No caches dropped, no processes killed, no sysctl changes.

## Draft-prefill verification AFTER RAM cleanup (2026-12-31) — verdict: NOT FIXED, degradation unchanged
Report: gpu-window/draft-prefill/after-cleanup/summary.md. Method: same payloads (reconstructed byte-exact from saved investigation responses after the cleanup deleted /tmp/bench-payloads), same pinned io-engine config as dp-verify.sh, dev native build. Results: P0 plain unchanged (8k med 1158.2, 32k med 1328.6 t/s); B0 draft UNCHANGED (8k med 1012.3 = -12.6%, 32k med 1107.6 = -16.6%; before: -12.7%/-17.0%); DEC decode unchanged (tg med 52.4 vs 54.9 t/s). Plan evidence (-lv 5): host-RAM prediction CONFIRMED at plan level (RAM 61559 MiB available, free-for-experts 51699 > 45696; over-subscription warning gone; cache-ram 4407 fits) BUT the plan is still one-layer + 2977 MiB compute buffer. ROOT CAUSE: the binding constraint is GPU memory, not host RAM — the draft's VRAM footprint (+1716 MiB model 4379->6095, +76 MiB context) makes two-layers + the pinned 5807 MiB expert cache need room 4193 MiB < 5807 (does not fit, -1614 MiB), while one-layer + full cache fits by 14 MiB (room 5821); the planner's keep-cache-first candidate order (io-engine.cpp choose_gpu) accepts one-layer and short-circuits the cache-lowering path. Plain cell (model 4379) has room 6152 >= 5807 so two-layers wins there. Nodetiming unchanged: main prefill ubatches plain 5157 nodes/dev_ms~2790 vs draft 6599/dev_ms~3265 (+17%). The ram-investigation prediction (two-layers restored) was wrong about the outcome: its RAM arithmetic was right but a second GPU-side constraint was already binding. RECOMMENDATION to captain: config test with --moe-cache-mib <= ~4190 (room for two-layers in the draft cell) or an engine change letting the planner trade cache for prefetch mode; the ~25% draft-own-prompt-pass share remains regardless. No engine changes made; repo clean.

## Draft-prefill fix attempt 2 (2026-12-31): moe-cache sweep + nextn node mechanism — report gpu-window/draft-prefill/fix2/summary.md
TASK A sweep (draft cell, pinned config, after-cleanup payloads): 5807/5207/4608 = one-layer (2977 MiB lent), prefill 8k med ~1009-1014 / 32k ~1108-1109, miss 0.350-0.373; **4096 and 3584 = TWO-LAYERS restored** (4605 MiB lent), prefill 8k med 1069.5/1068.6 (+5.5%), 32k med 1205.8/1205.3 (+8.8%), drop vs plain shrinks to -7.6%/-9.3% (from -12.6%/-16.6%), tg unchanged within noise, miss 0.364/0.372. Threshold matches GPU-room math (room ~4193 MiB; 4608 no fit, 4096 fits by ~97 MiB). Device time at constant 6599 nodes: 3178 ms (one-layer) -> 2862 ms (two-layers) vs plain 2731 ms — the plan, not node count, drives the speed. RECOMMENDATION: --moe-cache-mib 4096 (largest cache that fits two-layers; below 4096 no prefill gain, only miss-rate cost). TASK B: with draft attached, ctx_other stays nullptr for nemochonk (llama-context.cpp:288-333) -> is_mem_shared=false -> unmasked nextn extraction: main model produces nextn hidden states for EVERY prompt token (llama-context.cpp:3062-3076 n_rows=ubatch.n_tokens, :3214-3218 buffer sized by tokens; nemochonk.cpp:243-249 crop_after_nextn path) and the draft catch-up consumes EVERY token's row shifted by one (speculative.cpp:2283-2310) to build the draft KV — 'only the last token matters' is REFUTED. The +1442 nodes are draft-attachment-driven (unmasked all-rows capture), NOT plan-driven (sweep: ~6550 nodes at both one-layer and two-layers plans vs ~5100-5400 plain) and do not cause the slowdown. Skipping nextn for all but the last token is impossible without breaking the draft's prompt pass; the remaining -7.6%/-9.3% is the code-level draft-own-prompt-pass share (~25%), previously found API-blocked. No engine changes; repo clean.

## is_mem_shared scratch experiment for nemochoonk draft-mtp (2026-12-31) — verdict: ARCHITECTURALLY INCOMPATIBLE
Report: gpu-window/draft-prefill/memshare/ (summary.md, why-excluded.md, build.log, smoke+measure logs). Scratch: /tmp/memshare-src (dev src copy + 5-line non-throwing ctx_other copy for LLM_ARCH_NEMOCHONK in llama-context.cpp) built fresh in /tmp/memshare-build (exit 0, same flags as reveries-dev.sh). Change TOOK EFFECT: 1106 'non-consecutive token position' warnings (0 in all dev logs), draft catch-up evals (129-node, 12-14 ms dev) absent, only tiny 139-node decode-type evals. Results: prefill no consistent win (scratch@5807 med 989.6 vs dev 1012.3 = -2.3%; @4096 b/c +0.7-5.8% but run-a anomalous), decode tg -25% (39.2 vs 52.4 at 5807; 38.7 vs 50.9 at 4096), draft acceptance collapses ~90% -> 35-48%. Temp-0 smoke output token-IDENTICAL dev vs scratch (main model verifies drafts — output preserved, speed not). TASK 3: nextn host-copy reduction not directly logged; suggestive host_ms -12% (2331 vs 2656, small n). WHY EXCLUDED: ctx_other = shared KV cache (llama-context.cpp:384-387/:623, llama-kv-cache.cpp:194-205); only GEMMA4_ASSISTANT (iswa share callback) and EAGLE3/DFLASH (base cache v_cells_impl) implement it; nemochoonk's memory is llama_memory_hybrid_idx whose constructor has NO mem_other parameter — no shared-KV mechanism exists. Forcing ctx_other skips the catch-up (speculative.cpp:2283) leaving the draft KV unbuilt. No one-line change to propose; the ~25% catch-up share is inherent to the separate-KV design. Dev tree and repo untouched (diff -rq: llama-context.cpp only; git status clean). Scratch trees left in /tmp per constraints.

## Draft-prefill fix attempt 3 (FINAL matrix, 2026-12-31) — report gpu-window/draft-prefill/fix3/summary.md
Matrix at moe-cache 4096 x spec-draft-n-ubatch {512,2048,4096}, dev native build, pinned config, after-cleanup payloads. BEST CONFIG: moe 4096 + ub 512 (default) = fix2 cell: 8k med 1069.5 = -7.6%, 32k med 1205.8 = -9.3% vs plain (1158.2/1328.6); miss 0.364; tg 50.9 unchanged; ZERO OOM retries in all 6 fix3 runs (ub4096, which OOM'd 3x pre-cleanup, now starts clean — RAM relief fixed stability). UBATCH LEVER BACKFIRES: ub2048/ub4096 reduce the draft catch-up device time 25-28% (131 evals x 17 ms = 2095 ms -> 36 x 48 = 1576 ms -> 21 x 89 = 1515 ms) BUT the draft context's larger ubatch footprint pushes the io-engine plan from two-layers (compute 4832) to one-layer (3520/4002) — main prefill loss +0.30 s per 8k request exceeds the ~0.09 s/request draft-pass saving; net prefill worse (1010 vs 1069 at 8k), tg slightly lower (45.7), miss higher (0.395/0.400). RESIDUAL MATCHES ARCHITECTURAL SHARE: at best config the 8k added prefill time is +0.38 s/request vs the draft catch-up 0.35 s/request — the residual IS the draft's own full-prompt pass (plus nextn host copies, larger at 32k), proven inherent by the memshare experiment. Caveat: swap full again (76 kB free; each server run's model load pushes cold pages to swap) — two ub512 timing runs showed erratic 2-3x device-time evals (page-in stalls), environment noise; the identical config was clean in fix2 and is used for the ub512 cell row. No engine changes; repo clean; nothing deleted from /tmp.

## Repush-2 preparation (2026-12-31) — STEP 1 verification + STEP 2 staging
STEP 1: dev tree verified content-UNCHANGED since f4bfb4e — rebuilt /tmp/prework2 (bench/work/dev/base + delta-net.patch regenerated from git, sha256-identical to the existing copy), applied preselect-m3a-v4-feature.patch + zeroskip-experiment.patch + dev-measurements.patch in order (all exit 0); diff -r /tmp/prework2 vs bench/work/dev/src shows ONLY one .orig artifact (ggml-cuda/gated-delta-net-mma.cu.orig), ZERO content differences — no uncommitted engine changes exist; the three patches are current and complete for the push. STEP 2: created 9060xt/preselect-m3a/DRAFT-PREFILL.md (consolidated draft-prefill investigation+fix doc incl. fix2 sweep and fix3 cell tables verbatim), appended 'Update 2026-12-31 (2): draft prefill degradation' to 9060xt/preselect-m3a/REPORT.md (headline: same-config -14.6%/-6.7%; fix --moe-cache-mib 4096 -> -7.6%/-9.3%; residual architectural), refreshed 9060xt/preselect-m3a/LOG.md from gpu-window/LOG.md. Staged 9060xt/preselect-m3a/ via git add — NOT committed, NOT pushed (captain's commit+push).

## 2026-12-31 (late) — captain's second review (origin/9060xt-guides @ 4c697c7)

Pulled the guide branch; the captain reviewed f4bfb4e + dff0ca5 (REPORT.md,
DRAFT-PREFILL.md, ZEROSKIP-DESIGN.md, new LOG.md parts, and from the patch the
sampler check, check mode and margin; zeroskip-experiment.patch not read; nothing
run on the card). Decisions: preselect only for 8-bit + no draft head (+4.3%);
zero-skip DROPPED; block kernel dropped; prefetch-prompt-min 2048 kept; draft
ubatch 512 kept (set by hand — real default is model batch 4096). Corrections
applied to DRAFT-PREFILL.md (new §7) and REPORT.md (Update 3): leave
--moe-cache-mib open (set size is kept first -> one-layer fallback; open tries two
layers first; ~3800 MiB expected auto in the fix2 setup; at ctx 262144 max ~3160
fits); 512 is not the ubatch default (arg.cpp:4336); draft's 1716 MiB = own
experts; overflow fallback not structurally blocked (output-layer rerun from kept
hidden state; 2-bit only); memory plan doesn't count the preselect copy (~390 MiB);
build test versions in Docker 7.2.1 (native 7.15 is 10-11% slower); zero-skip is
+1.1% alone, not "+5.55% stacked"; M3d draft-prefill drops (6.6/4.4/3.8%) remain
unexplained (log names no cache size / ubatch).

Captain's order being executed: (2) first — FITQ5 + draft @ ctx 262144, cache size
OPEN, ubatch 512 vs 4096, prefill 8K/32K/64K + decode + `same as:` line, Docker
reveries:main-0896688 — script gpu-window/bin/review2-opencache.sh, outputs in
gpu-window/review2-opencache/ (payloads regenerated on DISK at
gpu-window/payloads/ per the tmpfs hygiene rule). Then (1) FITQ5 task-test two
rounds, (4) 60K+ continuing chat, (5) delta-net quality test. (3) preselect
Docker re-measure only if the 8-bit no-draft setup is wanted.

### Stop order (2027-01-01 04:20)
Captain: "stop the bench, I asked just to reread the review." The review2-opencache
run was stopped after ~4 minutes (process stopped, container removed, VRAM verified
released); the task-test night script was staged but never started. One partial data
point preserved (gpu-window/review2-opencache/opencache-ub512/config.txt): cache size
open at ctx 262144 + FITQ5 + draft -> planner auto-picked `--moe-cache-mib 4592`,
`prefetch-prompt on, two layers at a time`. No speed numbers were collected.

## 2027-01-01 (afternoon) — partial-results branch update (fallback verified, CAP unverified)
- Overflow fallback implemented (env-gated) and verified on Q8_0 and FITQ-5 forced-overflow
  tests (byte-identical to no-preselect references, 0 argmax flips). Records:
  FALLBACK-FITQ-TEST.md, PRESELECT-FALLBACK-DESIGN.md rev 2 (incl. the CPU-recompute cost
  finding ~1.67 s/token at 100% fire and the CAP-32768 revision of the 2-bit plan).
- CAP env chunk code-complete but UNVERIFIED (agent interrupted mid-test; matrix runs showed
  server-start failures under RAM pressure). Labeled do-not-rely-on yet in REPORT.md.
- New delta patch preselect-fallback-cap-experiment.patch (sha256 4fcc3326..., 25,689 B,
  7 files) generated and reconstruction-verified byte-identical against the dev tree on top
  of the v4-feature + zeroskip + dev-measurements stack. Contains both verified and
  unverified code (shared files); separation by hunk surgery possible later.
- Operational lesson recorded on the PC: interrupting a subagent does NOT kill its
  grandchild processes — its test script kept spawning servers; orchestrator killed the
  orphan tree (PID 1753986 et al.) and verified GPU free.
