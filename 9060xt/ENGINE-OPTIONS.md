# Every engine option of reveries `0896688`

Written 2026-12-29, updated 2026-12-31. It belongs to `GUIDE.md`.

**Line numbers** refer to llama.cpp b13449 plus `engine/` plus `llama.cpp.patch`, not to files in this repository. Short names: IE = `common/io-engine.cpp`, MC = `src/llama-moe-cache.cpp`, RP = `ggml/src/ggml-cuda/replay.cu`. **Marks:** [code] read in the source, [author] from the reveries author.

"Here" is what I expect on the PC with the RX 9060 XT, with Resizable BAR on and a link of about 26 GB/s. Everything was read in the source, not run.

| Option | Values | Default | Rule | Here |
|---|---|---|---|---|
| `replay` | auto, on, off | auto | RDNA4 and PCIe atomics (RP:816-821), plus Resizable BAR (ggml-cuda.cu:3603) | on; **the start stops without Resizable BAR** |
| `gemv`, `gemm` | auto, on, off | auto | RDNA4 | on |
| `fuse` | auto, on, off | auto | | on |
| `short-list` | auto, on, off | auto | | on |
| `prefetch-token` | auto, on, off, copy | auto | needs a second queue; `copy` is the old way | on |
| `prefetch-prompt` | auto, on, off | auto | batches 4096, 2048, 1024, 512; two layers ahead from 2,048 (IE:895-917) | on, two layers, 4,096 |
| `lookup` | auto, cpu, gpu | auto | the trial tries both | cpu |
| `tune` | on, off | on | another choice must be 5% faster (IE:3424) | on |
| `cpu-share` | auto, on, off | auto | on below 12.0 GB/s (IE:2065) | off; also with 8 lanes (about 13 GB/s) |
| `second-gpu` | auto, on, off | auto | a second card with a link at most half as fast and 1 GiB free (IE:2083-2124) | off |
| `cache-routing` | off, N%, auto:N% | off | changes answers | off |
| `fixed-weights` | file, auto, q8, q6, q5, FILE.gguf | file | `auto` only shrinks if the model doesn't fit (IE:1458-1497) | as in the file |
| `expert-ram`, `ram-max` | auto, all or off, SIZE | auto | keeps 4 GiB of RAM free (IE:587) | all experts in RAM |
| `ram-lock` | auto, on, off | auto | lock limit at least the size of the experts (IE:1168-1183) | on in Docker |
| `expert-heat` | FILE | none | | none |
| `kv-paging` | auto, on, off | auto | model and card support it | on |
| `kv-pool` | N up to 65,536 | 8,192 | | 8,192 |
| `kv-ram`, `kv-dir` | auto, all, SIZE; path | all that fits; `/var/tmp` | | all in RAM |
| `kv-heads`, `kv-heads-score`, `hkv`, `hkv-recall` | | off | models with full attention only | not for Nano |
| `draft-depth` | auto, on, off | auto | up to 3 tokens, limited by `--spec-draft-n-max` | on with a draft head |
| `draft-pass` | auto, on, off | auto | draft step in one pass | on with a draft head |
| `draft-vocab` | auto, on, off | auto | from 65,536 words | on with a draft head |
| `draft-copy` | auto, on, off, N up to 30 | auto | 11, less on small cards (IE:2126-2132) | 11 with a draft head; without one it was off on the author's PC |

**Other thresholds in the plan:** 1 GiB of GPU memory stays free, or 640 MiB if you set `--moe-cache-mib` yourself (IE:634-638). A cache size that you set is kept before anything else: the engine copies one layer ahead instead of two rather than make the cache smaller (IE:1014). So leave it open, above all with a draft head (guide, section 3). A larger batch may cost at most a quarter of the cache (IE:931-946). The context is halved until its GPU part is at most an eighth of the free GPU memory (IE:805-816).

**How drafts are chosen** [code]

- With `draft-depth`, the head drafts at most 3 tokens (draft-control.cpp:86). Another token has to be worth its time (328-356). If the head doesn't pay, it pauses for 128 to 1,024 rounds (188-220).
- `draft-vocab` scores the first quarter of the words, at most 65,536, plus the last 8,192 others (speculative.cpp:2153-2154). It goes back to all words while more than 5% of the chosen ones are missing (draft-vocab.cpp:42-46).
- `draft-copy` is limited by the cache's largest batch (IE:2134-2149) and dropped if larger prompt batches fit without it (IE:2328-2339).

**What the engine sets by itself** [code]

- Environment, unless already set (IE:486-495): `GPU_MAX_HW_QUEUES=2`, `ROC_ACTIVE_WAIT_TIMEOUT=3000`, `DEBUG_HIP_FORCE_GRAPH_QUEUES=1`, and new `GPU_PINNED_MIN_XFER_SIZE=65536`. You don't need to set the last one by hand.
- Huge pages are switched off if RAM is too fragmented for them (IE:1184-1185, 2353-2359). The log then says "no huge pages, loading takes some seconds longer". This also happens on the author's PC and is harmless.
- It warns at the start about both `vm.` settings from section 3 of the guide (IE:2341-2351).

**Limits in the expert cache** [code]: batches of up to 32 tokens use it (MC:1373), up to 8 tokens are looked up inside the graph (MC:1376), guesses are for up to 8 tokens (MC:1529) and count 12% of their time as lost (MC:1396).

**Memory on the author's card at 262,144 tokens** [author, bench of 28 Dec]. A 16 GB card should get about the same:

| Setup | Expert cache | Lent from the compute buffer |
|---|---:|---:|
| no draft head | 5,209 MiB | 4,535 MiB |
| draft head | 2,777 | 4,539 |
| FITQ | 6,917 | 4,535 |
| FITQ and draft head | 4,488 | 4,539 |
