# Making reveries faster on an RX 9060 XT

Updated 2027-01-01 with the PC's results up to that day, for reveries `0896688` (llama.cpp b13449). It replaces a first version from 2026-12-24.

For: RX 9060 XT 16 GB (gfx1200), Ryzen 9 5900X, DDR4-3000 (80 or 96 GB), PCIe 4.0, Linux with ROCm. Model: Mistral 5 Nano with 8-bit fixed weights and MXFP4 experts. "Fixed weights" are the ones that every word needs; the experts are paged.

It combines four things: what we learned while speeding up the same model on an M5 Pro, what the reveries author measured on an RX 9070 XT, the current code, and the results from this PC.

**Where a statement comes from**

| Mark | Meaning |
|---|---|
| [card] | measured on this RX 9060 XT: pull requests 30 and 31, and the PC's log up to 2027-01-01 (branch `preselect-m3a`, commit `4a2cc97`) |
| [Mac] | we measured it on the M5 Pro |
| [author] | from the reveries author: README, issues, commits, or the older report ("step 28" is a step there) |
| [code] | read in the source |
| [docs] | from AMD, Linux, or another project's page |
| [calc] | our arithmetic from the figures above |
| [idea] | untested proposal |

**Files that belong to this guide**

| File | Content |
|---|---|
| `REVIEW-preselect-m3a.md` | reviews of the PC's results (branch `preselect-m3a`), the newest first |
| `ENGINE-OPTIONS.md` | every engine option of `0896688`, its default, and what to expect on this card |
| `mac-output-head-shortlist.txt` | the Mac code behind section 5.5, for reading only |
| `task-test/` | 310 questions and a script that compares the 8-bit, 5-bit and 4-bit files. Start with `README.md` there |
| `delta-net/` | the delta net patch, its tests, and a test of llama.cpp's block kernel. Start with `GUIDE.md` there |

---

## 1. The short version

**Your card has half the compute, half the memory bandwidth and, on PCIe 4.0, half the link speed of the author's.** Since kernels start almost for free now, writing is mostly limited by how many bytes each word reads. Every byte saved is worth twice as much time as on the 9070 XT.

**What changed since December 24**

| Then | Now |
|---|---|
| Starting a kernel cost 2.3 µs, so small steps had to be merged | about 0.4 µs: `replay` starts a whole graph at once. The author's card went from 57 to 73.5 tok/s [author] |
| Nothing had run on this card | writing 40.6 tok/s; the delta net patch reads 6.7% and writes 2.5% faster [card] |
| 4-bit fixed weights looked too inaccurate | the engine supports 5 and 6 bits, and FITQ files that lose less |
| Only one drafted word paid off | up to three, chosen by the engine at each step |
| Stalls in one of three runs | none in 60 answers [author] |

**What I would work on, in this order**

| # | Work | Helps | Possible gain | Changes the text? |
|---:|---|---|---|---|
| 1 | **FITQ with 4 bits against 5 bits, both with the draft head, cache size left open** (3, 5.8) | writing | 4 bits wrote 11% faster in a test with short prompts: 61.9 against 55.7 tok/s [card]. Not measured with long prompts. 5 bits reached **62.9 tok/s at 8K and 65.8 at 32K** [card], against 44.0 with 8 bits and no draft head | a little; both files passed the 310 questions |
| 2 | **Code reviews with 4, 5 and 8 bits** (7) | the choice of the file | on the Mac they showed losses that other tasks didn't show | no |
| 3 | **Compare versions in the Docker image** (8) | every test | the PC's native build uses ROCm 7.15 and writes 10–11% slower [card] | no |
| 4 | **Misses of the first expert layers** (6.1) | writing | unknown, measure the wait first | no |
| 5 | Turns of 256 to 2,048 tokens in long chats, and a plan that knows the link speed (6.2) | agent chats | unknown | no |
| 6 | Expert product for prompts (5.3) | reading | the largest room on paper, hard to reach | last bits |
| 7 | 3-bit experts, as an experiment (5.8) | both | unproven, costs accuracy | yes |

**Tested on the PC and finished** [card]

| Work | Result |
|---|---|
| Both FITQ files on 310 questions, two rounds (5.8) | passed; only the fact questions alone are unclear |
| Our delta net patch (5.2) | passed the quality test and works with `replay`. Reading +6.7%, writing +2 to 3%: keep it |
| Cache size left open with the draft head (3) | two layers ahead, reading only 5–8% slower than without the draft head |
| Preselection for the output layer (5.5) | correct, but it only pays with 8-bit weights and no draft head: +4.3%. No gain with FITQ or with drafts. **Don't build the 2-bit version** |
| Skipping zero inputs (5.4) | +1.1% for about 250 MiB, and the texts change: dropped |
| llama.cpp's block kernel for the delta net (5.2) | 3–15% slower with Nano's 24 heads: dropped |
| Copying whole layers for short turns (6.2) | nearly doubles the wait: dropped |

A word took 24.6 ms at 40.6 tok/s in the first test, and 22.7 ms at 44.0 with `0896688` [card]. **Don't add the gains up:** some overlap. With FITQ weights, for example, the preselection has nothing left to save.

**The lessons from the Mac that matter most here**

1. **Count bytes per word first.** Several of our largest gains in writing came from reading less: smaller fixed weights (+13%, later another +17%) and the preselection for the output layer (+11%).
2. **Profile, and compare each step with its own floor**, not only its share. We had written off one step without testing it. Later it was one of two changes that made reading at 128K 12% faster.
3. **Once the arithmetic is fast, moving and unpacking the data is the limit.**
4. **Test the sizes real prompts have**, in the real program, over a whole session. Several gains from isolated tests disappeared there.
5. **Rounding is a design decision.** Write down how much loss you accept before the first run (section 7).

---

## 2. What to expect

| | RX 9070 XT (author) | RX 9060 XT (yours) |
|---|---|---|
| Compiler target | gfx1201 | **gfx1200** |
| Compute units | 64 | 32 |
| INT8 matrix rate | 389 TOPS | 205 TOPS |
| Memory bandwidth on paper | 640 GB/s | 320 GB/s |
| Infinity Cache / L2 | 64 / 8 MB | 32 / 4 MB |
| RAM to GPU | 52 GB/s measured | about 26 GB/s expected |

**Speeds.** Use the estimates to see if the setup is healthy, not as a promise.

| | Author | You |
|---|---:|---:|
| Writing, no draft head | 74.5 tok/s | **44.0** [card] |
| Writing, draft head | 79.1 | 53.8 at 8K, 55.9 at 32K, 49.2 at 89K [card] |
| Writing, FITQ file | 91.2 | 56.6 with 5 bits, 65.2 with 4 [card] |
| Writing, FITQ 5 bits and draft head | | 62.9 at 8K, 65.8 at 32K, 57.8 at 89K [card] |
| Writing, FITQ 4 bits and draft head | | 61.9, against 55.7 with 5 bits in the same test with short prompts [card] |
| Reading, FITQ 5 bits, at 8K / 32K / 64K | | 1,359 / 1,355 / 1,331; with the draft head 1,252 / 1,281 / 1,258 [card] |
| Reading at 64K, no draft head | 2,662 tok/s | 1,392 [card], native build |
| Reading at 64K, draft head | 2,364 | 1,315–1,345 in the tests with 32K and 128K [card], native build |

