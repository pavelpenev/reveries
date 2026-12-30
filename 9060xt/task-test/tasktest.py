#!/usr/bin/env python3
"""310 questions to compare files of the same model. Python 3.9 or newer, no packages.

  tasktest.py check                      test the scoring, no server needed
  tasktest.py run LABEL [--until 07:30]  ask everything that LABEL has no answer for yet
  tasktest.py compare base fitq5 fitq4   compare with the first label

run can be stopped at any time (Ctrl-C, kill, or --until). The same command goes on where it stopped.
Exit code of run: 0 all answered, 3 the server keeps failing on the questions that are left, 1 or other: not finished.
"""
import argparse, datetime, fcntl, hashlib, json, os, random, re, signal, statistics, sys, time, unicodedata
import urllib.error, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUESTIONS = HERE / "questions.jsonl"
RESULTS = HERE / "results"
SYSTEM = ("You answer questions from the message alone. Reason carefully, check your result, "
          "and give the answer in the format the message asks for.")
MAX_TOKENS = 32768  # thinking included; the longest of our 930 answers had about 26,000
SETTINGS = {"temperature": 1.0, "top_k": 40, "top_p": 1.0, "min_p": 0.05, "max_tokens": MAX_TOKENS,
            "chat_template_kwargs": {"reasoning_effort": "low"}}
REPLY_S = 1800


# ---- scoring -------------------------------------------------------------------------------------------------

def answer_line(text):
    """What follows the last "Answer:" at the start of a line, or None."""
    ms = list(re.finditer(r"(?im)^[\s>*_#`$-]*(?:(?:the\s+)?final\s+|the\s+)?answer[\s*_]*:[\s*_]*(.*)$", text or ""))
    return ms[-1][1].strip() if ms else None


def letter(raw):
    s = re.sub(r"\\(?:boxed|text(?:bf|rm|it)?|math(?:rm|bf)|left|right|displaystyle)(?![a-zA-Z])", "", raw)
    s = re.sub(r"\\[()\[\],;!]|[$*_`{}]", "", s).strip()
    s = re.sub(r"^<(.*)>(\.?)$", r"\1\2", s)
    m = re.match(r"[(\[]?\s*([A-Za-z])\s*(?:[)\].:]|$|(?<=\s)[(\u2013\u2014-])", s)
    return m[1].upper() if m else None


LETTERS = str.maketrans({"\u00f8": "o", "\u0142": "l", "\u0111": "d", "\u00f0": "d", "\u00fe": "th", "\u00e6": "ae",
                         "\u0153": "oe", "\u0131": "i", "\u0127": "h"})


def normal(s):
    """Lower case, without accents, articles and punctuation; hyphens and slashes count as spaces."""
    s = unicodedata.normalize("NFKD", unicodedata.normalize("NFKC", s).casefold())
    s = "".join(c for c in s if not unicodedata.combining(c)).translate(LETTERS)
    s = re.sub(r"[-\u2010-\u2015\u2212/_]", " ", s)
    s = " ".join("".join(c for c in s if not unicodedata.category(c).startswith(("P", "S"))).split())
    return re.sub(r"\b(a|an|the)\b\s*", "", s).strip() or s


def score(q, text):
    """(right, answer, reason)"""
    raw = answer_line(text)
    if raw is None:
        return False, None, "no answer line" if (text or "").strip() else "empty"
    if q["type"] == "letter":
        got = letter(raw)
        return got == q["answer"], got or raw[:100], None if got == q["answer"] else "wrong" if got else "unreadable"
    ok = normal(raw) in {normal(a) for a in q["answer"]} - {""}
    return ok, raw[:200], None if ok else "wrong"


# ---- files ---------------------------------------------------------------------------------------------------

def questions():
    return [json.loads(line) for line in QUESTIONS.read_text(encoding="utf-8").splitlines()]


def results(label):
    """{(id, round): row}. An unfinished last line, left by a crash, is ignored."""
    path, rows = RESULTS / f"{label}.jsonl", {}
    for line in path.read_bytes().split(b"\n") if path.is_file() else []:
        try:
            r = json.loads(line)
            rows[r["id"], r["round"]] = r
        except ValueError:
            pass
    return rows


def errors(label, round_):
    """How often the server failed on each question."""
    path, n = RESULTS / f"{label}.errors.txt", {}
    for line in path.read_text(encoding="utf-8").splitlines() if path.is_file() else []:
        part = line.split("\t")
        if len(part) > 2 and part[1] == str(round_):
            n[part[0]] = n.get(part[0], 0) + 1
    return n


