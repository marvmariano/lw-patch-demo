#!/usr/bin/env python3
"""Print the trigger phrases of this repo's skills and flag phrases that more than one skill uses.

Each skill keeps its phrases in the `when_to_use` header field, or in `description` when it has no
`when_to_use`. Skills with `disable-model-invocation: true` are skipped, because only a person starts
them. Uses only the standard library, and always exits 0 so the slash command still shows output.
"""

import re
import sys
from itertools import combinations
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parents[2]
STOPWORDS = {"a", "an", "the", "this", "that", "of", "to", "for", "on", "in", "my", "it", "x"}
DOUBLE_QUOTED = re.compile(r'"([^"]+)"')
SINGLE_QUOTED = re.compile(r"(?<![A-Za-z])'([^']+)'(?![A-Za-z])")


def read_header(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    fields, key = {}, None
    for line in lines[1:]:
        if line.strip() == "---":
            break
        match = re.match(r"^([A-Za-z0-9_-]+):\s?(.*)$", line)
        if match and not line[:1].isspace():
            key, value = match.groups()
            fields[key] = "" if value.strip() in {">", ">-", "|", "|-"} else value
        elif key and line[:1].isspace():
            fields[key] = (fields[key] + " " + line.strip()).strip()
    for key, value in fields.items():
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] == '"':
            value = value[1:-1].replace('\\"', '"')
        elif len(value) >= 2 and value[0] == value[-1] == "'":
            value = value[1:-1].replace("''", "'")
        fields[key] = value
    return fields


def find_skills():
    skills = []
    for path in sorted(SKILLS_DIR.glob("*/SKILL.md")):
        header = read_header(path)
        if header.get("disable-model-invocation", "").lower() == "true":
            continue
        skills.append((header.get("name", path.parent.name), header))
    return skills


def phrases_in(text, skill_names):
    found = DOUBLE_QUOTED.findall(text) + SINGLE_QUOTED.findall(text)
    return [p.strip() for p in found if not p.startswith("/") and p.strip() not in skill_names]


def not_for(text):
    sentences = re.split(r"(?<=\.)\s+", text)
    return " ".join(s for s in sentences if s.lower().startswith("not for"))


def words(phrase):
    return [w for w in re.sub(r"[^a-z0-9]+", " ", phrase.lower()).split() if w not in STOPWORDS]


def shared_phrases(entries):
    """Returns (phrase, other phrase, skill, other skill, kind) rows for phrases that two skills both list."""
    rows, seen = [], set()
    for (skill_a, phrase_a), (skill_b, phrase_b) in combinations(entries, 2):
        if skill_a == skill_b:
            continue
        a, b = words(phrase_a), words(phrase_b)
        if not a or not b:
            continue
        if a == b:
            kind = "same"
        elif min(len(a), len(b)) >= 2 and len(set(a) & set(b)) / len(set(a) | set(b)) >= 0.6:
            kind = "similar"
        else:
            continue
        key = (frozenset({skill_a, skill_b}), " ".join(a), " ".join(b))
        if key not in seen:
            seen.add(key)
            rows.append((phrase_a, phrase_b, skill_a, skill_b, kind))
    return rows


def cell(text):
    return text.replace("|", "\\|") or "-"


def main():
    skills = find_skills()
    if not skills:
        print(f"Found no skills in {SKILLS_DIR}. The listing is broken, not empty.")
        return
    names = {name for name, _ in skills}

    print("## Trigger phrases of this repo's skills\n")
    print("| Skill | Trigger phrases | Not for |")
    print("|---|---|---|")
    entries = []
    for name, header in skills:
        text = header.get("when_to_use") or header.get("description", "")
        phrases = phrases_in(text, names)
        entries += [(f"`{name}`", p) for p in phrases]
        shown = ", ".join(f'"{p}"' for p in phrases) or "none: add a `when_to_use` field"
        print(f"| `{name}` | {cell(shown)} | {cell(not_for(text))} |")

    rows = shared_phrases(entries)
    print("\n## Phrases shared with another skill\n")
    if not rows:
        print("No skill shares a trigger phrase with another skill.")
    else:
        print("| Phrase | Skill | Other phrase | Other skill | Match |")
        print("|---|---|---|---|---|")
        for phrase_a, phrase_b, skill_a, skill_b, kind in rows:
            print(f'| "{cell(phrase_a)}" | {skill_a} | "{cell(phrase_b)}" | {skill_b} | {kind} |')

    print(f"\nCompared the {len(skills)} skills in `.claude/skills/` that Claude can start itself.")
    print("Personal skills, plugin skills and the skills that ship with Claude Code are not compared.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Could not list the trigger phrases: {error}")
    sys.exit(0)
