# Task test: 310 questions

Shows whether the smaller fixed weights (5-bit and 4-bit FITQ) cost knowledge. These two kinds of question showed losses on the Mac, where coding tasks showed none. **The preselection for the output layer doesn't need this test:** it computes the same bits, and the first 127 answers were identical.

| Set | Questions | Answer |
|---|---:|---|
| `knowledge` | 210, 15 from each of 14 subjects (MMLU-Pro) | a letter |
| `facts` | 100 about well-known subjects (PopQA) | a short name |

`tasktest.py` needs Python 3.9 or newer and no packages. It only talks to the server on this PC. Its scoring gave the same result as our own for all 930 answers we recorded.

**Done on 2027-01-01, two rounds:** both FITQ files are good enough by the rule below. The results are in section 5.8 of `../GUIDE.md`. What follows is for repeating it with another file.

## Run it

1. **Copy this folder out of the repository**, for example to `~/opt/nemochonk/task-test`, so that switching branches doesn't touch the results.
2. `python3 tasktest.py check` tests the scoring. It needs no server.
3. **Start the server** with the same image for all three files (`reveries:main-0896688`), **without the draft head**, with `--ctx-size 262144 --parallel 1`.
4. **Check in the server's log** that it loaded the fixed weights you want. The script can't see that.
5. Ask the questions, then restart the server with the next file:

```sh
python3 tasktest.py run base  --until 07:30 --note "8 bits"
python3 tasktest.py run fitq5 --until 07:30 --note "fixed-weights=<file>"
python3 tasktest.py run fitq4 --until 07:30 --note "fixed-weights=<file>"
```

- **Stop at any time** with Ctrl-C or `kill`. The same command continues where it stopped. An interrupted question is asked again.
- **Exit codes for a night script:**

  | Code | Meaning | Next |
  |---:|---|---|
  | 0 | all 310 answered | next file |
  | 3 | the server keeps failing on the few questions that are left | next file, and mention the gaps |
  | other | not finished: stopped, time is up, or the server is gone | check the server, same command again |

- **If the server reports an error for one question,** the script leaves it out, goes on and lists it at the end. If the server is gone, or after five errors in a row, it stops. `results/<label>.errors.txt` has the messages.
- **One label is one setup.** The script refuses to continue a label with another model file, build, question list or `--note`. It can't notice wrong fixed weights by itself, so always give the note.

**Watch the first 20 answers.** I tested the script with a simulated server and with our recorded answers, but not with the real engine. If several answers are empty without `CUT OFF`, stop and look at `text` in the results file.

**Time for one round:** about 320,000 tokens per file, so 2.1 hours for 8 bits, 1.6 for FITQ-5 and 1.5 for FITQ-4, plus loading. That is calculated from the Mac's answer lengths and the card's writing speed.

## Compare

```sh
python3 tasktest.py compare base fitq5 fitq4
```

**Decide after two rounds, not one.** On the second night, add `--round 2` to the three commands, with the same notes. That asks everything again with other random numbers. One round can mislead: Mistral's API got 222 right in one round and 233 in the next, and the comparison called that a real difference.

The rule, fixed before the first run:

| After two rounds, line `together` | Decision |
|---|---|
| the whole range is above 0 | the file loses knowledge. Prefer the larger one |
| the range includes 0 and its upper end is below 5 points | good enough, use the file |
| the range includes 0 and its upper end is 5 points or more | unclear. Keep the larger file for facts, and test the code reviews next |
| the whole range is below 0 | no loss. Treat it as good enough |

Don't add a third round because the result is close. That would make a chance result more likely.

**Check the first lines of the output too:**

- **The speed shows whether a round ran with the right file:** about 43 tok/s for 8 bits, 55 for FITQ-5 and 61 for FITQ-4, in both rounds. That's for the Docker image. The PC's native build reached 37 with 8 bits, so use one build for all files.
- **Empty or cut-off answers** should be 0 or close to it. The limit is 32,768 tokens including the thinking. In the first task tests on this PC, up to 5 of 8 answers were empty, probably because 512 tokens were too few.
- **Rough reference for one round:** Mistral's API got 175 and 180 of 210 in `knowledge`, and 47 and 53 of 100 in `facts`. The Mac with two-bit experts got 168 and 42. Those ran in another program with another system prompt, so only a large gap means something. If `base` is far below, look for a mistake in the setup first.

**Settings:** temperature 1.0, top-k 40, min-p 0.05, top-p off, thinking effort low. The random number is the same for the same question in all files.

## Files

| File | Content |
|---|---|
| `questions.jsonl` | the questions with their answers, both sets mixed evenly |
| `tasktest.py` | asks, scores and compares |
| `LICENSES.md` | where the questions come from |
| `results/` | created by the script: answers, settings, and nothing about your folders |