def label_name(s):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", s):
        raise argparse.ArgumentTypeError("letters, digits, dot, dash and underscore only")
    return s


# ---- run -----------------------------------------------------------------------------------------------------

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def call(url, body=None, timeout=30):
    data = None if body is None else json.dumps(body).encode()
    with OPENER.open(urllib.request.Request(url, data, {"Content-Type": "application/json"}), timeout=timeout) as r:
        return json.load(r)


def wait_ready(url, seconds, end):
    """Wait until the model is loaded."""
    t0 = time.time()
    while True:
        try:
            return call(url + "/health")
        except (OSError, ValueError) as e:  # also refused connections and 503 while loading
            if end and time.time() >= end:
                raise SystemExit("stopped: the time is up")
            if time.time() - t0 > seconds:
                raise SystemExit(f"no server at {url}: {e}")
            time.sleep(5)


def end_time(hhmm):
    """The next HH:MM as a time stamp."""
    try:
        t = datetime.datetime.strptime(hhmm, "%H:%M").time()
    except ValueError:
        raise argparse.ArgumentTypeError("use HH:MM, for example 07:30")
    now = datetime.datetime.now()
    end = datetime.datetime.combine(now.date(), t)
    return (end if end > now else end + datetime.timedelta(days=1)).timestamp()