- **Compare speeds only within one build.** Most of these come from the Docker image. The PC's native build writes 39.0 tok/s at 8K without a draft head and 47.5 with the 5-bit file. The likely reason is ROCm 7.15, where `replay` brings nothing; the image has 7.2.1 (section 3). Figures with a draft head are medians of three different prompts and vary a lot (61 to 78).
- **`cpu-share=on` is 36% slower here** [card]. Leave it off.
- **Another engine on this card for comparison:** Strata with 4-bit experts reads 1,127–1,144 tok/s and writes 28, or 47–49 with drafts [docs].

### Where a written word goes

What Nano reads for one word, without drafts [calc from the file]:

| Part | MB | ms at 320 GB/s |
|---|---:|---:|
| Fixed 8-bit weights without the output layer | 3,550 | 11.1 |
| **Output layer** | 856 | 2.7 |
| Experts, first matrix | 468 | 1.5 |
| Experts, second matrix | 468 | 1.5 |
| Routers, stored in 32 bits | 176 | 0.6 |
| Everything else, up to the author's 5,890 MB | about 370 | 1.2 |
| **Sum** | **5,890** | **18.4** |

Starting 1,900 kernels adds about 0.8 ms [calc]. The rest of the 24.6 ms is slower starts from RAM, kernels below full bandwidth, and waiting for copies.

**Copies hide less well behind GPU work here.** A missing expert (3.34 MB) takes about 0.13 ms on your link instead of 0.064 ms. The first expert layers miss 8–11 experts per pass [author, older version]. That's 1.0–1.4 ms of copying, and such a layer has only about 0.75 ms of GPU work to hide it [calc]. The author now starts copies earlier and uses both copy engines, but hasn't published new waiting times.

### Where prompt reading goes

| Batch | GPU time per expert layer | Copying the layer's experts | Limit |
|---|---|---|---|
| 4,096 | 80–110 ms | 66 ms | GPU |
| 2,048 | 40–55 ms | 66 ms | **link** |
| 1,024 | 20–28 ms | 66 ms | **link** |
| 512 | 10–14 ms | 66 ms | **link** |

[calc]

- **For long texts, better kernels help** until about 2,200 tok/s. Then copying every expert once per 4,096 tokens becomes the limit.
- **To go beyond that,** more tokens have to share one copy. Another project sends three batches of 4,096 through a layer before it moves on, and copies each missing expert once for 12K tokens [docs: HermesVC]. For the author, batches of 8,192 brought nothing, because the GPU was the limit.
- **For short agent turns, kernels hardly help.** Copying all experts once takes about 1.8 s. The cure there is fewer copies.

---

## 3. First day: Resizable BAR, build, measure

### Resizable BAR comes first

`replay` lets the CPU write launch commands into the GPU's memory. That needs Resizable BAR. **If ROCm reports it as off, `0896688` prints a message and stops** [code].

```sh
grep -H . /sys/class/drm/card*/device/mem_info_vram_total /sys/class/drm/card*/device/mem_info_vis_vram_total
```

Both numbers should be about the same. If the second one is 256 MB, switch on "Above 4G Decoding" and "Resizable BAR" in the BIOS setup, and switch CSM off.

**Two explanations are open for the crash that we reported** in pull request 31. We wrote that the CPU can't write to that memory on gfx1200. The author's explanation is that Resizable BAR was off. One start of the unmodified `0896688` settles it:

| Result | What to do |
|---|---|
| It starts, and the log shows `replay` on | drop our change from pull request 31. The author measured 227 instead of 475 µs for a graph of 160 kernels when the commands are in GPU memory |
| Resizable BAR is on, and it still crashes | open an issue. The author asked for exactly that |
| Resizable BAR can't be switched on | use `replay=off`. Our change from pull request 31 was faster (40.6 against 36.0 tok/s on ROCm 7.2.1 [card]) and still applies. But it only helps if you also remove the new stop in `common/io-engine.cpp` (`common_io_engine_rebar`) |

**This is settled:** the image of the unmodified `0896688` runs on the PC and writes 44.0 tok/s [card]. By its code it would have stopped without Resizable BAR. `replay` works there, too: in the image with our delta net patch, writing is 11% faster than with `replay=off` [card]. Drop our change.

**Stay on ROCm 7.2.1**, the version in the image. On 7.15 `replay` brought nothing: 36.7 against 36.4 [card]. That was with our change that keeps the commands in RAM. **The PC's native build uses 7.15, too,** and writes 10–11% slower than the image (39.0 against 43.3–44.0). That's about the same gap as in our first test (36.7 against 40.6), and `replay` brings nothing there either: 38.98 with it, 38.78 without [card]. So build test versions with 7.2.1.

### Build and start

Put your settings into a file named `.env` in the folder of reveries. Then every command uses them:

```sh
git clone https://github.com/imagilux/reveries.git && cd reveries
cat > .env <<'END'
GPU_TARGETS=gfx1200
MODEL_DIR=/path/to/models
MODEL=nano.gguf
DRAFT=draft-head.gguf
END
docker compose build
docker compose up -d
docker compose down && docker compose run --rm --build test
```

- **The default image is built for the 9070 XT only.** On your card it would leave the GPU out [code]. The tests have their own image and need `GPU_TARGETS` too.
- **The PC has no `docker compose`** [card]. The tests can be built with `docker build --build-arg GPU_TARGETS=gfx1200 --target test -t reveries:test .` and started with `docker run --rm --device /dev/kfd --device /dev/dri reveries:test`.
- **Without `MODEL_DIR` and `MODEL`,** it looks for `./models/model.gguf`. Without `DRAFT`, it runs without a draft head. For one run without it: `DRAFT= docker compose up -d`.
- **Don't set `HSA_OVERRIDE_GFX_VERSION`.** ROCm supports gfx1200 [docs].

### Settings

- **Engine options go into `ENGINE`:** `ENGINE=reveries,fixed-weights=q6 docker compose up -d`. All options, their defaults and thresholds are in `ENGINE-OPTIONS.md`.
- **Fix the context at 262,144.** With this much RAM the plan may pick 524,288, which costs about 185–265 cached experts [calc]. A `compose.override.yml` with only this should do [idea, not run]:

  ```yaml
  services:
    reveries:
      environment:
        LLAMA_ARG_CTX_SIZE: 262144
  ```
- **Leave the rest on `auto` at first.** `cpu-share` should end up off, `replay`, `gemv`, `gemm`, `fuse` and `short-list` on.
- **For comparisons use `tune=off`** and set the choices by hand. The start log prints a line `same as: --io-engine ...`. Save it with every result.
- **Leave the size of the expert cache open, above all with the draft head.** Don't set `--moe-cache-mib`. The draft head needs 1,716 MiB more graphics memory [card], nearly all of it for its own 512 experts [calc]. A size that you set comes first: if it doesn't fit beside two layers, the engine copies only one layer ahead, and reading gets slower. Without a set size it tries two layers first and gives the cache the rest [code].

  | Expert cache, 8-bit weights | Reading with the draft head, against without, at 8K / 32K |
  |---|---|
  | set to 5,807 MiB, a size that fits only without the draft head | −12.6% / −16.6% |
  | set to 4,096 MiB | −7.6% / −9.2% |
  | an earlier test, for which the log names no set size | −6.6% / −4.4% |

  [card, native build, medians of three prompts; the tests ran on different days]

  **With an open size it works** [card, Docker image, 5-bit FITQ file, 262,144 tokens of context, medians of three prompts]. The engine copied two layers ahead in every case:

  | Setup | Cache the engine picks | Reading at 8K / 32K / 64K | Against no draft head |
  |---|---:|---:|---:|
  | no draft head | 6,915 MiB | 1,359 / 1,355 / 1,331 tok/s | |
  | draft head, batches of 512 | 4,624 | 1,252 / 1,281 / 1,258 | −7.9 / −5.4 / −5.5% |
  | draft head, batches of 4,096 | 4,090 | 1,262 / 1,295 / 1,272 | −7.2 / −4.4 / −4.4% |

  **The right size depends on the context, the draft head and the fixed weights,** so don't carry a number over from another setup. With 8-bit weights and the same context, the author's card picked 2,777 MiB with the draft head. Our upper limit of about 3,160 MiB in earlier versions of this guide was calculated for that case and doesn't hold for the 5-bit file. If a comparison needs a set size, start exactly that setup once without it and take the number from the line `same as:`.
