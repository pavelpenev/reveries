# Nano's delta net on the RX 9060 XT

Updated 2026-12-29 for reveries `0896688` (llama.cpp b13449). For the agent that works on reveries on the PC. It belongs to section 5.2 of `../GUIDE.md`.

**Where things stand:** our patch runs on the card. It reads 6.7% and writes 2.5% faster [card]. It applies to `0896688` without changes. Three things are still open:

1. Is the quality the same? The first test couldn't show a loss (step 3).
2. Do its kernels work with `replay`, the new way of starting kernels? By the code they do (step 4).
3. Is llama.cpp's block kernel faster for reading? It's switched off for this card, and a small patch switches it on (step 5).

How sure each statement is:

| Mark | Meaning |
|---|---|
| [card] | measured on the RX 9060 XT, from our pull request 30 |
| [Mac] | measured on an M5 Pro |
| [offline] | compiled for gfx1200 with clang 22, or run in a CPU emulator of the real kernel source |
| [calc] | calculated |
| [open] | only the card can tell |

## Which files are current

| Path | Content |
|---|---|
| `delta-net.patch` | **the current patch**, the same file as in our pull request 30 |
| `dockerfile.patch` | applies it in the Docker build and adds the tests; made for `0896688` |
| `block-kernel.diff` | switches on llama.cpp's block kernel, only for step 5 |
| `card/` | test and benchmark scripts |
| `port-0896688.md` | the check of the patch against `0896688` |

**If you already use the patch from pull request 30, you have the right one.** Only `block-kernel.diff` is new.

## What the patch does

Nano updates its state three times per token. The state has 128 rows and 64 columns. llama.cpp pads it to 128 columns and treats each update as a token of its own.

| Mode | What it saves | Setting |
|---|---|---|
| **native** | computes 64 columns instead of 128 | `GGML_GDN_N_STEP=0` |
| **skip**, the default | also: decay only in the first update, output only after the third | none |
| **joined** | also: the three updates in one pass | `GGML_GDN_JOINED=1` |

**The default has changed.** In our first version it was joined, and the old instructions still said so. A result for "joined" without `GGML_GDN_JOINED=1` was really skip.

- **Chats saved before the patch don't load,** because the state is half as big.
- **Don't use it for Vulkan.** The delta net would run on the CPU.
- **Apply the patch as a whole.** Without its line for ROCm in `ggml-backend.cpp`, the delta net silently runs on the CPU.

## Step 1: Build

**`0896688` stops at launch if Resizable BAR is off.** Switch it on first (section 3 of the main guide). Otherwise, every `--io-engine reveries` in the scripts has to become `--io-engine reveries,replay=off`.

In a clean checkout of this branch, which is `0896688` plus these files:

```bash
D=$PWD/9060xt/delta-net
export GPU_TARGETS=gfx1200

docker compose build
docker tag reveries:b13449 reveries:before

cp "$D/delta-net.patch" . && cp -r "$D/card" .
git apply "$D/dockerfile.patch"
docker compose build
docker tag reveries:b13449 reveries:delta-net
```

`docker compose up` now starts the patched version. To go back: `docker tag reveries:before reveries:b13449`.

I rehearsed the patch steps on a fresh copy, but not the Docker build.

## Step 2: Is it correct?

Stop the engine first. Then:

```bash
docker compose run --rm --build test sh card/run-card-tests.sh
docker compose run --rm test
card/where.sh /path/to/models model.gguf
```

- **The first line** tests all three modes and compares replayed drafts with direct tokens, bit by bit.
- **The second** runs reveries' own tests.
- **The third** checks the real model. It must print only `ROCm0`, and `ok`. The other tests also pass if the delta net falls back to the CPU.

| Result | What to do |
|---|---|
| All pass | go on |
| `128x64 is not supported` | the delta net would run on the CPU. Check `ggml-backend.cpp` and `supports_op` in `ggml-cuda.cu` |
| Replay differs with `GGML_GDN_N_STEP=0` too | the original kernel has the same problem. Note it, tell the user, go on |
| Replay differs only with skip or joined | fix this first. **Prime suspect:** the replay loop computes the decay with a scalar `exp`, the main loop with a vector `exp` [offline] |
| "Native vs padded" differs | not expected. Find the cause before you go on |

## Step 3: Is the quality the same?

**This is still open.** The pull request compared a perplexity of 1.0525 with 1.0527 on 9,000 words. A perplexity that close to 1 means that the model could predict nearly every word. Such a text can hardly show a loss.

```bash
card/quality.sh /path/to/models model.gguf text.txt /path/to/work
```

- **The text:** normal text that Nano didn't write, at least 65,000 tokens. Its perplexity should be somewhere around 2 to 8.
- **Space:** about 1 GB per chunk, so 16 GB [calc].
- **The rule is in the script:** a mode passes if the whole 95% interval of its loss is below 0.005 nats per token.
- **If the result is "UNCLEAR",** run once more with `CHUNKS=48`. If it's still unclear, count it as failed and go back one mode. Don't keep adding text until it passes.
- **If the interval for "noise" already reaches 0.005,** use more chunks before you look at the other rows.
- **Don't compare with zero.** The tool rounds the stored scores and shows a loss of about 0.0015 even for identical results [Mac]. The script compares with a second run of the old build instead.

