#!/usr/bin/env python3
"""Flag unclear, wordy, vague or jargon-heavy wording in prose.

Usage: check_prose.py [--known ABC,DEF] [FILE ...]
Reads standard input when no file is given.

Each finding is a suggestion for a person to judge. The script skips code blocks, inline code,
link targets, URLs and HTML comments. It exits 1 when it has findings.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

LONG_SENTENCE_WORDS = 30
PASSIVE = re.compile(
    r"\b(is|are|was|were|be|been|being) (\w+ed|built|done|made|given|taken|written|sent|shown|seen|run|set|kept|left|found)\b",
    re.I,
)
"""Reported as one summary line, because many passive phrases are fine and a line each buries the real findings."""

KNOWN_ACRONYMS = {
    "AI", "API", "AWS", "CD", "CI", "CLI", "CPU", "CSS", "CSV", "DNS", "GB", "GPU", "HTML", "HTTP",
    "HTTPS", "ID", "IP", "JSON", "KB", "MB", "OK", "OS", "PDF", "PR", "RAM", "SDK", "SQL", "SSH", "TLS",
    "UI", "URL", "UTC", "UX", "VM", "YAML",
    "D1", "D2", "DEC", "FR", "NFR", "SR", "KD",
    "NOT", "MUST", "NEVER", "ALWAYS", "ONLY", "SHOULD", "MAY", "TODO", "NOTE", "WARNING", "ERROR",
    "CHECK", "INFO", "DEBUG", "GET", "POST", "PUT", "PATCH", "DELETE", "HEAD",
}
"""Acronyms a reader on the project knows without a definition, plus capitalised words that are not acronyms.

