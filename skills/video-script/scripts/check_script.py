#!/usr/bin/env python3
"""Checks a short video script by numbers. Python 3, standard library only.

Usage:
  check_script.py <script.md> [--length 45] [--rate 2.5] [--line-rate 3.5]
                  [--max-line 12] [--hook 3] [--facts facts.md] [--ban words.txt]
                  [--name <product>]

Every markdown table with a Voice (or Spoken) column is one take. The name of a
take is the nearest heading above its table. Columns read: Time, Voice, On screen
(or Picture). The file can set "length: 45s", "rate: 2.5", "line rate: 3.7",
"max line: 12" and "facts: facts.md" in lines of their own. Flags win over the file.
With no facts file, a section whose heading has "fact" or "source" in it is the facts.

  --length     limit of the video in seconds (hard)
  --rate       words a second of video time, for the word budget (2.5 normal, 2.75 fast)
  --line-rate  words a second inside a spoken line, for speech time (3.5 normal, 3.75 fast)
  --max-line   most words in one spoken sentence
  --hook       seconds in which the first spoken line must end
  --facts      file that holds every checked number and claim
  --ban        file with more banned words or phrases, one per line
  --name       product name: warns when the first line leads with it

Exit code 1 when any take has a FAIL, 2 on a usage error.
"""
import argparse
import os
import re
import sys

EM_DASH = "\u2014"
EN_DASH = "\u2013"

HYPE = [
    "seamless", "seamlessly", "powerful", "effortless", "effortlessly", "robust",
    "revolutionary", "revolutionize", "game-changer", "game changer", "game-changing",
    "cutting-edge", "next-level", "next level", "world-class", "best-in-class",
    "state-of-the-art", "supercharge", "unlock", "unleash", "elevate", "empower",
    "streamline", "leverage", "delve", "blazing", "lightning-fast", "innovative",
    "say goodbye", "look no further", "in today's", "imagine a world",
    "have you ever wondered", "in this video", "let's dive", "excited to announce",
    "a testament to", "reimagined",
]

WEAK_OPENERS = [
    "hey", "hi everyone", "hello", "welcome", "today we", "today i", "in this video",
    "have you ever", "introducing", "we're excited", "we are excited", "meet ",
    "let me tell you", "so basically", "stop scrolling",
]

ABSOLUTES = [
    "every", "everything", "everyone", "always", "never", "zero", "anything",
    "instantly", "guaranteed", "first try", "by default", "out of the box",
    "best", "fastest",
]

MACHINE_PATTERNS = [
    (r"\bnot just\b", "'not just X': say the thing itself"),
    (r"\bit'?s not\b[^.?!]{1,40}[,.;]\s*it'?s\b", "'it's not X, it's Y': say Y"),
    (r"\bnot because\b", "'not because X': give the reason itself"),
    (r"\bno \w+[.,] no \w+", "negation list ('No X. No Y.'): say what does happen"),
    (r"(?:^|[.!?]\s+)(?:the|and the|and)\s+\w+(?:\s\w+)?\?\s+\S", "short question that the writer answers at once"),
    (r"\b(?:the best part|here's the thing|the result|the catch)\b\s*[:?]", "colon or question reveal: say it straight"),
    (r"[^,.?!]+, [^,.?!]+,? and [^,.?!]+", "list of three: keep one item, or give each its own beat"),
    (r"\b\w+, \w+, \w+\b", "list of three: keep one item, or give each its own beat"),
]

STOP = set("""a an and are as at be but by can do does for from had has have how i if in into is it
its just let me my of on or our so than that the their them then there these they this to up was we
what when where which who why will with you your yours it's that's there's what's here here's i'm
i'll don't does it's should would could about more most some very really""".split())

UNITS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
         "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
         "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
         "nineteen": 19}
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
        "eighty": 80, "ninety": 90}
SCALES = {"hundred": 100, "thousand": 1000, "million": 1000000}

VOICE_HEADS = {"voice", "spoken", "vo", "voiceover", "voice-over", "line"}
TIME_HEADS = {"time", "t", "slot", "when"}
SCREEN_HEADS = {"on screen", "on-screen", "picture", "visual", "screen", "shot", "on screen text"}
SILENT = re.compile(r"^\W*(music only|music|no voice|silence|silent|none|n/a)?\W*$", re.I)