## Step 4: Does it work with `replay`?

`replay` records the kernels of a graph and starts them all at once. **By the code and the compiled kernels, ours can be recorded:** they use no stack, and the number of replayed drafts is read from GPU memory, so it may change between passes. Nobody has seen it on the card yet, and no existing test checks it [open].

**Compare the same run with and without `replay`** [not run]:

```bash
for r in on off; do
  docker run --rm --device /dev/kfd --device /dev/dri --ulimit memlock=-1 -e HIP_VISIBLE_DEVICES=0 \
    -v /path/to/models:/models:ro -v /path/to/work:/out --entrypoint /app/llama-perplexity reveries:delta-net \
    -m /models/model.gguf -f /out/text.txt --io-engine reveries,tune=off,replay=$r \
    --ctx-size 4096 --chunks 8 -b 2048 -ub 2048 --save-all-logits /out/replay-$r.kld
done
cmp /path/to/work/replay-on.kld /path/to/work/replay-off.kld && echo identical
```

- **Use at least 8 chunks.** A graph runs from its recording only from the fourth identical pass on, and each chunk has two passes. The two files take about 16 GB [calc].
- **If the files differ,** run `replay=off` twice. If those two differ as well, the engine isn't exactly repeatable here, and the comparison says nothing.
- **This never uses the kernels that replay drafts.** For those, start the server with the draft head, once with and once without `replay`. Ask both for a few long answers at temperature 0 and compare the texts.
- **A quiet log proves nothing.** With `-lv 5`, some refusals print a line that starts with `record:`, but a step that isn't a kernel prints nothing.
- **The best sign that it works is speed:** writing should be clearly faster than with `replay=off`.

## Step 5: Which kernel is fastest?

**llama.cpp already has a kernel that takes 16 updates at once** and does most of the work on the matrix cores. Another engine has such a kernel for this card, too. But llama.cpp only uses its own on other AMD chips, and only for models with 16, 32, 48 or 64 heads. Nano has 24. In the first version of these instructions I called it "not worth trying" just because llama.cpp never picks it. That was a weak reason.

`block-kernel.diff` allows it for this card and for 24 heads. It compiles for gfx1200 [offline]. **It hasn't run properly on this card yet.** On 2026-12-30 the PC tried it in the model together with `delta-net.patch`. That can't work: the patch shortens the state to 64 columns, and the kernel needs 128. Follow the steps below instead.

It only works with the padded state of 128 columns. So one benchmark run compares both ways: the rows "native" use our kernels, and the rows "padded" use the block kernel from 64 updates on.

```bash
# first our patch alone
docker compose run --rm --build test sh card/gdn-bench.sh | tee gdn-ours.txt

# then with the block kernel
cat "$D/block-kernel.diff" >> delta-net.patch
docker compose run --rm --build test sh card/run-card-tests.sh
docker compose run --rm test sh card/gdn-bench.sh | tee gdn-block.txt

# back to our patch alone
cp "$D/delta-net.patch" .
```

**How to read it**

- **The test that counts is "op against the CPU".** It must be `ok` in all three modes. It covers Nano's exact size, and it's the only check of this kernel's numbers on a card that llama.cpp left out.
- **"bit comparisons" will say FAILED in all three modes,** and the last line will be "some FAILED". That's expected: the two kernels round differently, so "native vs padded" differs for 64 and 512 tokens. Any other line with DIFFERENT is a real problem. The replay lines use only our kernels and must stay identical.
- **If "padded" shows the same times in both files,** the block kernel wasn't used.
- **In `gdn-block.txt`, compare** "padded" with the better of "native, skip" and "native, joined", at 512 and 2,048 tokens. The three columns of "padded" should be about equal there, because the block kernel ignores the mode.

| Result at 2,048 tokens | What to do |
|---|---|
| Joined is at least 5% faster than skip, at 512 tokens too | use joined, if it also passed step 3 |
| The block kernel is at least 25% faster than our best mode | test it in the model (step 6) |
| The block kernel is slower or about equal | keep our patch, and stop working on this kernel |

**How much is there to win?** The delta rule was about 13% of the reading time, measured on an older version on the author's card. Our patch has saved about 6 of those 13 points. Halving the rest would make reading 3–4% faster [calc]. Strata's block kernel made this step 1.25 times as fast on an RX 9060 XT, and reading as a whole gained 2%.

**Does the model reach the block kernel at all?** By the code, yes, for prompts from 22 tokens on, with or without a draft head. With a draft head, a small extra kernel first replays the pending updates. Shorter passes, and so all writing, stay with the ordinary kernel. **But with our patch the model never uses it,** because it doesn't accept the state of 64 columns. That's why step 6 tests it on the unmodified engine.

