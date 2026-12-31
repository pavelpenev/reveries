# Reviews of the branch `preselect-m3a`

Marks: [card] measured by the PC, [code] read in the source, [Mac] measured here, [calc] arithmetic, [inference] follows from the figures but wasn't tested.

## Second review: commits `f4bfb4e` and `dff0ca5`, 2026-12-31

Read: REPORT.md, DRAFT-PREFILL.md, ZEROSKIP-DESIGN.md, the new part of LOG.md, and from `preselect-m3a.patch` the sampler check, the check mode and the margin. Not read: `zeroskip-experiment.patch`. Nothing was run on the card.

### Decisions

| Topic | Result [card] | Decision |
|---|---|---|
| Preselection, 8 bits, no draft head | 38.46 → 40.18 tok/s (+4.3%), same bits | works. Use it only in this setup |
| Preselection with the draft head, or with FITQ | −2.0 to +0.2% | leave it off |
| Zero-skip | +1.1%, about 250 MiB, 9 of 9 texts change | drop it |
| Block kernel on the unmodified engine | 3–15% slower with 24 heads | drop it |
| `prefetch-prompt-min` below 2,048 | up to twice the wait | keep 2,048 |
| Draft head: larger ubatch, shared memory, left out of the plan | slower with the cache set to 4,096, fewer accepted drafts, doesn't load | keep `--spec-draft-n-ubatch 512` |

**Points 1, 2, 4, 6 and 7 of the first review are done.** I found no new hole in the sampler check. The two different figures for the draft head are explained as well: both builds write 52–54 tok/s with it, but the native build is slower without it.

### What I'd correct

1. **`--moe-cache-mib 4096` isn't the best fix for slow reading with the draft head. Leave the size open.**
   - The slowdown comes mostly from the set size of 5,807 MiB, which fits only without the draft head. A set size is kept first, so the engine goes down to one layer ahead (`choose_gpu`: `wish.cache > 0 && first_that_fits(true, true)`). Without a set size it tries two layers first [code].
   - In this test I'd expect about 3,800 MiB and the same reading speed as with 4,096 [calc]: 3,584 read just as fast [card]. The point is that the right size changes with the context, the draft head and the fixed weights.
   - 4,096 only fits a short context, by 97 MiB. At 262,144 tokens the author's card picked 2,777 MiB with two layers. At most about 3,160 would fit there [calc].
   - The report calls the rest "architectural". That may not be true for all of it. In the M3d table, reading with the draft head was only 6.6% slower at 8K, 4.4% at 32K and 3.8% at 128K [card], against 7.6% and 9.2% with 4,096. What was different there? The log names neither the cache size nor the draft head's batch size.
   - **DRAFT-PREFILL.md calls 512 the default of `--spec-draft-n-ubatch`. It isn't.** The default is the model's batch size (`arg.cpp:4336`), so 4,096 here. `compose.yml` sets 512. Always set it by hand.
2. **The draft head's 1,716 MiB are its own experts.** 512 experts take 1,632 MiB and its fixed weights 85 [calc]. It shares the word table and the output layer with the main model [code].
3. **"Structurally blocked" is too strong for the overflow fallback.** The chat's cache doesn't have to be rolled back. Only the output layer has to run again, from the kept last hidden state. That's option (iii) in the log. It only matters for a 2-bit copy, because the 4-bit lists never got too long (at most 2,002 of 4,096).
4. **The memory plan doesn't count the preselection's copy** (about 390 MiB). With zero-skip as well, only about 30 MiB were left. Count it before the size is left open together with the preselection.
5. **Build the test versions in Docker, with ROCm 7.2.1.** The native build uses the PC's 7.15 and is 10–11% slower. `replay` brings nothing there: 38.98 tok/s with it (M3d), 38.78 without (M3e) [card]. In our first test it was the same, and the gap was about the same, too (36.7 against 40.6). So the version is the likely reason [inference]. The percentages for the preselection and zero-skip come from that build.
6. **Zero-skip isn't "+5.55% stacked".** 4.3 of those points come from the preselection.

### Order I would follow