def clean_cell(s):
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"[*_`]", "", s)
    return s.strip()


def voice_text(cell):
    s = clean_cell(cell)
    s = re.sub(r"\[[^\]]*\]|\([^)]*\)", " ", s)          # directions
    s = re.sub(r"(?m)^\s*[A-Z][A-Z ]{1,14}:\s*", "", s)    # SPEAKER:
    s = s.replace("\u201c", "").replace("\u201d", "").replace('"', "")
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("\u2026", "...")
    s = s.strip()
    return "" if SILENT.match(s) else s


def words(s):
    return [w for w in re.split(r"\s+", re.sub(r"[^\w'\-\s]", " ", s)) if re.search(r"\w", w)]


def sentences(s):
    parts = re.split(r"(?<=[.?!])\s+|\n+|(?<=\.\.\.)\s*", s)
    return [p.strip() for p in parts if p and re.search(r"\w", p)]


def parse_time(s):
    s = s.strip().lower().replace("s", "").strip()
    m = re.fullmatch(r"(\d+):(\d\d(?:\.\d+)?)", s)
    if m:
        return int(m.group(1)) * 60 + float(m.group(2))
    m = re.fullmatch(r"\d+(?:\.\d+)?", s)
    return float(s) if m else None


def parse_range(cell):
    c = clean_cell(cell).replace(EN_DASH, "-").replace(EM_DASH, "-")
    c = re.sub(r"\s+to\s+", "-", c)
    bits = [b for b in c.split("-") if b.strip()]
    if len(bits) != 2:
        return None
    a, b = parse_time(bits[0]), parse_time(bits[1])
    return (a, b) if a is not None and b is not None and b > a else None


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse_takes(text):
    """Returns a list of takes: {name, rows:[{n, time, voice, screen, raw_voice}]}."""
    lines = text.split("\n")
    takes, heads, i = [], [], 0
    while i < len(lines):
        ln = lines[i]
        m = re.match(r"^(#{1,6})\s+(.*)", ln)
        if m:
            heads.append((len(m.group(1)), m.group(2).strip()))
        if ln.lstrip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:\-|]+\|\s*$", lines[i + 1]):
            cols = [re.sub(r"[*_`]", "", c).strip().lower() for c in split_row(ln)]
            vi = next((k for k, c in enumerate(cols) if c in VOICE_HEADS), None)
            ti = next((k for k, c in enumerate(cols) if c in TIME_HEADS), None)
            si = next((k for k, c in enumerate(cols) if c in SCREEN_HEADS), None)
            j, rows = i + 2, []
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                cells = split_row(lines[j])
                if vi is not None and vi < len(cells):
                    rows.append({
                        "n": len(rows) + 1,
                        "time": parse_range(cells[ti]) if ti is not None and ti < len(cells) else None,
                        "time_raw": cells[ti] if ti is not None and ti < len(cells) else "",
                        "raw_voice": cells[vi],
                        "voice": voice_text(cells[vi]),
                        "screen": clean_cell(cells[si]) if si is not None and si < len(cells) else None,
                    })
                j += 1
            if vi is not None and rows:
                top = [h for h in heads if h[0] <= 2]
                name = (top[-1][1] if top else (heads[-1][1] if heads else "script"))
                takes.append({"name": name, "rows": rows, "has_time": ti is not None, "has_screen": si is not None})
            i = j
            continue
        i += 1
    return takes


def file_setting(text, key):
    m = re.search(r"(?im)^\W*" + key + r"\W*:\W*([^\n|]+)$", text)
    return m.group(1).strip() if m else None


