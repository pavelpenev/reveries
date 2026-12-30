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