- **Set the draft head's batch size yourself** if you start the server without `compose.yml`. The default is the batch size of the model, 4,096 [code]; `compose.yml` sets 512 (`--spec-draft-n-ubatch 512`). With an open cache size it hardly matters: 4,096 reads about 1% faster, 512 writes 1–2% faster [card]. Stay with 512, it leaves more room for the cache. With the cache set to 4,096 MiB, the large batches were slower [card].
- **Measure once with and once without the draft head.** It takes about 2.4 GiB from the expert cache: 2,777 instead of 5,209 MiB on the author's card. That's about 760 experts, and each miss costs you twice as much.

### Check the machine

| Check | How | Expect |
|---|---|---|
| Link | start log, "GB/s from RAM"; `lspci -vv` on the card **and** the bridge above it | about 25–28 GB/s, x16 |
| RAM | `dmidecode -t memory` (needs root) | two modules per channel, all at 3,000 MT/s |
| GPU name | `rocminfo` | gfx1200 |
| Work units | HIP's `multiProcessorCount` | probably 16 |
| Kernels | `docker compose run --rm test` | all pass |
| Kernel limits | `docker compose run --rm test build/bin/test-gpu-options bench` | keep the table, see 5.7 |

If the link shows clearly less than 24 GB/s, look at the slot, BIOS and RAM before any code.

### Prevent stalls

Linux sometimes moves memory that the GPU uses, and the driver then stops all GPU work. The author has solved this: everything in use is locked after loading (`ram-lock`), and 60 answers ran without a single stop [author].

- **It needs one setting on the host:** `sudo sysctl vm.compact_unevictable_allowed=0 vm.compaction_proactiveness=0`. Note the old values first. The setting is lost at the next reboot, so put both lines into a file in `/etc/sysctl.d/` as well. The engine warns at the start if they are wrong.
- **How to check:** this counter should hardly grow while the model writes.

  ```sh
  find /sys/class/kfd/kfd/proc -name evicted_ms -exec grep -H . {} +
  ```

  On the PC this found nothing [card], so the place still has to be found.
- **Only if it still grows:** other engines set `HSA_USERPTR_FOR_PAGED_MEM=0` and `HSA_SVM_FOR_PAGED_MEM=0` [docs]. The driver then owns the memory, and Linux can't move it. This needs a higher `ttm.pages_limit`, because the default allows only half of the RAM and the experts take 47.9 GB. It hasn't been tried with reveries.
- **Keep several GB of RAM free.** Swapping causes the same stops.
- **Keep test files off `/tmp` if it lies in RAM (tmpfs).** On the PC it held 18.6 GiB. That lowers the free memory the engine plans with, and with a full swap some steps took 2–3 times as long [card].

### Record a baseline

Save these for the untouched build, three starts each:

1. Writing speed, 300 and 1,536 tokens, with and without the draft head
2. Reading speed at 512, 2,048, 4,096, 12,500 and 61,000 tokens
3. **An agent session**: 10–20 turns, 200–2,000 new tokens per turn, short replies
4. Speed of the first 64 tokens after a prompt
5. Misses per layer and per token, bytes copied, GPU waiting time

`bench/bench.py` measures 1 and parts of 2. Watch out for these [code]:

- **A second run on the same day and commit overwrites the first.** `card/speed.py` in the delta net folder avoids that and lets two images take turns.
- **It doesn't fix the context for reveries.** Change its line in `bench.py` to `"reveries": ["--io-engine", "reveries", "--ctx-size", "262144"],`. `card/speed.py` then uses it as well.
- **`--cool N` leaves out the reading speed.**
- **"Stopped by the driver: 0.0 s" can also mean that the counter wasn't readable.** Check it once by hand.

---

## 4. A profile you can trust

**You need time per operation, inside the real program.** AMD's profiler crashed on the author's PC. The author built a timer instead: a one-thread kernel writes the GPU clock before every operation [author, issue 9]. It still isn't in the repository. Ask for it, or rebuild it.

**Two things to check with such a timer now:**

- **Does the graph still run through `replay`?** A graph is recorded in pieces of about 512 steps. One step that isn't a kernel, such as a memcpy, keeps its whole piece out, and no log line tells you [code]. So compare the speed with `replay=off`.
- **Compare it with the untimed speed.** The author's first timer made small kernels look 3–4 µs slower than they are.

**What we learned about profiling** [Mac]

- **Turn time into a rate.** Multiply-adds per second against the matrix cores' peak, or GB/s against the memory's peak.
- **Leave a step out and time the rest.** We recorded all steps of one written word and replayed them with one step missing or changed. That showed 0.45 ms that we could win by running steps side by side. The engine now builds such a list itself, so you could do the same with little code [idea].
- **Give every step a floor:** the time to read its bytes at full speed. Only what lies above it can be won.
- **Forecast before you build:** share of time × expected speedup. Our forecasts were right to within a few points when the profile and an isolated benchmark agreed.
- **Profile again after each kernel, and at depth.** Scoring the stored context was 0.3% at 8K and 14% at 196K.

---

## 5. Kernels

### 5.1 Facts to design around

**The matrix cores prefer 8-bit integers.** On the Mac they were faster than 16-bit floats only after we had rounded the weights a second time.

| RDNA4 instruction (16×16 result) | Cycles | Relative rate |
|---|---:|---:|
| 8-bit integer, inner size 16 | 8 | 1× |
| 4-bit integer, inner size 16 | 8 | 1× |
| 4-bit integer, inner size 32 | 8 | 2× |
| FP8 | 8 | 1× |
| FP16 or BF16 | 16 | 0.5× |