def spoken_numbers(s):
    """Numbers in a spoken line: digits, and number words of 3 or more."""
    found = [(m.group(0), re.sub(r"[,]", "", m.group(0)).rstrip(".")) for m in re.finditer(r"(?<![A-Za-z])\d[\d,]*(?:\.\d+)?", s)]
    toks = re.findall(r"[a-z]+", s.lower().replace("-", " "))
    cur, total, phrase = 0, 0, []

    def flush():
        nonlocal cur, total, phrase
        n = total + cur
        if phrase and n >= 3 and not (len(phrase) == 1 and phrase[0] in ("a", "and")):
            found.append((" ".join(phrase), str(n)))
        cur, total, phrase = 0, 0, []

    for k, t in enumerate(toks):
        nxt = toks[k + 1] if k + 1 < len(toks) else ""
        if t in UNITS:
            cur += UNITS[t]; phrase.append(t)
        elif t in TENS:
            cur += TENS[t]; phrase.append(t)
        elif t == "hundred":
            cur = max(cur, 1) * 100; phrase.append(t)
        elif t in ("thousand", "million"):
            total += max(cur, 1) * SCALES[t]; cur = 0; phrase.append(t)
        elif t == "a" and nxt in SCALES:
            phrase.append(t)
        elif t == "and" and phrase and (nxt in UNITS or nxt in TENS):
            phrase.append(t)
        else:
            flush()
    flush()
    return found