1. FITQ 5 bits in `task-test/`, two nights, in the Docker image. The preselection doesn't need these nights.
2. FITQ 5 bits with the draft head at `--ctx-size 262144` and without `--moe-cache-mib`: reading at 8K, 32K and 64K, writing, and the line `same as:`. Once with `--spec-draft-n-ubatch 512`, once with 4,096.
3. The preselection's +4.3% again in Docker, only if you want to use the 8-bit file without the draft head.
4. A continuing chat of 60K or more: `prompt_n` and the wait per turn. So far the longest chat had 1,607 tokens.
5. The quality test of the delta net patch (`delta-net/GUIDE.md`, step 3).

---

## First review: commit `4c7b69d`, 2026-12-30

Read: REPORT.md, LOG.md except for some details, the design notes in part, and the patch. Nothing was run on the card. Marks: [card] measured by the PC, [code] read in the source, [Mac] measured here, [calc] arithmetic, [inference] follows from the figures but wasn't tested.

### What the PC measured

| Setup | Writing | Source |
|---|---|---|
| 8 bits | 43.96 tok/s | Docker, B3s |
| FITQ, 5 bits | 56.59 (+29%) | same |
| FITQ, 4 bits | 65.21 (+48%) | same |
| FITQ 5 bits + draft head, 32K | 65.79; with our delta net patch 67.20 | Docker, B4 |
| 8 bits, preselection off / on, 8K | 38.98 / 40.70 (+4.4%) | native build, M3d |

- Accuracy on 614,000 tokens: 5 bits +0.0010, 4 bits +0.0028 nats per word (limit 0.005). Reading speed is unchanged. No tasks tested yet.
- Compare speeds only within one block. The native build and the Docker image differ, and so do the prompts.

### Fix before using the preselection

1. **The check mode can't see a missing word.** It skips every row that is -inf (`if (!std::isfinite(p)) continue;`) [code]. So "0 mismatches" only shows that the listed rows are exact. Completeness rests on 512 positions from one text. Count this as well: rows with full >= max(full) - 3.0 that are -inf in the short version. Use several texts and thousands of positions (Mac: 9,033 rows, 10 texts).
2. **Use margin 7 instead of 5.** The worst of 5,088 positions on the Mac needed 4.9 (with the 2-bit copy). On the card, margin 7 gives 25 instead of 13 rows on average, at most 2,002, and list length costs nothing measurable [card].
3. **A list over 4,096 rows is cut without notice,** and which rows are lost is random [card, code]. The log suggests checking the count now and then. That lets wrong words through in between. The log's objection to checking every word is the extra wait and `replay`. But the server already waits for the scores after every word. If the operation marks an overflow in the scores themselves (for example NaN in the score of row 0, which is always computed), no further copy is needed [idea]. Then compute this word again with the full layer from the kept input, as the Mac does.
4. **The gate ignores the order of the samplers** [code]. A request can set `samplers` itself (server README). If it puts a temperature above 1 before min-p, or leaves min-p out, the list can be too short. Check `samplers` too, and a reasoning budget (forced end).
5. **With llama.cpp's defaults it never runs:** top-p 0.95 blocks it [card]. It needs temperature 0, or top-p 1.0 with min-p of at least 0.05.
6. **The branch lacks the program that builds the copy** (`tools/preselect-bench/copy_builder.cpp`), so nobody else can use it. Better: build the copy when loading, as on the Mac.
7. **Take the measuring code out of the patch** (`LLAMA_ZERO_COUNT`, `LLAMA_DUMP_*`, `LLAMA_MOE_STATS`, `LLAMA_NODE_TIMING`, `prefetch-prompt-min`).

### Four negative results that aren't settled

#### 1. The 2-bit copy: probably the rounding

With 2 bits, the PC's lists were long at margin 5: 3,062 rows on average, and over 52,263 in 1% of the cases. So it switched to 4 bits. Its log gives an error of 0.0116 per value. I rounded 3,000 real rows of the 8-bit file in several ways, after the same turn:

| Rounding | Error per value |
|---|---:|
| 2 bits, three levels, step = largest value / 1.5 | 0.01163, the same as in the PC's log |
| 2 bits, Mac: levels -3 -1 1 3, step from the spread of the row | 0.00613 |
| 4 bits, step = largest value / 7 (PC) | 0.00256 |

- **So the PC probably rounded this way** [inference]. Its program isn't in the branch.
- **Mac rounding:** `inv = 1 / (0.996 * spread)`, code by the borders -1, 0, 1, then `scale = ww / wq` and `error = sqrt(scale^2 * qq - ww)`. It is in `mac-output-head-shortlist.txt`, part 2, `m5_shortlist_worker`. The error of a score falls from about 1.5 to 0.8.
- **What decides is the length of the lists, and I couldn't test that.** With margin 7 the Mac rounding still allows 5.5 below the limit, against 1.7 to 2.3 with 4 bits. On the Mac, 33 of 9,033 lists were over 4,096 rows. So 2 bits needs the fallback from point 3 first.
- **Next step, without the card:** run `rough_candidates` on the 512 saved vectors with the Mac rounding, margins 5 and 7. Note the average, the longest 1%, and how many are over 4,096.
- **What it could bring** [calc], if the kernel reads 2 bits as fast as 4 (272 GB/s): another 0.7 ms per word. 8 bits: about +7.5% instead of +4%. FITQ 5 bits: about +3.5%. FITQ 4 bits: about +2%. It also takes 201 MB instead of 403.
- **"FITQ is compute-bound" isn't needed as an explanation.** File sizes are enough: the 4-bit FITQ layer is as large as the copy (403 MB), so nothing is saved, and the measured loss of 0.30 ms is the fixed cost. The 5-bit layer is 101 MB larger. That is 0.37 ms minus 0.30, so +0.07 ms expected and +0.05 measured.

#### 2. llama.cpp's block kernel: tested with our delta net patch

- Our patch shortens the state from 128 to 64 columns. The block kernel is written for 128 x 128 (`D = 128`, offsets with `D * D`) [code]. The log shows `S_v=64`, so our patch was in the build.
- That is why it was never chosen, and why forcing it gave garbage. `delta-net/GUIDE.md` said so in step 5, but the main guide didn't say it clearly. Section 5.2 does now.
- **Right test:** unmodified engine + `block-kernel.diff`, without `delta-net.patch`, against the build with our patch. Expect 3-4% faster reading at best [calc].

#### 3. Skipping zeros: tested with another layout

- The PC transposed the matrix and rounded it again, and that changes the values. The guide (5.4) means something else: keep the 8-bit values and all original block scales, and only store the values by column. Then every weight stays exact.
- With the measured zeros (322 of 535 MB in the shared and dense matrices) that saves about 0.4 to 1.1 ms per word [calc], depending on whether short pieces are read at 140 or 250 GB/s [card]. FITQ changes the same matrices, so it only helps the 8-bit setup. Low priority.

#### 4. Copying whole layers for short turns: no short turns were tested

- The turns had 256 to 2,048 new tokens, but every request read 4,040 to 5,108 tokens again [card]. So all batches were at least 2,048, and the settings 256 to 2,048 had to give the same result.
- **First find out why so much is read again.** The requests shared a 60K start and then differed, so the engine probably went back to an older saved state [inference]. Test a chat that continues, with the old answer kept, and note `prompt_n` per turn. If it also reads thousands of tokens again there, that costs about 3 s per turn and is worth more than any kernel.

### Two different figures for the draft head

The report says +16-22% (Docker, `draft-copy=off`). The M3d table (native build, temperature 0) gives 38.98 -> 52.25 at 8K (+34%), 38.20 -> 47.94 at 32K (+25%) and 37.31 -> 44.15 at 128K (+18%). The log doesn't say how `draft-copy` was set there. Which prompts and settings were used in each?

### Order I would follow

1. FITQ 5 bits + draft head as the working setup, after a task test (code reviews, short questions about facts). Then the same test for 4 bits.
2. A continuing chat with short turns: how much is read again?
3. Preselection: points 1 to 4 above, then the test of the 2-bit lists. With FITQ, only a 2-bit copy can pay off.
4. Block kernel on the unmodified engine.