def run(args):
    url, end = args.url.rstrip("/"), args.until
    qs = questions()
    RESULTS.mkdir(exist_ok=True)
    lock = open(RESULTS / f"{args.label}.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        raise SystemExit(f"another run of {args.label} is active")
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))

    wait_ready(url, 900, end)
    props = call(url + "/props")
    n_ctx = (props.get("default_generation_settings") or {}).get("n_ctx") or 0
    if n_ctx < MAX_TOKENS + 3000:
        raise SystemExit(f"the context has only {n_ctx} tokens: start the server with --ctx-size 262144 --parallel 1")
    messages = lambda q: [{"role": "system", "content": SYSTEM}, {"role": "user", "content": q["prompt"]}]
    shown = call(url + "/apply-template", {"messages": messages(qs[0]), "chat_template_kwargs": SETTINGS["chat_template_kwargs"]})
    if not re.search(r'reasoning_effort"\s*:\s*"low"', shown.get("prompt", "")):
        raise SystemExit("the model's template ignores reasoning_effort: is this Nano, with its own chat template?")

    # the same label must always mean the same setup
    meta = {"model": os.path.basename(props.get("model_path") or ""), "build": props.get("build_info"), "settings": SETTINGS,
            "system": SYSTEM, "questions": hashlib.sha256(QUESTIONS.read_bytes()).hexdigest()[:16], "note": args.note}
    meta_file = RESULTS / f"{args.label}.meta.json"
    if meta_file.is_file():
        old = json.loads(meta_file.read_text())
        diff = [k for k in meta if old.get(k) != meta[k]]
        if diff:
            raise SystemExit(f"{args.label} was started with another {', '.join(diff)}: use a new label")
    else:
        meta_file.write_text(json.dumps(meta, indent=1) + "\n")

    path = RESULTS / f"{args.label}.jsonl"
    done = {k: r for k, r in results(args.label).items() if k[1] == args.round}
    failed = errors(args.label, args.round)
    # questions that failed before come last, so that one bad question can't block the others
    todo = sorted((q for q in qs if (q["id"], args.round) not in done), key=lambda q: failed.get(q["id"], 0))

    def failure(q, text):
        with open(RESULTS / f"{args.label}.errors.txt", "a", encoding="utf-8") as e:
            e.write(f"{q['id']}\t{args.round}\t{' '.join(text.split())}\n")
        failed[q["id"]] = failed.get(q["id"], 0) + 1

    in_a_row = 0
    right, times = sum(r["ok"] for r in done.values()), []
    print(f"{args.label}, round {args.round}: {len(done)} of {len(qs)} done. Model {meta['model']}", flush=True)
    print("The server doesn't tell which fixed weights it uses. Check in its log that they match the label.", flush=True)
    with open(path, "ab+") as f:
        f.seek(0, os.SEEK_END)
        if f.tell():
            f.seek(-1, os.SEEK_END)
            if f.read(1) != b"\n":
                f.write(b"\n")
        for q in todo:
            seed = int(hashlib.sha256(f"{q['id']}/{args.round}".encode()).hexdigest()[:7], 16)
            t0 = time.time()
            left = REPLY_S if end is None else min(REPLY_S, end - t0)
            try:
                if left <= 0:
                    raise TimeoutError
                d = call(url + "/v1/chat/completions", {"messages": messages(q), "seed": seed, "stream": False, **SETTINGS}, left)
            except KeyboardInterrupt:
                raise SystemExit(f"\nstopped at {len(done)} of {len(qs)}. The same command goes on from here.")
            except urllib.error.HTTPError as e:
                text = f"the server says {e.code}: {e.read()[:400].decode('utf-8', 'replace')}"
                failure(q, text)
                in_a_row += 1
                print(f"{q['id']}: {text}. Left out for now", flush=True)
                if in_a_row >= 5:
                    raise SystemExit("stopped after 5 errors in a row: check the server, then start the same command again")
                continue
            except OSError as e:
                if end and time.time() >= end - 1:
                    raise SystemExit(f"stopped at {len(done)} of {len(qs)}: the time is up. The same command goes on from here.")
                failure(q, f"no reply ({e})")
                print(f"{q['id']}: no reply ({e}). Not counted. Check the server, then start the same command again.", flush=True)
                sys.exit(3 if all(failed.get(x["id"], 0) > 1 for x in qs if (x["id"], args.round) not in done) else 1)
            in_a_row = 0
            c = d["choices"][0]
            m, tm = c["message"], d.get("timings") or {}
            text, thinking = m.get("content") or "", m.get("reasoning_content") or ""
            if "[/THINK]" in text:
                thinking, text = text.rsplit("[/THINK]", 1)
            elif "[THINK]" in text:
                thinking, text = text, ""
            ok, got, reason = score(q, text)
            cut = c.get("finish_reason") == "length"
            row = {"id": q["id"], "round": args.round, "set": q["set"], "ok": ok, "got": got, "reason": reason, "cut_off": cut,
                   "tokens": (d.get("usage") or {}).get("completion_tokens"), "tok_s": tm.get("predicted_per_second"),
                   "seconds": round(time.time() - t0, 1), "thinking_chars": len(thinking), "text": text}
            f.write(json.dumps(row, ensure_ascii=False).encode() + b"\n")
            f.flush()
            os.fsync(f.fileno())
            done[q["id"], args.round] = row
            right += ok
            times.append(row["seconds"])
            hours = statistics.mean(times) * (len(qs) - len(done)) / 3600
            print(f"{len(done):3}/{len(qs)} {q['id']:10} {'right' if ok else reason:14} {row['tokens'] or 0:6} tokens "
                  f"{row['tok_s'] or 0:5.1f} tok/s{' CUT OFF' if cut else ''} | {right} right, about {hours:.1f} h left", flush=True)
    gaps = [q["id"] for q in qs if (q["id"], args.round) not in done]
    if gaps:
        print(f"{args.label}, round {args.round}: {len(done)} of {len(qs)} answered, {right} right. The server failed on "
              f"{', '.join(gaps)}. The same command tries them again.")
        sys.exit(3)
    print(f"{args.label}, round {args.round}: finished, {right} of {len(qs)} right")


# ---- compare -------------------------------------------------------------------------------------------------

def interval(groups, draws=10000):
    """Mean of all differences and its 95% bootstrap interval; questions are drawn within their set."""
    n, rnd = sum(map(len, groups)), random.Random(1)
    means = sorted(sum(sum(rnd.choices(g, k=len(g))) for g in groups if g) / n for _ in range(draws))
    return sum(map(sum, groups)) / n, means[int(draws * .025)], means[int(draws * .975) - 1]