def check_take(take, cfg, facts_text):
    res = []

    def add(level, kind, msg):
        res.append((level, kind, msg))

    rows = take["rows"]
    voiced = [r for r in rows if r["voice"]]
    if not voiced:
        add("FAIL", "voice", "no spoken line found in the Voice column")
        return res, ""
    line_rate, rate, max_line = cfg["line_rate"], cfg["rate"], cfg["max_line"]
    timed = [r for r in rows if r["time"]]
    length = cfg["length"] or (max(r["time"][1] for r in timed) if timed else None)

    all_voice = " ".join(r["voice"] for r in voiced)
    n_words = len(words(all_voice))
    speech = n_words / line_rate
    sents = [(r, s) for r in voiced for s in sentences(r["voice"])]
    longest = max(len(words(s)) for _, s in sents)
    stats = f"words {n_words} | speech {speech:.1f} s at {line_rate:g} w/s | longest line {longest} words"

    # length and word budget
    if length:
        budget = round(length * rate)
        share = speech / length
        stats += f" | limit {length:g} s | budget {budget:.0f} words at {rate:g} w/s | voice share {share:.0%}"
        if n_words > round(budget * 1.1):
            add("FAIL", "budget", f"{n_words} words, the budget is {budget:.0f} (with 10% for a fast read: {budget * 1.1:.0f}). Cut words, or ask for a longer limit.")
        elif n_words > budget:
            add("WARN", "budget", f"{n_words} words is over the budget of {budget:.0f}: it needs a fast read")
        silent_beats = [r for r in rows if not r["voice"]]
        if share < 0.6 and not silent_beats:
            add("WARN", "budget", f"the voice fills {share:.0%} of the video. Add lines, or mark the music-only beats on purpose.")
    else:
        add("WARN", "length", "no length given (flag --length or a 'length: 45s' line): the word budget is not checked")

    # timing
    if take["has_time"]:
        for r in rows:
            if not r["time"]:
                add("FAIL", "timing", f"beat {r['n']}: time '{r['time_raw']}' is not start-end (0:00-0:04)")
        for a, b in zip(timed, timed[1:]):
            if abs(a["time"][1] - b["time"][0]) > 0.05:
                add("WARN", "timing", f"gap or overlap between beat {a['n']} (ends {a['time'][1]:g} s) and beat {b['n']} (starts {b['time'][0]:g} s)")
        if timed and cfg["length"]:
            end = max(r["time"][1] for r in timed)
            if end > cfg["length"] + 0.05:
                add("FAIL", "length", f"the table ends at {end:g} s, the limit is {cfg['length']:g} s")
            elif end < cfg["length"] - 0.5:
                add("WARN", "length", f"the table ends at {end:g} s, the limit is {cfg['length']:g} s")
        for r in timed:
            if not r["voice"]:
                continue
            w = len(words(r["voice"]))
            slot = r["time"][1] - r["time"][0]
            need = w / line_rate
            if need > slot:
                add("FAIL", "pace", f"beat {r['n']} ({r['time_raw']}): {w} words need {need:.1f} s, the slot is {slot:.1f} s")
            elif need + 0.3 > slot:
                add("WARN", "pace", f"beat {r['n']} ({r['time_raw']}): {w} words need {need:.1f} s in a {slot:.1f} s slot, no room for a breath")
        first = voiced[0]
        if first["time"]:
            if first["time"][0] > 1.0:
                add("WARN", "hook", f"the first spoken line starts at {first['time'][0]:g} s: the hook starts in the first second")
        last = voiced[-1]
        if last["time"] and length:
            hold = length - (last["time"][0] + len(words(last["voice"])) / line_rate)
            if hold < 1.5:
                add("WARN", "ending", f"about {max(hold, 0):.1f} s after the last word: keep 1.5 s or more for the end card")

    # hook
    hook = sentences(voiced[0]["voice"])[0]
    hw = len(words(hook))
    if hw / line_rate > cfg["hook"] * 1.1:
        add("WARN", "hook", f"the first line is {hw} words, about {hw / line_rate:.1f} s: the hook must land in {cfg['hook']:g} s")
    low = hook.lower()
    for p in WEAK_OPENERS:
        if low.startswith(p):
            add("FAIL", "hook", f"opens with '{p.strip()}': open on the viewer's want, the result or the big question")
    if cfg["name"] and cfg["name"].lower() in low:
        add("WARN", "hook", "the first line leads with the product name: lead with the viewer, keep the name for the reveal")

    # lines
    for r, s in sents:
        w = len(words(s))
        if w > max_line * 1.5:
            add("FAIL", "line", f"beat {r['n']}: {w} words in one sentence (max {max_line}): '{s[:60]}'")
        elif w > max_line:
            add("WARN", "line", f"beat {r['n']}: {w} words in one sentence (max {max_line}): '{s[:60]}'")
    for r in voiced:
        v = r["raw_voice"]
        if EM_DASH in v or EN_DASH in v:
            add("FAIL", "dash", f"beat {r['n']}: em or en dash in the voice line. Use a full stop or a comma.")
        if "!" in r["voice"]:
            add("FAIL", "tone", f"beat {r['n']}: exclamation mark in the voice line")
        if re.search(r"\d", r["voice"]):
            add("WARN", "numbers", f"beat {r['n']}: write numbers as they are said ('seven hundred'), so the word count is true")
        if re.search(r"\bv\d+(?:\.\d+)*\b|\bversion \d", r["voice"], re.I):
            add("WARN", "name", f"beat {r['n']}: version word in the voice line")
        if r["screen"] is not None and (EM_DASH in r["screen"]):
            add("WARN", "dash", f"beat {r['n']}: em dash in the on-screen text")
    run = 0
    for r, s in sents + [(None, "x x x x")]:
        if len(words(s)) <= 2:
            run += 1
            last_r = r
        else:
            if run >= 3:
                add("WARN", "rhythm", f"{run} fragments in a row near beat {last_r['n']}: keep them only when each one has its own picture")
            run = 0

    # banned words and machine patterns
    for r in voiced:
        lv = " " + r["voice"].lower() + " "
        for p in cfg["ban"]:
            if re.search(r"(?<![\w-])" + re.escape(p) + r"(?![\w-])", lv):
                add("FAIL", "banned", f"beat {r['n']}: '{p}'. Say the fact it stands for.")
        seen = set()
        for pat, why in MACHINE_PATTERNS:
            m = re.search(pat, r["voice"], re.I)
            if m and why not in seen:
                seen.add(why)
                add("WARN", "machine", f"beat {r['n']}: {why} ('{m.group(0).strip()[:40]}')")

    # facts
    for r in voiced:
        for said, digits in spoken_numbers(r["voice"]):
            if facts_text is None:
                add("WARN", "fact", f"beat {r['n']}: number '{said}' and no facts file or fact section to check it")
            elif digits not in re.sub(r"(?<=\d),(?=\d)", "", facts_text):
                add("FAIL", "fact", f"beat {r['n']}: number '{said}' ({digits}) is not in the facts")
        lv = r["voice"].lower()
        for a in ABSOLUTES:
            if re.search(r"(?<![\w-])" + re.escape(a) + r"(?![\w-])", lv):
                if facts_text is None or not re.search(r"(?<![\w-])" + re.escape(a) + r"(?![\w-])", facts_text.lower()):
                    add("WARN", "fact", f"beat {r['n']}: '{a}' is an absolute. It needs a source that says '{a}', or drop the word.")
        for s in sentences(r["voice"]):
            if re.match(r"(?i)^(just |only )?(one|a single)\b", s) and len(words(s)) <= 4 or re.search(r"(?i)\b(only one|just one|a single|one (prop|line|command|click|step|prompt|file|setting|flag))\b", s):
                add("WARN", "fact", f"beat {r['n']}: count claim '{s[:40]}'. Check that it is true on the product.")

    # callback and end card
    key = {w.lower().strip("'") for w in words(hook) if len(w) > 3 and w.lower() not in STOP}
    tail = " ".join(r["voice"] for r in voiced[-2:]).lower() if len(voiced) > 2 else ""
    tail_words = {w.strip("'") for w in words(tail)}
    if key and tail and not any(k in tail_words or k.rstrip("s") in tail_words or k + "s" in tail_words for k in key):
        add("WARN", "callback", "no word of the hook comes back in the last two spoken beats: the close must pay off the hook")
    if take["has_screen"] and not (rows[-1]["screen"] or "").strip():
        add("WARN", "ending", "the last beat has nothing on screen: end on the address and one action")
    return res, stats