[docs: AMD's ISA guide and matrix calculator]

- **MXFP4 fits 8 bits, not 4.** Doubled, its values go up to ±12 [calc].
- **32-bit floats don't run on the matrix cores at all.**
- **A kernel start costs about 0.4 µs with `replay`, 2.1–2.3 µs without** [author]. Merging small steps now saves less, so don't start there.
- **Keep new kernels recordable** [code]:
  - Avoid a stack and spilled registers. Such a kernel still works, but it needs a start packet of its own.
  - Add no memcpy or memset to the graph. Copy with a kernel.
  - Use a fixed launch size. The number of groups is recorded once, so work that varies has to be skipped inside the kernel.
  - All recordings share 16 MiB. What doesn't fit falls back, with only a debug message.
- **Up to 96 vector registers per thread keeps all 16 wave slots of a SIMD unit** [docs]. Print register use with `-Rpass-analysis=kernel-resource-usage`. It's a guide, not a law: one new kernel for this card uses up to 256 registers and still gains.
- **Launches that just fill all wave slots stall.** On the author's card that happens at multiples of 2,048 waves, and about 32 empty waves avoid it. Your card has half the slots, so the point is probably 1,024 [calc].
- **Avoid AMD's library for BF16 products.** One of its kernels gives wrong numbers at times on gfx1201 [docs]. The engine uses its own from 17 tokens on.

### 5.2 The delta net

Nano updates its state three times per token, with 128 rows and **64** columns. llama.cpp pads this to 128 columns and treats every update as a token of its own, each with a decay and an output that nobody uses. That is still so in `0896688` [code].

**Our patch fixes this, and it works on your card:** reading +6.7%, writing +2.5% in the mode "skip" [card]. The current version is `delta-net/delta-net.patch`, the same as in our pull request 30. It applies to `0896688`, and `replay` records its kernels [card]. `GUIDE.md` in that folder has all the steps.

**Is the patch the best way? Yes, as far as we know.** llama.cpp also has a kernel that takes 16 updates at once on the matrix cores. We expected it to read faster. The PC tested it on the unmodified engine with `block-kernel.diff` [card]:

| Heads | Block kernel against the ordinary one, from 64 tokens on |
|---|---|
| 16 | 6–46% faster |
| **24, like Nano** | **3–15% slower** |

Its results were correct. It also needs the full state of 128 columns, twice what our patch computes. **So stop working on it for Nano.**

**The quality test is passed** [card]. On 72,000 tokens with a perplexity of 14, the mode "skip" costs 0.0002 nats per token (range: −0.0011 to +0.0016, limit 0.005).

**What it brings with the fastest setup** (5-bit file and draft head) [card, medians of three prompts]: writing 62.9 → 64.4 tok/s at 8K, 65.8 → 67.2 at 32K and 57.8 → 59.5 at 89K, so 2 to 3%.

**The author won't merge the patch as it is,** for three reasons: it changes how a chat's state is stored, also with `--io-engine genesis`; with Vulkan these layers would run on the CPU; and the repository should have no files for a single card.

**A version that avoids these reasons** [idea, checked against the code]:

1. **Keep the state at 128 × 128**, so saved chats, Vulkan and `genesis` stay as they are.
2. **Pass two hints with the operation:** the number of live columns (64) and the updates per token (3). A backend that ignores them still computes the right result.
3. **Set the hints only with `--io-engine reveries`.**
4. **Compute only the 64 live columns.** Apply the decay in the first update and compute the output after the third, as our patch does.
5. **The skipped columns stay zero** if the state is written straight into the cache, because the cache is cleared at the start. Otherwise, write the zeros.
6. **Leave out** the scripts, the documents and the Metal part. Tests must ignore the outputs of the first two updates of a token.

It gives up about 25 MB per chat.

**What's left around it** [code]: normalization and gates are separate steps, and so are the copies around the convolution. With cheap kernel starts they cost less than before. Profile first.

### 5.3 Experts while reading

**The rate says there is a lot of room. The tests say it's hard to reach.**

The author's expert products take 367 ms per batch of 4,096, or 0.09 ms per token. Twice that is 0.18 ms for your card [calc]. The newest Strata kernel for this card, with 3-bit experts, needs 0.114 + 0.066 = 0.18 ms [docs]. **So reveries is probably not behind, and the "4 times faster" in that project was measured against a slow start.**

The author tried other tile sizes, thread counts and schedules, and nothing was more than 1% better in the model. Check these in order:

1. **Memory traffic.** Per layer and batch I count 3.6 GB: 1.7 GB of weights, and 1.3 GB to write the first product's output as 32-bit floats and read it back [calc].
   - **Idea:** apply the activation and round to 8 bits when the first product **stores** its output, not when the second one loads it. The code still does it at the load [code]. Strata's new kernel does it at the store.
2. **Work per expert.** On average an expert gets 80 tokens of a batch of 4,096, but only 10 of a batch of 512. In our prompts 68 of 512 experts got no token, 150 got 1 to 16, and the largest usually about 1,750, at most 3,942 [Mac]. Benchmark 3, 10, 27, 80, 500 and 2,000 tokens.
3. **Unpacking.** Each 4-bit value goes through a 16-entry table. Decoding two at a time made our kernel 12–28% faster [Mac].

### 5.4 Experts while writing

Experts are about 16% of the bytes per word. They still use llama.cpp's own kernel, one wave per row [code]. The author's profile put the first matrix at 75% and the second at 86% of the possible speed.

**Skipping zero inputs in the second matrix: tested, not worth it** [card]. The activation before it sets most values to exactly zero: 89% in the experts, 55% in the shared experts, 58–86% in the four layers without experts. A column whose input is zero doesn't have to be read.

- **The test:** 13 shared and dense matrices with at least 60% zeros, their exact 8-bit values stored by column.
- **The result:** 0.28 ms less per word (+1.1%). The limit set beforehand was 0.3 ms. It takes about 250 MiB of graphics memory, and at temperature 0 all 9 texts came out differently, because the sums are added up in another order.
- **Why the forecast of 0.74 ms was wrong:** a separate test program had read short pieces at 397–414 GB/s, more than the card's memory can deliver. In the model it was 260 GB/s, and the ordinary kernel reads at 293–305.
- **It can't help with FITQ,** because `fixed-weights` changes the same matrices.
- **The paged experts weren't tested.** They have more to skip, about 370 MB per word [calc]. But the new layout would also be needed in RAM, in the cache and in the prompt kernel. Other projects report between 1.7% and 15% [docs]. After this result I'd leave it.

**Also worth one test each** [idea]:

- **Experts that both tokens of a pass use.** On the Mac two words shared 3.2 to 3.5 of 10 experts. Reading those once, together with a new layout, gave +2% with drafts. About two thirds of that came from the sharing. Your card's cache may already catch the second read, so measure first.
- **Loads first, then decode.** Loading a block ahead gave us 0.09 ms per word at 8K and 0.07 at 32K. That's small, and in whole runs with drafts it didn't show.
- **Overlap.** `replay` waits for each kernel before it starts the next [code]. A layer's experts don't need the result of its delta net or attention. On the Mac, running the paged experts beside those gave 2.5%. Some arrangements gained and others lost, and a mistake in the order can stay hidden, so test it hard.

### 5.5 The output layer: read 200 MB instead of 856

**On the Mac this was one of the largest gains. On this card it only pays with 8-bit weights and without a draft head.** Choosing a word only needs the scores near the best one. Still, the GPU multiplies all 262,144 rows for every word [code: `build_lora_mm(model.output, x)`]. The option `short-list` only shortens the list on the CPU afterwards.

**How it works**

1. **When loading,** make a copy of the output layer with 2 bits per weight (203 MB). Before rounding, every row goes through a fixed rotation. That spreads the rounding error evenly, so it can be predicted for each row.
2. **For each word,** score all rows with the 2-bit copy.
3. **Compute the exact score of the best candidate.** From that follows how low a score may be and still matter. In llama.cpp's default order, min-p comes before temperature. Then the limit is 3.0 below the best with min-p 0.05 and 5.3 with 0.005, at every temperature. **The Mac code multiplies this by the temperature, because its engine works in the other order. Don't copy that part.**
4. **Collect all rows** whose rough score plus 7 times its expected error reaches that limit.
5. **Compute exact scores for those rows only,** with the same arithmetic as before. Usually that's a few to a few hundred rows.
6. **If the list is too long** (over 4,096 rows on the Mac), use the full layer for this word.

**What it brought** [Mac]: writing 47.8 → 53.0 tok/s, with drafts 57.6 → 63.6, with the same bits for every word that can be chosen.

**What it could bring here** [calc]: about 650 MB less per word, so 2 ms on your card and 1 ms on the author's. It costs 203 MB of graphics memory, the room of about 60 experts. With a 5-bit FITQ file the layer is already down to about 500 MB, and at most 0.9 ms remains.

**On this card** [card], branch `preselect-m3a`, with a 4-bit copy (403 MB) and native build:

| Setup | Writing |
|---|---|
| 8 bits | **+4.3%**, about 1.1 ms per word, with the same bits |
| 8 bits and draft head | −0.5 to −2.0%, within the noise |
| FITQ, 5 bits | +0.2%, within the noise |
| FITQ, 4 bits | −1.5% |

- **So leave it off for FITQ and for drafts, and with that for the fastest setup.** With FITQ the layer is already about as small as the copy. With drafts, one pass over the layer serves several words.
- **The code is right now.** The check mode also finds missing words: none among 25,685 rows that had to be there, in 10,373 positions. The margin is 7, the sampler check follows the order of the samplers, and the copy is made while loading, in 7–9 s.
- **With llama.cpp's default top-p of 0.95 it stays off.** It needs temperature 0, or top-p 1.0 with min-p of at least 0.05.
- **The engine's memory plan doesn't count the copy** (about 390 MiB) [card]. It comes out of the reserve, which is 1 GiB, or 640 MiB if you set the cache size yourself [code]. Fix that before anyone else uses it.
- **The full layer as a fallback works** [card], in the PC's own build and switched off by default. Forced on for every word, it gave the same text as the full layer, with 8 bits and with FITQ, in one test text each. Without it, the text came out different or broken. The chat's cache needs no rollback.
- **But it runs on the CPU and takes 1.67 s per word** [card]. With a 2-bit copy, 20 of 512 lists were too long, so it would cost about 65 ms per word on average [calc]. A longer list of 32,768 rows would avoid that. The code for it exists but is untested.

**Stop here, and don't build the 2-bit copy.** It could bring about 3.5% with a 5-bit file and no draft head [calc]. The draft head brings 13 to 29% with the same file [card], and with it the preselection saves nothing.

**What to watch**

- **It's complete by statistics, not by proof.** The worst of 5,088 positions needed a margin of 4.9, and we use 7. Build a check mode that runs the full layer beside it. Ours compared 9,033 rows on 10 texts and found no missing word and no different bit. In 33 passes the list was too long and the full layer ran.
- **It must know the sampler.** It works for temperature 0 and when min-p comes first. llama.cpp's default starts with top-k 40; then the list is only complete if at least 40 exact scores lie above the limit. **Use the full layer** for these cases: a forced end of the reasoning, logit bias, mirostat, any active sampler before top-k or min-p, and whenever a client asks for probabilities. `common/short-list.h` and `common_sampler_sample` in `common/sampling.cpp` have most of these checks. Only the request for probabilities is not among them.
- **Tool calls and JSON output can use the list.** llama.cpp first chooses a word from it and then checks the word against the grammar. Only if the grammar rejects the word does it choose again from all words. So keep the input of the output layer until the word is chosen, and run the full layer after a rejection [code].
- **Passes of several words need it for each row.**
- **The last step has a variable size.** Launch a fixed number of waves and let them stop at the end of the list, so that `replay` can record it.

The Mac code is in `mac-output-head-shortlist.txt`, with the rotation, the rounding and all kernels.

**As a contribution** it's general and changes no answers, but it needs a setup where it pays: an 8-bit output layer and no draft head.

**A small one beside it:** the routers are stored in 32 bits, but their values fit 16-bit BF16 exactly [Mac]. Reading them as BF16 saves 88 MB per word, about 0.3 ms, for 88 MB of graphics memory. Check with your file that every value survives.

### 5.6 Rounding without losing quality

| Situation | What worked [Mac] |
|---|---|
| Large values lose accuracy in 16 bits | **Split into a 16-bit part and the 16-bit rest**, two products |
| Values too large or too small for the format | **Multiply by a power of two first.** That's exact |
| Choosing a weight format | **Scan the real weights.** All expert blocks fit BF16 exactly, 0.64% don't fit FP16. For Q8_0 it's the other way round |
| Long sums | The sum can lose more than the products |
| 8-bit activations | **The number of scales sets the speed and the loss.** Our fast version had to round the weights a second time. With all products in 8 bits it missed our rule. With the experts and the three most sensitive products left in 16 bits it passed, for +11% instead of +20% reading |
| Several modes | Choose by batch size only, **never by how many tokens one expert got**. Otherwise a token's result depends on its neighbours |

**The three sensitive products** were the delta net's output, the second matrix of the shared experts, and the projection after the experts. If you ever need accuracy back, start there.

**Selection is the sensitive part.** For any kernel that ranks something, count changed picks, not only the size of the error. With plain 16-bit scores, 31 of 64 test rows picked other context entries [Mac].

**Passes of 1 to 16 tokens give the same bits as single tokens now** [author]. Keep that promise in every new kernel, or drafts will change answers.

### 5.7 How to develop a kernel

1. **Test the matrix cores alone**, for each type and shape you might use. Every later number is a share of this peak.
2. **Write a small program around the kernel**, with real tensor shapes and real token counts per expert. **If it reads faster than the memory can (320 GB/s), it measures the cache.** That's how the forecast for the zero inputs went wrong (5.4).
3. **Compare against 64-bit math**, not only against the old kernel.
4. **Sweep, don't reason.** Making one tile dimension twice as large made one version nearly three times slower.
5. **Look for chains of load, store, load.** Our attention kernel probably waited for each load, eight times in a row. Loading everything before the first store made it 1.3–1.4 times as fast with the same bits, and reading as a whole gained about 2% [Mac]. In your disassembly, look for waits between loads and stores inside the inner loop.
6. **Loading the next tile during the current product was 29–31% slower** for us. It sounds good, so measure it.
7. **Find the size below which the old kernel is faster,** and keep the old one there. The engine's limits come from the 9070 XT, so repeat its sweep (`test-gpu-options bench`) for 16 unit pairs.
8. **Test odd sizes:** 1, 2, 3, 17, 100, 192, 3,903, 4,095.
9. **Prove that the new kernel ran.** Count calls and fail the test if there are none. `test-backend-ops` counts an unsupported operation as passed.
10. **Break the kernel on purpose** and check that a test fails.
11. **The same reply doesn't prove the same bits.** Three times we had a kernel with other bits and an identical reply. Compare the scores of many words after a long prompt.
12. **Keep the old path behind a switch.**

### 5.8 Fewer bits

**For the fixed weights: yes, and it's the largest step you can take without writing code.**

| `fixed-weights` | On the GPU | Same best word as 16-bit weights | KL | Author writes | Author reads |
|---|---:|---:|---:|---:|---:|
| `file` (8 bits) | 4,201 MiB | 98.5% | 0.0022 | 76.3 tok/s | 2,530 tok/s |
| `q6` | 3,293 | 98.0% | 0.0040 | 86.4 | 2,130 |
| `q5` | 2,796 | 96.8% | 0.0100 | 91.5 | 2,460 |
| **FITQ, 5 bits on average** | 2,487 | 97.8% | 0.0044 | 93.7 | not published |
| FITQ, 4 bits on average | 1,997 | 96.8% | 0.0089 | 102.3 | not published |

[author, issue 5]

- **On your card** [card]: writing 44.0 → 56.6 tok/s with 5 bits and 65.2 with 4 bits. Reading stays the same. With 4 bits the cache misses 10% instead of 15% of the experts.
- **Accuracy on 614,000 tokens** [card]: +0.0010 nats per word with 5 bits, +0.0028 with 4 bits. Both pass our limit of 0.005.
- **310 questions, two rounds, no draft head** [card]:

  | File | Right, of 620 | Loss against 8 bits (95% range) | Writing |
  |---|---:|---:|---:|
  | 8 bits | 460 | | 42.1 tok/s |
  | FITQ, 5 bits | 450 | 1.6 points (−0.3 to 3.7) | 53.8 |
  | FITQ, 4 bits | 456 | 0.6 points (−1.6 to 2.7) | 59.1 |

  **By the rule in `task-test/`, both are good enough.** The difference between 5 and 4 bits is noise. The 100 fact questions alone are unclear for both, with an upper end of 6.0 and 5.5 points. So for facts, keep the larger file until the code reviews are done.
- **On the Mac, plain rounding failed our accuracy rule, and that includes 6 bits.** Plain 6 bits missed it narrowly (+0.0039 nats per word, upper end 0.0056, limit 0.005). It passed with five kinds of sensitive matrices left in 8 bits. Plain 5 bits missed it too. Values chosen to fit the model's real inputs passed with 5 bits (+0.0029).
- **4 bits on the Mac, as of 2026-12-31, when the test was still running** [Mac]: our own 4-bit rounding misses the accuracy rule (+0.0084). On six finished task sets it is 0.3 points behind the 5-bit file, with a range from 2.6 ahead to 3.3 behind, so no loss shows. Code reviews are the weak spot: 21% of the known defects instead of 26%, after one round (range: 4 points ahead to 14 behind). FITQ with 4 bits lost only a third as much per word on the PC's texts, and it passed the 310 questions there.
- **So go for FITQ, and treat `q6` as a quick speed test.** Don't assume that `q6` is the safe choice. We rounded from the 8-bit file, so reveries' `q6` can differ. It has to pass the same test.
- **`q6` reads 16% slower** for the author, and about 3% slower on your card, where it writes about 13% faster [card].
- **How to make the file:** `llama-fitq`, see the README. It took about an hour and a half for both files on the PC [card]. Give it texts like the ones you work with, about 80,000 tokens, and keep other texts for the test.
- **Code reviews are still open** (section 7). Do them before you settle on a file.

**For the experts: only as an experiment.**

- **FITQ experts don't work in reveries.** The tool doesn't make them, and the GPU kernels don't accept them [code]. Waiting for that would mean waiting for new kernels.
- **3-bit files (GSQ-RCO, IQ3_S or IQ3_XXS from ISTA) should load** [code, not run]. They would use llama.cpp's kernels. These files mix types from layer to layer. The expert cache can only share places between layers of the same type, so it splits up and loses part of the memory it borrows.
- **The published gains come from another engine.** One person measured 53 tok/s writing and up to 2,210 reading on an RX 9060 XT with Strata, against 28 and 1,127 for 4 bits from someone else [docs]. reveries already writes 40 with 4 bits. The one test of both files on the same PC, an RX 7900 XTX with the engine Pyroclast, first found no difference in writing; faster CPU code later put 3 bits ahead [docs].
- **For reveries I'd expect little:** about 0.5 ms less reading per word, and a quarter more experts in the cache [calc].
- **The price:** a KL divergence of 0.035 instead of 0.0017 [docs].
- **2 bits:** no. Our file with two-bit experts kept up with the API in programming tasks, but did worse in code reviews and in short questions about facts (section 7) [Mac].

---

## 6. The expert cache and copies

### 6.1 Hide the misses of the first layers

**What the code does now** [code]: a small kernel inside the graph hands the chosen experts to the CPU, which starts the copies at once on both copy engines. Meanwhile the layer's delta net or attention runs. The engine can also guess experts one layer ahead, but **that part still skips Nano**.

1. **Measure first.** The engine keeps the average misses per layer (`guess.missing`) but never prints them. Print them, and add a timer for the wait.
2. **Guess one expert layer further ahead, but only for the first layers.** This needs new code, and the very first expert layer needs its own trigger.
   - For all layers, the author gained nothing, and on our Mac guessing cost more than it saved.
   - Your waits are longer and only a few layers would pay for guessing, so it's worth one test.
3. **Start copies during the draft step** [idea]. First check in a trace whether a token predicts its experts in the first layers.

**Let the CPU compute missing experts?** Your 5900X could read an expert from RAM about as fast as the link copies it [calc]. Other projects report between nothing and 10% at PCIe 4.0 x16 [docs]. Testing it takes one start: `cpu-share=on`. Compare writing only.

Keeping the first layers' experts longer doesn't help: they rarely use the same expert again soon [author].

### 6.2 Short prompts

**A continuing chat waits about 1 s per turn** [card]. Each turn reads only the last answer and the new message: about 270 tokens took 1.0 s until the first word, 521 took 1.2 s. The 3.0 to 4.8 s in an earlier test came from requests that shared a 60K start and then differed. These chats had at most 1,607 tokens.

**In a long chat it's the same** [card]: with a history of 64,000 tokens, five turns read only their 21 to 148 new tokens and answered after 0.28 to 1.11 s. Reading the document at the start took 51 s. Longer turns weren't tested there.

**What the code does now** [code]: from 2,048 tokens on, it copies all experts of the next layer while the GPU computes the current one. Below that, a layer first chooses its experts, and the missing ones are copied while the rest of the layer runs.

1. **Test longer turns in a chat of 60K or more,** as tool results cause them: 256, 512, 1,024 and 2,048 tokens. Note `prompt_n` and the wait, how many different experts each layer uses, and how long the GPU waits.
2. **Find out why the last answer is read again** [idea]. The model has just written it. Perhaps the text that comes back differs from what it wrote, for example because the thinking sits in a field of its own. With long answers this would be the largest part of the wait.
3. **Leave copying whole layers at 2,048 tokens and more** [card]. The PC's own build has a setting for the limit, `prefetch-prompt-min`. Where a lower limit took effect, the wait grew: from about 1.0 to 1.7–1.8 s for 265 tokens (limit 256), and from 1.2 to 1.7 s for 525 (limit 256 or 512).
4. **Test `cpu-share=on` for short turns** (writing gets 36% slower with it [card]). Long prompts still copy ahead with it now. Prompts up to a limit run their experts on the CPU. A trial at the start picks that limit, so leave `tune` on for this test. With `tune=off`, all prompts of up to 512 tokens use the CPU.
5. **Keep experts that prompts use often**, if the log shows clear favourites.

**The plan still ignores the link speed** when it picks batch size, layers ahead and cache size, although the engine measures it at the start [code]. Using it there would help everyone with a slower link, and it fits the author's rules.

### 6.3 What our cache lessons mean here

reveries already ranks experts by how often they were used recently, so don't expect our gain from a better rule. What carries over [Mac]:

- **Record, then simulate.** `LLAMA_MOE_CACHE_TRACE=<file>` records which experts are used. The file needs a folder that the container can write to. For new rules, write a small simulator that reads the recording: ours tested a rule in seconds. `read_trace` in llama.cpp's `scripts/moe-cache-tune.py` shows the format. The script itself can't replay a recording.
- **Count misses while writing separately.** Our overall hit rate looked like 99.5% while writing missed 13 experts per token.
- **Know what more cache is worth.** Make the curve for your PC. Then you can judge everything that costs graphics memory, such as the draft head or the 2-bit output layer.

The cache at 262,144 tokens on the author's card, which should be about the same for you [author, calc]:

| Setup | Experts on the GPU, of 14,336 |
|---|---:|
| no draft head | about 3,060 |
| draft head | about 2,300 |
| FITQ | about 3,590 |
| FITQ and draft head | about 2,830 |

### 6.4 Time on the CPU between tokens

Mostly solved by `short-list` and by uploads that no longer wait. **Set your sampler so that it applies:** it's off with a logit bias, with mirostat, or if penalties or top-p act before top-k or min-p [code]. On the Mac, top-p, top-k or penalties cost 10–20% of the writing speed without drafts, mostly because the full output layer had to run again. With drafts, top-p cost over 20%, and penalties switched the drafts off. Measure with your real settings, not at temperature 0.

### 6.5 Long chats

**Picking the context entries is the part that grows.** On the Mac, reading fell from 1,470 to 1,308 tok/s between 8K and 128K, and nearly all of it came from scoring and picking.

- **Read each row of scores only once.** Our old kernel read it three to four times. The new one looks at every 8th or 16th entry, sets a cutoff that slightly too many entries pass, and finds the exact limit among those. The same entries are chosen, and the picking alone is three times as fast at 128K. Together with a second change, reading there got about 12% faster [Mac]. HermesVC had the same idea and went from 302 to 85 ms per batch for scoring and picking [docs]. **The engine already works this way** [code: `kv-paging.cu`, from line 805]: it samples the scores, sets a cutoff 5 deviations above the expected rank and filters once. So there is nothing to port. On the PC, reading didn't get slower up to the 128K test: 1,384 tok/s at 32K and 1,399 there [card].
- **Move the context copies to the second queue.** While a prompt is read, they still run on the main queue, and the GPU waits [code]. The gain is under 1% at 61K and about 2–4% at 262K [calc].
- **Profile at 200K or more** before you choose a kernel for long chats.

### 6.6 Refilling the cache after a prompt

Long prompts still empty the borrowed part of the cache. Refilling it early saves at most about 0.2 s per reply [calc]. It only matters for many very short replies.

---

## 7. Keeping the quality

**First sort every change into one of two groups.**

**A. It shouldn't change any number:** cache rules, copy order, the output preselection, overlapping kernels. Test: the same scores for many words, bit for bit, also after a long prompt and with drafts.

**B. It changes rounding:** new kernels, new number formats, fewer bits. Text comparison doesn't work here, because one different last bit can change the text later without making it worse.

**How to judge group B**

1. **Measure how likely known text is** under both versions, token by token, and compute a 95% interval for the difference. We used 300,000 to 360,000 tokens. A test with 7,000 gave a false alarm.
2. **Use normal text that the model didn't write.** Its perplexity should be somewhere around 2 to 8. If the model already knows the text, nothing can get worse.
3. **Write the rule down before the first run.** Ours: the whole interval must stay below a loss of 0.005 nats per token. Also write what happens if the result is unclear.
4. **Add a noise arm:** the old kernel with some values changed in the last bit. That shows what "no change" looks like.
5. **Don't use KL divergence as the verdict.** In this model tiny differences grow until other experts are chosen. llama.cpp already differs from itself by 0.0017 with another batch size [author]. KL is fine for ranking formats.
6. **Test combinations.** Our mixed 6/8-bit file and the 8-bit reading each passed. Together they cost slightly more than the sum of both, all of it in one prose text.
7. **For ranking steps, count changed choices.**

**Then test on tasks.** Loss per token didn't predict them well [Mac]:

- **The file of the first comparison:** two-bit experts, which alone cost 0.058 nats per token, twelve times our limit. It also had 5-bit fixed weights and read with 8-bit numbers, so we can't say which part caused what.
- **As good as Mistral's API:** programming tasks (14 of 18 for both) and Django bugs (16 of 16 for both).
- **Worse:** code reviews. In 46 reviews the local file found 26% of the known defects, the API 36% (range of the difference: 3.5 to 16.6 points). A first comparison had shown the same direction (0.43 against 0.54).
- **Also worse:** short questions about well-known subjects (42 against 50 of 100) and knowledge questions (168 against 175 and 180 of 210).
- **No loss visible:** SQL, science questions and competition math.

**So use reviews and fact questions as your first alarm,** and coding tasks as the final check. **`task-test/` has 310 knowledge and fact questions with a script** that asks, scores and compares, and can be stopped at any time. Plan two rounds: with one, the API already looked different from itself. **Both FITQ files have passed it** (5.8). The preselection gave identical answers to all 127 questions that both runs reached, as an exact method should, so it needs no second round.

**Never wait for "significant" with more and more data.** Fix the amount first, look once.

---

## 8. Measuring speed

- **Alternate old and new:** A B B A. Between blocks of runs on one day, our results moved by up to 8%.
- **For small gains, switch within one process.** Give the model a fixed text and change the kernel from word to word. We could prove a gain of 0.09 ms per word that way (interval 0.08 to 0.10). Separate runs couldn't show it. Add a control with a switch that does nothing.
- **The first run of a round is often slow,** up to 7% for us. Drop it, or let both versions start a round equally often.
- **Mind the heat.** Runs without pauses read up to 6% slower on the Mac, probably from heat. The author lets the card cool below 55 °C.
- **Compare drafts over many texts.** Going from one drafted word to up to three gave us 17% on tool calls and 3% on mixed text.
- **Test sessions, not only prompts.**
- **Log with every run:** commit, the line `same as: --io-engine`, link speed, clocks, temperature, graphics memory, free RAM, swap, `evicted_ms`.
- **Compare in the Docker image.** Build test versions there as well. The PC measured the preselection and the zero inputs only in its native build, which is 10–11% slower (section 3), so the percentages can differ in the image.
- **One job on the GPU at a time.**
- **Test old verdicts again when the base changes.** The author's advice on drafts reversed within a week, because each pass got faster.

---

## 9. When speed suddenly halves

On the Mac, 3% more cache halved the writing speed. We went through five wrong explanations before we found the cause, a limit on pinned memory. **What would have found it sooner:**

1. **From the first slow run, log every memory counter of the whole system**, not only your program's.
2. **A sudden factor of two means a limit, not gradual pressure.** List every limit near the point where it starts.
3. **Move one limit and see if the threshold moves with it.** That was our proof.
4. **Search other projects for the symptom.** Two had already found it.

**The likely suspects on your PC**

| Cause | Sign | What to try |
|---|---|---|
| `replay` didn't take the graph | writing slower by a tenth or more | compare with `replay=off`, and look for a new step that isn't a kernel. The log doesn't show those |
| An operation runs on the CPU | one layer type is very slow | `card/where.sh`: it must print only `ROCm0` |
| Linux moves pinned memory | `evicted_ms` jumps | the settings in section 3 |
| Linux swaps or reclaims memory | swap activity | keep more RAM free |
| Graphics memory is full and buffers move to RAM | lower speed after opening a browser | log graphics memory and GTT use |

---

## 10. Already tried, don't repeat

**By the author, on the 9070 XT**

| Idea | Result |
|---|---|
| A high-priority or third copy queue | much slower |
| GPU looks up its own experts, for Nano | 15.7 instead of 13.2 ms per token |
| Keeping first layers' experts longer | no change |
| Guessing one expert layer further ahead, all layers | no gain |
| Batches of 8,192 | no gain; the GPU is the limit |
| Other tile sizes for experts in prompts | within 1% |
| More waves or rows per wave for MXFP4 experts | slower |
| Context scores with 16 bits only | faster, but changes picks |
| Preferring cached experts (`cache-routing`) | changes 6% of Nano's top words |
| Draft head's experts partly in RAM | slower: 72.9 against 74.8 tok/s |
| Fixed weights in plain 4 bits (Q4_K) | 93.7% same best word against the 8-bit file |
| Dropping weak drafts below a fixed limit | slower |
| Launch commands in RAM | 475 instead of 227 µs per graph of 160 kernels |

**Settled since the first version of this guide:** drafting up to three words pays off now, the `gemv` limits for two tokens exist, and the slow rows of 256 and 512 are fixed. A 4-bit draft head would save only about 0.4 ms, because the head scores just 28% of the words now [calc].

**By the PC, on this card** [card]

| Idea | Result |
|---|---|
| llama.cpp's block kernel for the delta net | 3–15% slower with Nano's 24 heads |
| Skipping zero inputs in shared and dense matrices | +1.1%, about 250 MiB, other texts |
| Preselection with FITQ or with the draft head | no gain |
| Copying whole layers below 2,048 tokens | nearly twice the wait |
| Larger `--spec-draft-n-ubatch` (2,048 or 4,096) | with the cache set to 4,096 MiB: the draft head reads 25–28% faster, but then only one layer fits ahead, so slower overall. With an open size hardly any difference: reading +1%, writing −1 to −2% |
| Overflow fallback for the preselection on the CPU | correct, but 1.67 s per word |
| Draft head without its own pass over the prompt | accepted drafts fall from 90% to 35–48%, writing 25% slower |
| Leaving the draft head out of the memory plan | the draft model doesn't load |
| `cpu-share=on` | writing 36% slower |

**By us, on the Mac**

| Idea | Result |
|---|---|
| Loading experts early on a guess, all layers | 2% slower |
| Always drafting two words | 3.5% slower (simulated). Two only when the first is very likely: faster |
| Drafts copied from the chat | about +3% alone (simulated). Together with a second drafted word, +8% on tool calls. The engine has them (`draft-copy`), so keep them on |
| Removing dead units | 2% are dead, would save about 0.4% of the bytes per written word [calc] |
| All products with 8-bit activations and rounded weights | +20% reading, missed our accuracy rule |
| Larger batches than 4,096 | no gain |
| Decoding busy experts once into memory | pays only from about 600 tokens per expert (measured with two-bit experts) |
| Merging the activation into the product before it, while writing | no gain |

Results that depend on the balance between link and GPU can turn out differently for you. Guessing for the first layers is the clearest case.

---

## 11. Getting changes merged

**Our two pull requests were closed without merging,** both with friendly and clear answers. What the author wants, judging by them:

- **`--io-engine genesis` stays exactly like llama.cpp.**
- **Saved chats keep loading, and Vulkan keeps working.**
- **Nothing for a single card or model:** no folders, scripts, documents or settings.
- **One path instead of two,** if the better one works for everybody with the right setup.

**Reports are welcome.** The check for Resizable BAR came from our pull request 31, and the author has no RX 9060 XT.

**What could fit, in this order**

1. **An issue with your results for `0896688`** with Resizable BAR on: speeds, the `same as:` line, link speed, and the table from `test-gpu-options bench`.
2. **The preselection for the output layer** (5.5): general, no answer changes. It only pays with an 8-bit output layer and no draft head, so say that.
3. **A plan that uses the link speed** (6.2): general.
4. **The delta net with hints instead of a new state layout** (5.2).
5. **Printing the misses per layer** (6.1): small.

**Ask in an issue before you build 2 or 4.** All commits are the author's, and they follow a clear idea of what the project should be.

- **New kernels** go into `engine/`. Changes to existing files go into the single `llama.cpp.patch`, which must apply without fuzz.
- **New options** default to `auto`, decide from the hardware, and log why.
- **Commit messages** give before and after, the card and the model, and say whether answers change.

**Into llama.cpp:** the delta net kernel and Nano's model code belong there. So does switching on the block kernel for this card generation: with 16 heads it was 6–46% faster on this card [card]. llama.cpp requires AI help to be disclosed in pull requests, so settle that before you open one.

---

## 12. A plan with stopping points

| Step | Done when | Stop or change course if |
|---|---|---|
| 1. Resizable BAR, unmodified `0896688` | it starts, and `replay` works [card]. Open: reveries' own tests pass | it crashes with Resizable BAR on: open an issue, use `replay=off` for now |
| 2. Baseline, with and without the draft head | three starts within 4% | `evicted_ms` keeps growing, or the link is under 24 GB/s |
| 3. FITQ files with the draft head, cache size left open | speed, quality rule and 310 questions: passed [card]. Open: 4 bits with the draft head and long prompts, then code reviews | reviews get worse: take the next larger file |
| 4. Preselection for the output layer | done [card]: correct, +4.3% with 8 bits and no draft head | leave it off with FITQ or drafts; no 2-bit copy |
| 5. Print misses and waits per layer | you know the wait per pass | under 2 ms: skip the guessing |
| 6. Delta net | the patch passes the quality rule and works with `replay` [card]. Open: the version with hints, with accepted and rejected drafts | the block kernel is out: slower with 24 heads [card] |
| 7. Skipping zero inputs | done [card]: 0.28 ms per word, dropped | |
| 8. Short turns | 0.3–1.1 s for up to 148 new tokens in a chat of 64K [card]. Open: turns of 256 to 2,048 tokens there | the GPU hardly waits |
| 9. Experts while reading | you know what limits them | memory traffic explains nearly all of the time |
| 10. 3-bit experts | a decision, with reviews and fact questions tested | the cache splits up and writing isn't faster |

---

## 13. What I couldn't check

**Only the PC can answer these.** With the answers, I can replace estimates in this guide:

- The line `same as: --io-engine ...` and the link speed from the start log
- Whether a native build with ROCm 7.2.1 is as fast as the image
- How long a turn of 256 to 2,048 tokens takes in a long chat
- Writing speed of the 4-bit file with the draft head and long prompts
- Code reviews with the 5-bit and 4-bit files

**Not verified:**

- All gains marked [calc] scale the author's figures or count bytes. Real kernels don't always reach the full bandwidth.
- The PC's results come from its log. I read the log and the first patch, but didn't repeat anything. The answers to the 310 questions aren't on the branch, so I couldn't recompute that table.
- Whether 3-bit files really load in reveries.
- The commands come from the source and the README. I didn't run them.