**Three things that may hold the block kernel back**

- **It computes all 128 columns,** although 64 of them are zero.
- **It needs 58 KB of fast group memory per work group.** With 128 KB per unit and 16 units, only 32 groups fit on the card at once, but one layer needs 48 [calc]. Check the number of units with HIP's `multiProcessorCount`. If it computed only the 64 live columns, it would need 24, and all of them would fit. **So this is the first improvement to try.**
- **It uses all 256 registers, and 3 values go to a small stack** [offline]. `replay` then starts it with a packet of its own, which is fine. On the chips where llama.cpp uses this kernel, 247 values go to the stack.

The other form of the kernel, with 32 columns per group, puts 11 values on the stack and needs twice as many groups [offline]. I'd start with the wide one.

### If the block kernel wins

That means: faster alone, and faster reading in the model than with our patch. It works with the original state of 128 columns. That fits well with the version that the reveries author might accept, because saved chats, Vulkan and `genesis` would stay as they are:

1. **Keep the state at 128 × 128.**
2. **Reading, from 64 updates on:** the block kernel, only for the 64 live columns.
3. **Writing and short passes:** our skip kernel, also only for the live columns.
4. **Pass two hints with the operation:** the number of live columns (64) and the updates per token (3). Set them only with `--io-engine reveries`. Backends that ignore them still compute the right result.

Two traps: with the hints, the outputs of the first two updates of a token are not valid, so tests must skip them. And drafts are rolled back in steps of three.

## Step 6: Is Nano faster?

**Fix the context first.** `card/speed.py` uses the setups of `bench/bench.py`, and those let the engine pick the context. Change the line `"reveries": ["--io-engine", "reveries"],` in `bench.py` to:

```python
        "reveries": ["--io-engine", "reveries", "--ctx-size", "262144"],
```

Then:

```bash
# only if joined won in step 5
printf 'FROM reveries:delta-net\nENV GGML_GDN_JOINED=1\n' | docker build -t reveries:delta-net-joined -

# only if the block kernel won in step 5: the unmodified engine with the block kernel, without our patch
cp "$D/block-kernel.diff" delta-net.patch
docker compose build && docker tag reveries:b13449 reveries:block
cp "$D/delta-net.patch" . && docker tag reveries:delta-net reveries:b13449

card/speed.py /path/to/models model.gguf --draft draft-head.gguf reveries:before reveries:delta-net reveries:block
```

Name the images that you built. They take turns, three fresh starts each. `reveries:delta-net` is skip.

**`reveries:block` changes the rounding of prompts,** so it needs its own quality test before you use it: `AFTER=reveries:block card/quality.sh ...` as in step 3. In that run the rows native, skip and joined all show the block kernel.

**Keep the patch if** reading at 64K is at least 3% faster and writing isn't slower. With the same speed it still saves about 25 MB per chat, as long as steps 2 and 3 pass.

**If writing gets slower,** check whether the kernel still writes the state straight into the cache. llama.cpp does that by matching a pattern (`ggml_cuda_try_gdn_cache_fusion` in `fusion.cu`). A build with `-DGGML_CUDA_DEBUG` as a compiler flag prints "fused gated_delta_net" for each match.

## Mac timings for comparison

In µs per layer [Mac]. They are not a forecast: most of the Mac's gain beyond the padding came from handling four columns per SIMD group, and the AMD kernel already does that.

| State | Tokens | Today | Skip | Joined |
|---|---|---:|---:|---:|
| native | 1 | 6.00 | 4.28 | 4.14 |
| native | 512 | 1,699 | 864 | 855 |
| native | 2,048 | 7,440 | 3,535 | 3,429 |
| native | 2 replayed + 2 | 14.2 | 8.4 | 8.6 |
| padded | 512 | 3,324 | 1,693 | 1,560 |
| padded | 2,048 | 19,501 | 6,981 | 6,305 |

## Further ideas, all small

1. **Joined with two columns per wave in the replay loop,** only if joined is slower than skip in the row "2 replayed + 2". It needs 70 instead of 114 registers, but more instructions [offline].
2. **Move normalization and gates into the kernel.** llama.cpp's `prologue` kernel does this for other models, but only for 128 × 128.
3. **The copies around the convolution.** They took about as long as the delta rule itself in an older profile. Kernel starts are cheaper now, so profile first.

## Not checked

- Nothing in this folder has run on the card since `0896688`. The speeds from pull request 30 are from an older version.
- `block-kernel.diff` has only been compiled, and only with clang 22. That prompts reach it is read from the code.
- The Docker build and the commands in steps 4 to 6.
- Two GPUs.

**Upstream:** our pull request 30 was closed without merging; the reasons are in section 11 of the main guide. The part for non-square states comes from the open llama.cpp pull request #32765. llama.cpp wants AI use disclosed in pull requests. Ask the user before you open one.
