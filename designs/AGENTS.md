# Designs: Agent Instructions

These instructions apply to work in `designs/`. The root [AGENTS.md](../AGENTS.md) still applies in full. [How We Design](./how-we-design.md) is the rulebook: this file is the workflow, and a short list of the rules broken most often. In Claude Code, the `write-design` and `amend-design` skills carry out this workflow.

## 1. Read first

Before any `Edit` or `Write` on a design (`d1-*.md` or `d2-*.md`), read each file that applies, whole, with the Read tool, in this session. A summary elsewhere, including this file, is not a substitute. In Claude Code, a hook blocks the edit until this agent has read `how-we-design.md`, and a subagent must read it itself.

| File | When |
|---|---|
| [how-we-design.md](./how-we-design.md) | Before any design edit |
| The template, [d1.md](./templates/d1.md) or [d2.md](./templates/d2.md) | Before creating a design |
| The [Design Index](./README.md) | Before any design edit, to find related or duplicate work |
| The [glossary](./glossary.md) | Before any design edit |
| The root [AGENTS.md](../AGENTS.md): Tech Stack, Terraform, Ansible and Security defaults | Before a D2 |
| The capability's D1 | Before its D2 |
| The designs the D1 relates to, and the Terraform and Ansible that already exist | Before a D2 |

## 2. Choose the document

| The person needs | Write |
|---|---|
| Sign-off on the approach for a capability with no approved D1 | A D1 |
| The contract to build from, once the D1 has merged | A D2 |
| A change to a merged design | An amendment to it, keeping every ID |
| Anything below a D2 | Nothing. Designs stop at D2: never create a `d3-*.md`. Work breakdown goes in Jira, and procedures in `docs/runbooks/` |

A D2 needs a merged D1. When there is none, write the D1 first.

## 3. Write it

1. Name the folder for the capability, in kebab-case: `designs/<capability>/`. The files are `d1-<capability>.md` and `d2-<capability>.md`.
2. Copy the template's structure exactly. Keep its `design-template` line, delete its guidance comments, and keep every section. Write None or N/A in a section that doesn't apply, and never delete one.
3. Set Status to `Approved`: merging approves the design.
4. Fill every Document Info row. If the person hasn't given the Jira epic, ask for it.
5. Add or update the capability's row in the [Design Index](./README.md), and change it only when a document, its link or its Status changes.
6. Add a term to the [glossary](./glossary.md) only when two or more designs use it substantively.

## 4. Rules broken most often

| Rule | How |
|---|---|
| The right level | A D1 names no resource types, modules, roles, variables or tool flags, and no numbers outside its Scenario. A D2 holds no HCL, YAML or shell, no file paths, no version pins and no apply or migration steps (How We Design, Abstraction levels) |
| Requirements, in the D2 only | FR-n, NFR-n or SR-n, one testable statement, one MUST, SHOULD or MAY, and a Reason line. Every FR has a Covers line naming a D1 scope item. The D1 uses no keywords |
| Where a requirement sits | A choice that meets one of the 8 tests in How We Design (Where a requirement sits) goes in the Design part with a Turned down line that names an option. Every other rule goes in the Specification, with no Turned down line |
| Unknowns | No Open Questions, Decisions or Assumptions section, and no TBD. Settle an unknown where How We Design (Unknowns) says. A Pending requirement links the Jira ticket or pull request it waits on |
| Nothing invented | Never invent a number, address range, size, retention period, limit, reason or requirement that the person, the D1 or the code didn't give. Ask, or make it Pending. Never assume how a system outside this repository behaves |
| Examples | Every D2 flow has one examples table, with an `E-n` ID on each row |
| Stable IDs | Never renumber or reuse an ID. A new item takes the next number, or a letter suffix (FR-9a) |
| Size | A D1 caps at 2,000 words, a D2 at 10,000, and a D2's Design part at 3,500. The cap is a hard limit: move out what another design owns, split along a real capability line, or stop and ask. Never write tersely to fit |
| Plain language | One idea per sentence, about 20 words. Canadian English, no em dashes, few semicolons, plain numerals, nothing about the document itself, and no history or roadmap timing |

## 5. Self-review in a fresh context

Before handing a design over, start a subagent with none of this conversation. Give it the draft's path, the template and `how-we-design.md`, and ask it to report, with line references:

- anything at the wrong level of detail for the document;
- each section against its budget, and the total against the cap;
- MUST, SHOULD or MAY outside a numbered requirement, and any requirement a Bug report could name only half of;
- any Pending requirement that links no ticket or pull request, or that a narrower requirement could replace;
- for a D1, any commitment outside Key Decisions that meets one of the 8 tests;
- for a D2, any D1 scope item no requirement covers, any requirement beyond the D1's Scope, any Specification rule that meets one of the 8 tests, any Design-part requirement that meets none, and any Turned down line that names no option;
- any term used before it is explained, and any flow without its examples table;
- whether the Design part reads on its own, for an approver who reads nothing else.

Fix what it finds.

## 6. Check and hand over

- Count the words against the caps, and report the counts:
  - `docker compose run --rm -T toolkit python3 .claude/skills/write-design/scripts/count-words.py designs/<capability>/<file>`
- Run the Markdown checks in the toolkit container, and report what they said:
  - `docker compose run --rm -T toolkit markdownlint-cli2`
  - `docker compose run --rm -T toolkit lychee .`
- Open a pull request only when the person asks, with the `commit-push` and `open-pr` skills. Say in its description:
  - what the design decides, by KD or requirement ID;
  - the word count against the target and the cap, and for a D2 the Design part's count against its own;
  - the Jira epic, and what each Pending requirement waits on.
- Remind the person that once it merges, the epic's design URL, and each building ticket's, should point at the design on `main`.
