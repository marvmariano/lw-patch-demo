#!/usr/bin/env python3
"""Check a PR title and body against the open-pr skill's rules.

Usage: check-pr.py --title "<title>" [--no-ticket] [BODY.md]
Reads the body from standard input when no file is given. The title must start with its Jira key,
such as [KEY-123], unless --no-ticket says the PR has no ticket.

Prints one line per finding. ERROR lines break a rule and must be fixed. CHECK lines flag wording
that is usually unclear or banned. Fix each one, or keep it only when it is the plain, literal word.
The wording checks come from the plain-english skill. Exits 1 when there is an ERROR.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plain-english" / "scripts"))
from check_prose import check_text, prose_lines  # noqa: E402

TITLE_MAX_CHARS = 72
ALLOWED_HEADINGS = {
    "summary",
    "testing",
    "design",
    "demo",
    "screenshots",
    "compatibility",
    "for reviewers",
    "options considered",
    "size",
    "before merge",
}
BANNED_HEADINGS = {
    "changes": "restates the diff. Put what the diff can't show in the Summary",
    "what changes": "restates the diff. Put what the diff can't show in the Summary",
    "what changed": "restates the diff. Put what the diff can't show in the Summary",
    "test plan": "call it ## Testing, with what ran as plain bullets",
    "rollout": "put apply order and effects under Compatibility, or in the Summary",
    "not in this pr": "leave it out, or name the follow-up ticket in For reviewers",
    "the defect": "describe what the PR delivers, and open with Summary",
    "notes": "use For reviewers, or Design for merge order with a design PR",
}
TICKET_KEYS = re.compile(r"^(\[[A-Z][A-Z0-9]+-\d+\])+ ")
"""One or more Jira keys in brackets at the start of a title, such as [KEY-123][KEY-124]."""
ATTRIBUTION = re.compile(
    r"generated with|co-authored-by|🤖|ai-generated|written by (ai|claude)|claude\.ai/code", re.I
)
PR_WORD_CHECKS: list[tuple[str, str]] = [
    (r"\b(now also|this round|review (round|fixes|feedback)|per review|as discussed|addressed|rebased|fixups?|merged main)\b",
     "branch history: describe the result, not how the branch got there"),
    (r"\b(change ?log|v)\s?\d+\.\d+\b", "diff fact: version numbers go stale, and the pin files hold them"),
    (r"\b\d[\d,]* words\b", "diff fact: word counts go stale, and the write-design counter prints them"),
    (r"^\s*[-*] \[[ xX]\]", "checkbox: list what ran as a plain bullet, and say what didn't run"),
]
SUMMARY_MAX_BULLETS = 6


def check(title: str, body: str, ticket: bool = True) -> list[str]:
    findings: list[str] = []
    summary_text = TICKET_KEYS.sub("", title, count=1)

    if ticket and not TICKET_KEYS.match(title):
        findings.append(
            "ERROR title: start with the Jira ticket key in brackets, such as [KEY-123]."
            " Pass --no-ticket for a PR without a ticket"
        )
    if len(title) > TITLE_MAX_CHARS:
        findings.append(f"ERROR title: {len(title)} characters. Keep it to {TITLE_MAX_CHARS}")
    if title.rstrip().endswith("."):
        findings.append("ERROR title: drop the full stop at the end")
    if summary_text[:1].islower():
        findings.append("ERROR title: start with a capital letter and a verb, such as Add, Run or Drop")
    if ATTRIBUTION.search(title) or ATTRIBUTION.search(body):
        findings.append("ERROR body: remove the AI attribution")
    findings += [f.replace("line 1:", "title:", 1) for f in check_text(summary_text)]

    headings = [(n, m.group(1).strip()) for n, line in enumerate(body.splitlines(), 1)
                if (m := re.match(r"^#{1,6}\s+(.*)$", line))]
    names = [h.lower() for _, h in headings]
    if not names or names[0] != "summary":
        findings.append("ERROR body: the first heading must be ## Summary")
    if "testing" not in names:
        findings.append("ERROR body: add a ## Testing section")
    for number, heading in headings:
        key = heading.lower()
        if key in BANNED_HEADINGS:
            findings.append(f"ERROR line {number}: '## {heading}' {BANNED_HEADINGS[key]}")
        elif key not in ALLOWED_HEADINGS:
            findings.append(f"CHECK line {number}: '## {heading}' is not a usual section. Keep it only if the PR needs it")

    summary = re.search(r"^## Summary\s*$(.*?)(?=^## |\Z)", body, flags=re.M | re.S)
    if summary:
        bullets = len(re.findall(r"^[-*] ", summary.group(1), flags=re.M))
        if bullets > SUMMARY_MAX_BULLETS:
            findings.append(f"CHECK Summary: {bullets} bullets. Keep about five that a reviewer needs and can't see in the diff")

    for number, line in prose_lines(body):
        for pattern, message in PR_WORD_CHECKS:
            for match in re.finditer(pattern, line, flags=re.I):
                findings.append(f"CHECK line {number}: '{match.group(0).strip()}' {message}")
    findings += check_text(body)
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--title", required=True)
    parser.add_argument("--no-ticket", action="store_true", help="the PR has no Jira ticket, so its title has no key")
    parser.add_argument("body", nargs="?", type=Path)
    args = parser.parse_args()
    body = args.body.read_text(encoding="utf-8") if args.body else sys.stdin.read()
    findings = check(args.title, body, ticket=not args.no_ticket)
    for finding in findings:
        print(finding)
    if not findings:
        print("OK: no findings")
    return 1 if any(f.startswith("ERROR") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
