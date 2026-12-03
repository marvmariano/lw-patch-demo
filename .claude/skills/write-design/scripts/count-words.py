#!/usr/bin/env python3
"""Count a design's words against the targets and caps in designs/how-we-design.md (Size).

It counts prose and tables, and skips HTML comments, fenced code blocks (Mermaid
included) and table delimiter rows. A D2's examples tables and its terms table
have their own allowance: words up to it are left out of the D2's counts, and
words over it count toward the whole D2.

Usage, from the repo root, in the toolkit container:
    python3 .claude/skills/write-design/scripts/count-words.py designs/<capability>/d2-<capability>.md

It prints a report and exits 0, even for a design over its cap, since only a
person decides to go over. It exits 2 on a usage error.
"""

import pathlib
import re
import sys

TARGETS = {
    # name: (target, cap)
    "d1": {"Whole D1": (1500, 2000)},
    "d2": {"Whole D2": (5000, 10000), "Design part": (2000, 3500)},
}
TABLE_ALLOWANCE = 1500
EXAMPLES_HEADER = ["id", "given", "when", "then", "rules"]
TERMS_HEADER = ["term", "meaning here", "owned by"]

COMMENT = re.compile(r"<!--.*?-->", re.S)
TEMPLATE_LINE = re.compile(r"design-template:\s*(d[12])\b")
DELIMITER_CELL = re.compile(r"^:?-{3,}:?$")
HAS_WORD = re.compile(r"[A-Za-z0-9]")


def cells(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def is_delimiter(line):
    return all(DELIMITER_CELL.match(cell) for cell in cells(line))


def word_count(line):
    return sum(1 for token in line.replace("|", " ").split() if HAS_WORD.search(token))


def kind_of(path, raw):
    match = TEMPLATE_LINE.search(raw)
    if match:
        return match.group(1)
    prefix = path.name[:3]
    if prefix in ("d1-", "d2-"):
        return prefix[:2]
    return None


def count(raw):
    """Return word counts by part: design, specification, other, and own-allowance tables."""
    counts = {"design": 0, "specification": 0, "other": 0, "tables": 0}
    part = "other"
    in_fence = False
    table = None  # None outside a table, "own" for examples and terms tables, "plain" otherwise
    for line in COMMENT.sub("", raw).splitlines():
        stripped = line.strip()
        if stripped.startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if stripped.startswith("## "):
            title = stripped[3:].strip().lower()
            part = title if title in ("design", "specification") else "other"
        if stripped.startswith("|"):
            if table is None:
                header = [cell.lower() for cell in cells(stripped)]
                table = "own" if header in (EXAMPLES_HEADER, TERMS_HEADER) else "plain"
            if is_delimiter(stripped):
                continue
            counts["tables" if table == "own" else part] += word_count(stripped)
            continue
        table = None
        counts[part] += word_count(stripped)
    return counts


def status(words, target, cap):
    if words > cap:
        return "OVER THE CAP"
    if words > target:
        return "over the target"
    return "ok"


def report(path):
    raw = path.read_text(encoding="utf-8")
    kind = kind_of(path, raw)
    if kind is None:
        print(f"{path}: not a design (no design-template line, and not named d1-* or d2-*)", file=sys.stderr)
        return False
    counts = count(raw)
    over_allowance = max(0, counts["tables"] - TABLE_ALLOWANCE)
    if kind == "d1":
        rows = [("Whole D1", sum(counts.values()))]
    else:
        whole = counts["design"] + counts["specification"] + counts["other"] + over_allowance
        rows = [("Whole D2", whole), ("Design part", counts["design"])]
    print(f"{path} ({kind.upper()})")
    for name, words in rows:
        target, cap = TARGETS[kind][name]
        print(f"  {name:<20} {words:>6,} words   target about {target:,}, cap {cap:,}   {status(words, target, cap)}")
    if kind == "d2":
        state = "OVER THE ALLOWANCE, the rest counts toward the whole D2" if over_allowance else "ok"
        print(f"  {'Examples and terms':<20} {counts['tables']:>6,} words   allowance {TABLE_ALLOWANCE:,}   {state}")
    return True


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    ok = True
    for name in argv[1:]:
        path = pathlib.Path(name)
        if not path.is_file():
            print(f"{name}: no such file", file=sys.stderr)
            ok = False
            continue
        ok = report(path) and ok
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
