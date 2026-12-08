#!/usr/bin/env python3
"""Evidence tooling for /guest-board, over a local clone of
github.com/aakashg/growth-podcast-transcripts. Standard library only.

  board.py rank     --topics "evals|eval set; pricing|price" [--top 10]
  board.py evidence --guest "Name" --topics "..." [--max 12]
  board.py verify   REPORT.md

Topics are separated by ';'. Synonyms inside a topic are separated by '|'.
The transcript repo is found from --repo, then $GROWTH_POD_REPO, then
./growth-podcast-transcripts, then the current directory.
"""
import argparse
import json
import math
import os
import re
import sys
import unicodedata
from collections import defaultdict

SKIP_SPEAKERS = {"aakash gupta", "narrator", "speaker", "speakers", "unknown", "guest", "host"}


def is_guest(name):
    low = name.lower()
    return low not in SKIP_SPEAKERS and "(" not in low and not low.startswith("speaker")
TURN = re.compile(r"^\*\*(?P<name>[^*]+)\*\* \((?P<ts>\d{1,2}:\d{2}:\d{2})\)\s*$")


def find_repo(arg):
    for cand in (arg, os.environ.get("GROWTH_POD_REPO"), "growth-podcast-transcripts", "."):
        if cand and os.path.isfile(os.path.join(cand, "index.json")):
            return cand
    sys.exit("board.py: transcript repo not found. Clone it first:\n"
             "  git clone https://github.com/aakashg/growth-podcast-transcripts\n"
             "then pass --repo PATH or set GROWTH_POD_REPO.")


def secs(ts):
    h, m, s = (int(x) for x in ts.split(":"))
    return h * 3600 + m * 60 + s


def load_episodes(repo):
    with open(os.path.join(repo, "index.json"), encoding="utf-8") as fh:
        index = json.load(fh)
    episodes = []
    for row in index:
        path = os.path.join(repo, row["file"])
        if not os.path.isfile(path):
            continue
        turns, cur, sponsor = [], None, False
        with open(path, encoding="utf-8") as fh:
            body = fh.read().split("\n---\n", 1)[-1]
        for line in body.splitlines():
            if line.strip() == "<!-- sponsor -->":
                sponsor = True
                continue
            m = TURN.match(line.strip())
            if m:
                cur = {"speaker": m["name"].strip(), "ts": m["ts"], "text": "", "sponsor": sponsor}
                turns.append(cur)
                sponsor = False
                continue
            if cur is not None and line.strip():
                cur["text"] += (" " if cur["text"] else "") + line.strip()
        row = dict(row)
        row["turns"] = turns
        episodes.append(row)
    return episodes


def parse_topics(spec):
    topics = []
    for chunk in spec.split(";"):
        terms = [t.strip() for t in chunk.split("|") if t.strip()]
        if terms:
            pat = re.compile(r"\b(?:" + "|".join(re.escape(t) for t in terms) + r")\b", re.I)
            topics.append((terms[0], pat))
    if not topics:
        sys.exit("board.py: --topics is empty")
    return topics


def guest_turns(ep):
    for t in ep["turns"]:
        if t["sponsor"] or not is_guest(t["speaker"]) or len(t["text"]) < 40:
            continue
        yield t


def suspect(speaker, text):
    """A turn that names its own speaker in the third person, or reads like an ad,
    was probably said by someone else. Labels come from the transcript, not the audio."""
    first = speaker.split()[0]
    if len(first) > 2 and re.search(r"\b" + re.escape(first) + r"(?:'s)?\b", text):
        return f"names {first} in the third person"
    if re.search(r"\b(?:brought to you by|sponsored by|use code|promo code|go to \S+\.(?:com|ai|io))\b", text, re.I):
        return "reads like a sponsor spot"
    return ""


def link(ep, ts):
    url = ep.get("youtube_url") or ep.get("substack_url") or ""
    if "youtube.com" in url:
        url += ("&" if "?" in url else "?") + f"t={secs(ts)}"
    return url


def cmd_rank(a):
    topics = parse_topics(a.topics)
    hits = defaultdict(lambda: defaultdict(int))
    eps = defaultdict(set)
    for ep in load_episodes(find_repo(a.repo)):
        for t in guest_turns(ep):
            for label, pat in topics:
                n = len(pat.findall(t["text"]))
                if n:
                    hits[t["speaker"]][label] += n
                    eps[t["speaker"]].add(ep["date"])
    rows = []
    for spk, per in hits.items():
        covered = sum(1 for lbl, _ in topics if per.get(lbl))
        score = covered + sum(math.log1p(v) for v in per.values())
        rows.append((score, covered, spk, per))
    rows.sort(key=lambda r: (-r[0], r[2]))
    print(f"{'score':>6}  {'topics':>6}  guest  [hits per topic]  episodes")
    for score, covered, spk, per in rows[: a.top]:
        detail = ", ".join(f"{lbl}:{per[lbl]}" for lbl, _ in topics if per.get(lbl))
        print(f"{score:6.2f}  {covered:>3}/{len(topics):<2}  {spk}  [{detail}]  {', '.join(sorted(eps[spk]))}")
    print("\nSpecialists (most hits per topic):")
    for lbl, _ in topics:
        best = sorted(((per.get(lbl, 0), spk) for _, _, spk, per in rows), reverse=True)[:3]
        print(f"  {lbl}: " + ", ".join(f"{spk} ({n})" for n, spk in best if n))