The fourth row holds this repo's design and decision IDs: D1 and D2 designs, their FR, NFR, SR and KD
items, and DEC entries in the decision log.
"""

WORDY = {
    r"in order to": "to",
    r"(is|are) able to": "can",
    r"has the ability to": "can",
    r"in the event that": "if",
    r"prior to": "before",
    r"subsequent to": "after",
    r"with (regard|respect) to|in regard to": "about",
    r"(due|owing) to the fact that": "because",
    r"a large number of": "many",
    r"at (this point in time|the present time)": "now",
    r"for the purpose of": "to, or for",
    r"as a means of": "to",
    r"whether or not": "whether",
    r"each and every": "each",
    r"first and foremost": "first",
    r"make a decision": "decide",
    r"take into (account|consideration)": "consider",
    r"(it is worth noting|it should be noted|it is important to note) that": "delete it and state the point",
    r"in terms of": "rephrase with about, for or in",
    r"the fact that": "rephrase without it",
}

PATTERNS: list[tuple[str, str]] = [
    (r"\b(simply|just|easily|obviously|basically|essentially|trivially|merely|of course|needless to say)\b",
     "minimizer: delete it"),
    (r"\b(very|really|quite|fairly|somewhat|actually|arguably|truly|extremely)\b",
     "intensifier: delete it, or give the number"),
    (r"\b(robust|seamless(ly)?|comprehensive|leverag\w*|utili[sz]\w*|streamlin\w*|enhanc\w*|holistic|powerful|"
     r"cutting-edge|empower\w*|unlock\w*|elevat\w*|delv\w*|pivotal|paramount|myriad|plethora|tapestry|landscape|"
     r"realm|testament|crucial|vital|intricate|meticulous\w*|foster\w*|harness\w*|underscor\w*|showcas\w*|boasts?)\b",
     "sales or filler word: say what it does instead"),
    (r"\b(touch base|circle back|bandwidth|low-hanging fruit|deep[- ]dive|double-click|north star|boil the ocean|"
     r"net-net|sociali[sz]e|learnings|synergy|value-add|mission-critical|game[- ]changer|move the needle|"
     r"out of the box|at scale|operationali[sz]e|productioni[sz]e|ideate|paradigm|going forward|moving forward|"
     r"at the end of the day)\b",
     "business jargon: use the plain meaning"),
    (r"\b(various|misc(ellaneous)?|some changes|minor tweaks|tweaks?|clean-?ups?|stuff|things|etc\.?|and so on|"
     r"and more|appropriate(ly)?|properly|as needed|as required|relevant|certain cases|in some cases|numerous|"
     r"a lot of|lots of|aspects?|significant(ly)?|optimal(ly)?|optimi[sz]\w*)\b",
     "vague: name the items, the condition or the number"),
    (r"\b(improv\w*|better) (handling|performance|experience|support|reliability)\b",
     "vague: say what happens now, with a number if there is one"),
    (r"\b(carr(y|ies|ied|ying)|hold(s|ing)?|answer(s|ed)?|sits?|lands?|landed|survives?|honou?rs?|vouch\w*|"
     r"knows?|wants?|believes?|lives (in|at|on))\b",
     "figurative verb: use the literal one, such as contains, includes, returns, stores, runs, accepts or refuses"),
    (r"\b(previously|used to|formerly|recently)\b",
     "history: fine for a change or its reason, but describe how things work now in a document"),
    (r"\be\.g\.", "write 'for example'"),
    (r"\bi\.e\.", "write 'that is', or rephrase"),
    (r"\band/or\b", "write 'or', or 'and', or both options in full"),
    (r"\w\(s\)", "pick the singular or the plural"),
]


def prose_lines(text: str) -> list[tuple[int, str]]:
    """Return the text's prose lines with their line numbers, without code, link targets, URLs or comments."""
    text = re.sub(r"<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    lines, in_code = [], False
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        line = re.sub(r"`[^`]*`", "code", line)
        line = re.sub(r"\]\([^)]*\)", "]", line)
        line = re.sub(r"https?://\S+", "link", line)
        lines.append((number, line))
    return lines


def check_text(text: str, known: set[str] | None = None) -> list[str]:
    """Return a 'CHECK line N: ...' finding for each unclear, wordy, vague or jargon-heavy phrase in the text."""
    known_acronyms = KNOWN_ACRONYMS | (known or set())
    findings: list[str] = []
    lines = prose_lines(text)
    defined = {m.group(1) for _, line in lines for m in re.finditer(r"\(([A-Z][A-Z0-9]{1,5})s?\)", line)}
    defined |= {m.group(1) for _, line in lines for m in re.finditer(r"\b([A-Z][A-Z0-9]{1,5})s? \(", line)}
    reported: set[str] = set()
    passive_lines: list[int] = []

    for number, line in lines:
        if PASSIVE.search(line):
            passive_lines.append(number)
        if re.search(r"[—–]| -- ", line):
            findings.append(f"CHECK line {number}: dash: use a full stop, a comma or 'because'")
        if ";" in line:
            findings.append(f"CHECK line {number}: semicolon: split into two sentences")
        for pattern, replacement in WORDY.items():
            for match in re.finditer(rf"\b{pattern}\b", line, flags=re.I):
                findings.append(f"CHECK line {number}: '{match.group(0)}' wordy: {replacement}")
        for pattern, message in PATTERNS:
            for match in re.finditer(pattern, line, flags=re.I):
                findings.append(f"CHECK line {number}: '{match.group(0)}' {message}")
        # (?!-\d) skips the project part of an ID such as a Jira key (KEY-123) or a requirement (FR-4).
        for match in re.finditer(r"\b([A-Z][A-Z0-9]{1,5})(s?)\b(?!-\d)", line):
            acronym = match.group(1)
            if acronym in known_acronyms or acronym in defined or acronym in reported or acronym.isdigit():
                continue
            reported.add(acronym)
            findings.append(f"CHECK line {number}: '{acronym}' acronym: spell it out on first use, "
                            f"as 'Full Name ({acronym})', or use the plain name")
        text_only = re.sub(r"^\s*([-*]|\d+\.|#+|\|)\s*", "", line)
        for sentence in re.split(r"(?<=[.!?])\s+", text_only):
            words = len(sentence.split())
            if words > LONG_SENTENCE_WORDS:
                findings.append(f"CHECK line {number}: sentence of {words} words: split it")
    if passive_lines:
        findings.append(f"CHECK passive voice on lines {', '.join(map(str, passive_lines))}: "
                        "name who or what does it wherever the reader needs to know")
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--known", default="", help="extra acronyms the readers know, comma-separated")
    parser.add_argument("files", nargs="*", type=Path)
    args = parser.parse_args()
    known = {a.strip() for a in args.known.split(",") if a.strip()}

    sources = [(str(f), f.read_text(encoding="utf-8")) for f in args.files] or [("stdin", sys.stdin.read())]
    total = 0
    for name, text in sources:
        findings = check_text(text, known)
        total += len(findings)
        for finding in findings:
            print(f"{name}: {finding}" if len(sources) > 1 else finding)
    if not total:
        print("OK: no findings")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
