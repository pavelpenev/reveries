# Nano's delta net on the RX 9060 XT

Updated 2027-01-01 for reveries `0896688` (llama.cpp b13449). For the agent that works on reveries on the PC. It belongs to section 5.2 of `../GUIDE.md`.

**Where things stand:** our patch runs on the card. It reads 6.7% and writes 2.5% faster [card]. It applies to `0896688` without changes, and the kernel tests pass there [card]. The two open questions are answered [card, 2027-01-01]:

1. **The quality is the same** within our limit (step 3).
2. **Its kernels work with `replay`**, and writing is 11% faster that way (step 4).

**Settled:** llama.cpp's block kernel is slower for Nano (step 5).

How sure each statement is:

| Mark | Meaning |
|---|---|
| [card] | measured on the RX 9060 XT: our pull request 30, and the PC's log up to 2027-01-01 |
| [Mac] | measured on an M5 Pro |
| [offline] | compiled for gfx1200 with clang 22, or run in a CPU emulator of the real kernel source |
| [calc] | calculated |
| [open] | only the card can tell |

## Which files are current

| Path | Content |
|---|---|
| `delta-net.patch` | **the current patch**, the same file as in our pull request 30 |
| `dockerfile.patch` | applies it in the Docker build and adds the tests; made for `0896688` |
| `block-kernel.diff` | switches on llama.cpp's block kernel. Tested and not needed for Nano (step 5) |
| `card/` | test and benchmark scripts |
| `port-0896688.md` | the check of the patch against `0896688` |

**If you already use the patch from pull request 30, you have the right one.**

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

**Passed** [card, 2027-01-01], on 72,000 tokens with a perplexity of 14:

| Mode | Loss, nats per token | 95% range | Same best word |
|---|---:|---:|---:|
| noise (old build, other batch size) | 0.0000 | 0.0000 to 0.0000 | 99.99% |
| native | 0.0000 | 0.0000 to 0.0000 | 99.99% |
| **skip**, the default | +0.0002 | −0.0011 to +0.0016 | 96.6% |
| joined | −0.0002 | −0.0016 to +0.0013 | 96.6% |

- Skip and joined pick another best word in 3.4% of the places, but lose nothing on average.
- The image was built from commit `c8db26f`, which isn't in the fork. **Check once that it contains the same `delta-net.patch` as this folder.**

**Why the test was needed:** the pull request compared a perplexity of 1.0525 with 1.0527 on 9,000 words. A perplexity that close to 1 means that the model could predict nearly every word. Such a text can hardly show a loss.

To repeat it after a change:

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

**Yes** [card, 2027-01-01]:

- **Without drafts:** the saved scores are the same bit by bit with and without `replay` (8 chunks of 4,096 tokens).
- **With the draft head and the 5-bit file:** three answers of 256 tokens are identical, and writing is **11% faster** with `replay` (71.2 against 63.9 tok/s, medians).

`replay` records the kernels of a graph and starts them all at once. Ours use no stack, and the number of replayed drafts is read from GPU memory, so it may change between passes.

**To repeat the comparison:**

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

**The block kernel is out** [card, 2026-12-31]. llama.cpp has a kernel that takes 16 updates at once on the matrix cores, and `block-kernel.diff` switches it on for this card and for 24 heads. The PC tested it on the unmodified engine:

| Heads | Block kernel against the ordinary one, from 64 tokens on |
|---|---|
| 16 | 6–46% faster |
| **24, like Nano** | **3–15% slower**, most at 1,024 tokens |

- Its results were correct: all 100 tests of the operation passed. From 1 to 5 tokens there was no difference.
- It needs the full state of 128 columns. Our patch computes 64, so the two don't work together, and forcing it gave garbage.
- For models with 16 heads it could be worth a pull request to llama.cpp.

**What's left is skip against joined:**

```bash
docker compose run --rm --build test sh card/gdn-bench.sh | tee gdn-ours.txt
```

Compare the rows "native, skip" and "native, joined" at 512 and 2,048 tokens. If joined is at least 5% faster at both, use it, provided it also passed step 3. Otherwise keep skip.

## Step 6: Is Nano faster?

**Fix the context first.** `card/speed.py` uses the setups of `bench/bench.py`, and those let the engine pick the context. Change the line `"reveries": ["--io-engine", "reveries"],` in `bench.py` to:

```python
        "reveries": ["--io-engine", "reveries", "--ctx-size", "262144"],
```

Then:

```bash
# only if joined won in step 5
printf 'FROM reveries:delta-net\nENV GGML_GDN_JOINED=1\n' | docker build -t reveries:delta-net-joined -

card/speed.py /path/to/models model.gguf --draft draft-head.gguf reveries:before reveries:delta-net
```

Name the images that you built. They take turns, three fresh starts each. `reveries:delta-net` is skip.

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

- The reading speed from pull request 30 is from an older version. With `0896688`, the 5-bit file and the draft head, the patched image wrote 2 to 3% faster than the unpatched one [card, 2026-12-30]. Step 6 hasn't been run.
- The commands in steps 5 and 6, on the PC.
- Two GPUs.

**Upstream:** our pull request 30 was closed without merging; the reasons are in section 11 of the main guide. The part for non-square states comes from the open llama.cpp pull request #32765. llama.cpp wants AI use disclosed in pull requests. Ask the user before you open one.