def compare(args):
    data = {x: results(x) for x in args.labels}
    meta = {x: json.loads(f.read_text()) for x in args.labels if (f := RESULTS / f"{x}.meta.json").is_file()}
    for k in ("questions", "system", "settings", "build"):
        if len({json.dumps(m.get(k), sort_keys=True) for m in meta.values()}) > 1:
            print(f"CAREFUL: these labels ran with different {k}, so the comparison isn't fair")
    for x, rows in data.items():
        if not rows:
            raise SystemExit(f"no results for {x}")
        r = list(rows.values())
        speeds = [y["tok_s"] for y in r if y["tok_s"] and (y["tokens"] or 0) >= 100]
        tokens = [y["tokens"] or 0 for y in r]
        print(f"{x}: {len(r)} answers, {sum(y['ok'] for y in r)} right, {sum(y['cut_off'] for y in r)} cut off, "
              f"{sum(not y['text'].strip() for y in r)} empty, tokens median {statistics.median(tokens):.0f} "
              f"mean {statistics.mean(tokens):.0f}, {statistics.median(speeds) if speeds else 0:.1f} tok/s")
        for n in sorted({k[1] for k in rows}):
            one = [y for k, y in rows.items() if k[1] == n]
            speeds = [y["tok_s"] for y in one if y["tok_s"] and (y["tokens"] or 0) >= 100]
            print(f"  round {n}: {sum(y['ok'] for y in one)} of {len(one)} right, {statistics.median(speeds) if speeds else 0:.1f} tok/s")
    base = args.labels[0]
    for other in args.labels[1:]:
        both = data[base].keys() & data[other].keys()
        if not both:
            print(f"\n{base} and {other} have no question in common")
            continue
        print(f"\n{base} against {other}, {len(both)} answers that both have")
        groups = {}
        for name in ("knowledge", "facts"):
            pairs = {}
            for k in sorted(both):
                if data[base][k]["set"] == name:
                    pairs.setdefault(k[0], []).append((data[base][k]["ok"], data[other][k]["ok"]))
            if not pairs:
                continue
            flat = [p for v in pairs.values() for p in v]
            groups[name] = [statistics.mean(a - b for a, b in v) for v in pairs.values()]
            print(f"  {name:10} {base} {sum(a for a, _ in flat)}, {other} {sum(b for _, b in flat)} of {len(flat)}; "
                  f"only {base} right {sum(a > b for a, b in flat)}, only {other} right {sum(b > a for a, b in flat)}")
        for name, g in [*((n, [g]) for n, g in groups.items()), ("together", list(groups.values()))]:
            mid, lo, hi = (100 * v for v in interval(g))
            say = f"{other} is worse" if lo > 0 else f"{other} is better" if hi < 0 else "no difference shown"
            print(f"  {name:10} {other} loses {mid:+.1f} points, plausible range {lo:+.1f} to {hi:+.1f}: {say}")
        if len(both) < 2 * len(questions()):
            print("  Only a first look: decide after two complete rounds of both.")


# ---- check ---------------------------------------------------------------------------------------------------

def check(_):
    qs = questions()
    assert len(qs) == len({q["id"] for q in qs}) == 310
    assert [sum(q["set"] == s for q in qs) for s in ("knowledge", "facts")] == [210, 100]
    L, A = {"type": "letter", "answer": "C"}, {"type": "alias", "answer": ["Gda\u0144sk", "the Free City"]}
    for q, text, want in ((L, "x\nAnswer: C", True), (L, "**Answer:** (C) because", True), (L, "Answer: $\\boxed{C}$", True),
                          (L, "Answer: C\nAnswer: D", False), (L, "The answer is C", False), (L, "", False), (L, "Answer: Carbon", False),
                          (A, "Answer: Gdansk.", True), (A, "**Answer: Free City**", True), (A, "Answer: Gdynia", False), (A, "Answer:", False)):
        assert score(q, text)[0] is want, (q, text)
    for q in qs:  # every listed answer must count as right, and a wrong one must not
        for a in [q["answer"]] if q["type"] == "letter" else q["answer"]:
            assert score(q, f"Thinking.\n\nAnswer: {a}")[0] or not normal(a), (q["id"], a)
        assert not score(q, "Answer: " + ("Z" if q["type"] == "letter" else "no such thing"))[0], q["id"]
    print("ok: 310 questions, scoring works")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check").set_defaults(f=check)
    r = sub.add_parser("run")
    r.add_argument("label", type=label_name)
    r.add_argument("--url", default="http://127.0.0.1:8080")
    r.add_argument("--until", type=end_time, metavar="HH:MM", help="stop at this time")
    r.add_argument("--round", type=int, default=1, help="2 asks all questions again with other random numbers")
    r.add_argument("--note", default="", help="saved with the results, e.g. the engine options")
    r.set_defaults(f=run)
    c = sub.add_parser("compare")
    c.add_argument("labels", nargs="+", type=label_name, help="the first one is the reference")
    c.set_defaults(f=compare)
    args = p.parse_args()
    args.f(args)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nstopped. The same command goes on from here.")
