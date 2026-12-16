#!/usr/bin/env python3
"""Scan staged corpus files against a pattern file.

Two pattern files ship as templates and do different jobs.

  redaction-patterns.yaml  things that must not reach the index at all:
                           credentials, real device identities, lab addressing,
                           internal-only detail.

  voice-patterns.yaml      prose that is factually fine but reads wrong when the
                           agent quotes it to a customer: corrections of other
                           documents, imperatives to the reader, talk tracks.

Both are gates. Nothing stages until both come back clean, or until a match has
been read and recorded as a known false positive.

  python3 scan.py --patterns voice-patterns.yaml --path staging/2026-01-01/files
  python3 scan.py --patterns redaction-patterns.yaml --path corpus/ --quiet

Exit status is 1 if any pattern matched or any file could not be read as text,
so it can gate a build. Every file under --path is either scanned or listed as
NOT SCANNED: a Word document or a PDF is not clean just because this script
can't see inside it. Convert it to text, or pass --exclude to accept it.

A match is a reading list, not a verdict. A pattern written to catch a claim
also matches the document that denies it. Read every hit before acting.
"""
import argparse
import pathlib
import re
import sys

import yaml

SKIP_DIRS = {".git", "__pycache__"}


def read_text(path):
    """The file's text, or None when it can't be read as text.

    Decided by content, not by suffix. A suffix list is how a credential in a
    .log or a .docx gets reported as clean: the file is never opened, and
    nothing says so.
    """
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            return data.decode("utf-16")
        except UnicodeDecodeError:
            return None
    if data.startswith(b"%PDF-") or b"\x00" in data:
        return None
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        # Legacy single-byte text decodes as latin-1, and ASCII patterns still
        # match in it. Control characters mean it was never text.
        if any(b < 32 and b not in b"\t\n\f\r" for b in data):
            return None
        return data.decode("latin-1")


def files_under(path, exclude=()):
    """Files under `path`, minus anything matching an exclude regex.

    A pattern file lists the very strings it is hunting for, so scanning it
    reports itself and buries the real hits. Exclude it rather than weakening
    the patterns.
    """
    p = pathlib.Path(path)
    found = [p] if p.is_file() else sorted(
        f for f in p.rglob("*")
        if f.is_file() and not SKIP_DIRS & set(f.relative_to(p).parts))
    rx = [re.compile(e) for e in exclude]
    return [f for f in found if not any(r.search(str(f)) for r in rx)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--patterns", required=True)
    ap.add_argument("--path", required=True)
    ap.add_argument("--quiet", action="store_true", help="print only failures")
    ap.add_argument("--exclude", action="append", default=[], metavar="REGEX",
                    help="skip paths matching this regex (repeatable). Use it "
                         "for the pattern file itself.")
    ap.add_argument("--max-hits", type=int, default=8,
                    help="lines to show per pattern before truncating")
    args = ap.parse_args()

    spec = yaml.safe_load(pathlib.Path(args.patterns).read_text(encoding="utf-8"))
    patterns = spec.get("patterns") or []
    if not patterns:
        print(f"no patterns in {args.patterns}", file=sys.stderr)
        return 2

    targets = files_under(args.path, args.exclude)
    if not targets:
        print(f"no files under {args.path}", file=sys.stderr)
        return 2

    texts, unscanned = [], []
    for f in targets:
        text = read_text(f)
        if text is None:
            unscanned.append(f)
        else:
            texts.append((f, text))

    print(f"{spec.get('name', args.patterns)}   {len(texts)} file(s) under {args.path}\n")
    failed = 0
    for entry in patterns:
        name = entry["name"]
        try:
            rx = re.compile(entry["re"], re.I if entry.get("ignore_case", True) else 0)
        except re.error as e:
            print(f"BAD PATTERN  {name}: {e}", file=sys.stderr)
            failed += 1
            continue

        hits = []
        for f, text in texts:
            for i, line in enumerate(text.split("\n"), 1):
                if rx.search(line):
                    hits.append((f, i, line.strip()[:150]))

        if hits:
            failed += 1
            print(f"FAIL  {name}")
            if entry.get("why"):
                print(f"      {entry['why']}")
            for f, i, line in hits[:args.max_hits]:
                print(f"      {f}:{i}:{line}")
            if len(hits) > args.max_hits:
                print(f"      ... and {len(hits) - args.max_hits} more")
            print()
        elif not args.quiet:
            print(f"ok    {name}")

    if unscanned:
        print(f"\nNOT SCANNED  {len(unscanned)} file(s) this script can't read as text")
        for f in unscanned:
            print(f"      {f}")
        print("      Convert each one to text and scan that, or accept it with --exclude.")

    print()
    if failed or unscanned:
        if failed:
            print(f"{failed} pattern(s) matched. Read every hit before staging.")
        if unscanned:
            print(f"{len(unscanned)} file(s) not scanned. This is not a clean result.")
        if spec.get("footer"):
            print("\n" + spec["footer"])
        return 1
    print(f"clean across {len(texts)} file(s).")
    if spec.get("footer"):
        print("\n" + spec["footer"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