def main():
    ap = argparse.ArgumentParser(description="Checks a short video script by numbers.")
    ap.add_argument("script")
    ap.add_argument("--length", type=float)
    ap.add_argument("--rate", type=float)
    ap.add_argument("--line-rate", type=float, dest="line_rate")
    ap.add_argument("--max-line", type=int, dest="max_line")
    ap.add_argument("--hook", type=float)
    ap.add_argument("--facts")
    ap.add_argument("--ban")
    ap.add_argument("--name")
    a = ap.parse_args()
    if not os.path.isfile(a.script):
        print(f"no such file: {a.script}", file=sys.stderr)
        sys.exit(2)
    text = open(a.script, encoding="utf-8").read()

    def num(flag, key, default):
        if flag is not None:
            return flag
        v = file_setting(text, key)
        m = re.search(r"\d+(?:\.\d+)?", v) if v else None
        return float(m.group(0)) if m else default

    cfg = {
        "length": num(a.length, "length", None),
        "rate": num(a.rate, "rate", 2.5),
        "line_rate": num(a.line_rate, r"line[ -]rate", 3.5),
        "max_line": int(num(a.max_line, r"max[ -]line", 12)),
        "hook": a.hook if a.hook is not None else 3.0,
        "name": a.name,
        "ban": list(HYPE),
    }
    if a.ban:
        cfg["ban"] += [l.strip().lower() for l in open(a.ban, encoding="utf-8") if l.strip() and not l.startswith("#")]

    facts_path = a.facts or file_setting(text, "facts")
    facts_text = None
    if facts_path:
        p = facts_path if os.path.isabs(facts_path) else os.path.join(os.path.dirname(os.path.abspath(a.script)), facts_path)
        if os.path.isfile(p):
            facts_text = open(p, encoding="utf-8").read()
        elif a.facts:
            print(f"no such facts file: {p}", file=sys.stderr)
            sys.exit(2)
    sec = re.findall(r"(?ims)^#{1,6}\s*[^\n]*\b(?:facts?|sources?)\b[^\n]*\n(.*?)(?=^#{1,6}\s|\Z)", text)
    if sec and facts_text is None:
        facts_text = "\n".join(sec)

    takes = parse_takes(text)
    if not takes:
        print("FAIL table: no table with a Voice column found (| # | Time | Voice | On screen |)")
        sys.exit(1)
    bad = False
    for t in takes:
        res, stats = check_take(t, cfg, facts_text)
        print(f"== {t['name']}")
        if stats:
            print(stats)
        for level, kind, msg in res:
            print(f"{level} {kind}: {msg}")
        nf = sum(r[0] == "FAIL" for r in res)
        nw = sum(r[0] == "WARN" for r in res)
        print(f"{nf} fail, {nw} warn\n")
        bad = bad or nf > 0
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