def excerpt(text, pat, words=110):
    m = pat.search(text)
    toks = text.split()
    if len(toks) <= words or not m:
        return " ".join(toks[:words]) + (" ..." if len(toks) > words else "")
    at = len(text[: m.start()].split())
    lo = max(0, at - words // 3)
    hi = min(len(toks), lo + words)
    return ("... " if lo else "") + " ".join(toks[lo:hi]) + (" ..." if hi < len(toks) else "")


def cmd_evidence(a):
    topics = parse_topics(a.topics)
    want = a.guest.lower()
    found, seen = [], set()
    for ep in load_episodes(find_repo(a.repo)):
        for t in guest_turns(ep):
            if t["speaker"].lower() != want:
                continue
            labels = [lbl for lbl, pat in topics if pat.search(t["text"])]
            key = t["text"][:120]
            if not labels or key in seen:
                continue
            seen.add(key)
            pat = next(p for lbl, p in topics if lbl == labels[0])
            found.append((len(labels), ep, t, labels, excerpt(t["text"], pat)))
    if not found:
        print(f"No turns by '{a.guest}' match these topics. Check the spelling against `board.py rank`.")
        return
    found.sort(key=lambda f: (-f[0], f[1]["date"], secs(f[2]["ts"])))
    print(f"# Evidence: {a.guest} ({len(found)} matching turns, showing {min(a.max, len(found))})\n")
    for _, ep, t, labels, text in found[: a.max]:
        flag = suspect(t["speaker"], t["text"])
        print(f"## {ep['date']} {t['ts']}  [{', '.join(labels)}]" + (f"  SUSPECT LABEL: {flag}" if flag else ""))
        print(f"Episode: {ep['title']}")
        print(f"Link: {link(ep, t['ts'])}\n")
        print(text + "\n")


def norm(s):
    s = unicodedata.normalize("NFKD", s).replace("’", "'").replace("‘", "'")
    s = s.replace("“", '"').replace("”", '"')
    return re.sub(r"[^a-z0-9']+", " ", s.lower()).strip()


CITE = re.compile(
    r"\"(?P<quote>[^\"]{8,}?)\"\s*\((?P<name>[^,()]+),\s*(?P<date>\d{4}-\d{2}-\d{2}),?\s*(?P<ts>\d{1,2}:\d{2}:\d{2})\)")


def cmd_verify(a):
    with open(a.report, encoding="utf-8") as fh:
        report = fh.read().replace("“", '"').replace("”", '"')
    cites = list(CITE.finditer(report))
    if not cites:
        sys.exit('verify: no citations found. Expected: "quote" (Guest Name, YYYY-MM-DD, HH:MM:SS)')
    by_date = defaultdict(list)
    for ep in load_episodes(find_repo(a.repo)):
        by_date[ep["date"]].append(ep)
    fails = 0
    for c in cites:
        parts = [norm(p) for p in re.split(r"\.\.\.|…", c["quote"]) if norm(p)]
        name, ts = c["name"].strip(), secs(c["ts"])
        status = "NOT_FOUND"
        for ep in by_date.get(c["date"], []):
            for t in ep["turns"]:
                body = norm(t["text"])
                pos, ok = 0, True
                for p in parts:
                    i = body.find(p, pos)
                    if i < 0:
                        ok = False
                        break
                    pos = i + len(p)
                if not ok:
                    continue
                if t["speaker"].lower() != name.lower():
                    status = f"WRONG_SPEAKER (said by {t['speaker']})"
                    continue
                if abs(secs(t["ts"]) - ts) > a.tolerance:
                    status = f"WRONG_TIME (turn starts {t['ts']})"
                    continue
                flag = suspect(t["speaker"], t["text"])
                status = f"PASS*  (check the audio: turn {flag})" if flag else "PASS"
                break
            if status.startswith("PASS"):
                break
        if not status.startswith("PASS"):
            fails += 1
        print(f"{status:<10} {name}, {c['date']}, {c['ts']}: \"{c['quote'][:70]}\"")
    print(f"\n{len(cites) - fails}/{len(cites)} quotes verified.")
    sys.exit(1 if fails else 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", help="path to the growth-podcast-transcripts clone")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("rank", help="rank guests by evidence density on the topics")
    r.add_argument("--topics", required=True)
    r.add_argument("--top", type=int, default=10)
    e = sub.add_parser("evidence", help="one guest's turns that touch the topics")
    e.add_argument("--guest", required=True)
    e.add_argument("--topics", required=True)
    e.add_argument("--max", type=int, default=12)
    v = sub.add_parser("verify", help="check every quote in a report against the transcripts")
    v.add_argument("report")
    v.add_argument("--tolerance", type=int, default=5, help="seconds between cited and actual turn start")
    a = ap.parse_args()
    {"rank": cmd_rank, "evidence": cmd_evidence, "verify": cmd_verify}[a.cmd](a)


if __name__ == "__main__":
    main()
