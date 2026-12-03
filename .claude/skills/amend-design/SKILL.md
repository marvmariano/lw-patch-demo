---
name: amend-design
description: Change an existing design in designs/. Corrects a fact, changes a requirement or key decision, answers a Pending requirement, records what the code settled, marks a design Superseded or Abandoned, or rewrites or shortens it, keeping every ID stable. A rewrite gets a relocation log and a fresh-context refuter check.
when_to_use: Use when the user says "update the D2 for X", "fix the network design", "answer the pending requirement", "shorten the D1" or "the code changed, update the design". Not for a new design (use write-design).
argument-hint: "<design path or capability> <what changes>"
---

# Amend a design

Use this for any change to a merged D1 or D2. The rules are in `designs/how-we-design.md` and `designs/AGENTS.md`. When the change comes with Terraform or Ansible that changes behaviour a D2 states, the design change goes in the same PR as the code.

## 1. Read first

Read each with the Read tool, whole, before you edit. A Claude Code hook blocks the edit until `designs/how-we-design.md` has been read.

- `designs/how-we-design.md`, and the template for the design's kind in `designs/templates/`.
- The design, and its pair: a D2's D1, or a D1's D2.
- Every design that links to it. A design never lists the designs that use it, so search: `grep -rl '<capability>/d[12]-' designs/`.
- For a change the code prompts, the code that settles it.

## 2. Name the kind of change

| Kind | What it is | What the PR adds |
|---|---|---|
| Fact correction | Changes no requirement, key decision, scope item, interface, permission, number or security statement | Nothing more |
| Decision change | Adds, removes or changes any of those, including answering a Pending requirement | Each changed ID, before and after |
| Change of approach | A D2 requirement beyond its D1's Scope, or a change to the D1's Scope or key decisions | The D1 change, in the same PR as the D2 requirements that cover it |
| Status change | Marks a design `Superseded` or `Abandoned` | The Design Index row, updated |
| Rewrite | Rewrites, shortens or removes design text | The relocation log and the refuter's result (section 4) |

When in doubt between a fact correction and a decision change, it is a decision change. Any teammate other than the author approves each kind. Say the kind in the PR description.

## 3. Rules for every change

- **IDs never change.** Never renumber or reuse a requirement, key decision, `S-n` or `E-n` ID. A new item takes the next number of its kind, or a letter suffix (FR-9a) to sit beside the item it belongs with. A removed item's ID stays unused.
- **Headings others link to** keep their names, unless the same PR repoints every link into them.
- **A requirement keeps its MUST, SHOULD or MAY** unless the change is a decision change that says so.
- **Answering a Pending requirement:** keep its ID and its place in the Design part. Replace "Pending:" and the question with the requirement, its keyword, its Reason line and a Turned down line for the options not taken, and remove the Waits on line. In the PR, link the answer's source, such as a written reply, and say which Jira ticket can close.
- **Recording something new**, such as a point the code settled: if a D2 must state it, write it as a requirement, placed by the 8 tests in `how-we-design.md` (Where a requirement sits). Every new FR has a Covers line. A Specification rule that carries out a key decision or a Design-part requirement has a From line. A detail internal to the capability stays in the code.
- **Superseded or Abandoned:** set the Status cell, as `Superseded by [D2 - Name](../name/d2-name.md)` for a replacement. Leave the rest of the design as it is.
- **Size:** count the words with the write-design skill's counter:

  ```bash
  docker compose run --rm -T toolkit python3 .claude/skills/write-design/scripts/count-words.py <design>
  ```

  A design already over its cap must not grow. If the change would take it over, move out what another design owns, propose a split, or stop and ask the person. Never write tersely to fit.
- **Plain language**, as in `how-we-design.md`: one idea per sentence, Canadian English, no em dashes, few semicolons, plain numerals, and the current state only, with no history of the change.

## 4. Rewrites: the relocation log and the refuter

For a rewrite, list everything you removed or moved, and where each item went, in one table in the PR description:

| Original (section) | Content | Destination | Note |
|---|---|---|---|

Destinations: the D1, a key decision or its Cost line, a D2 requirement (Design part or Specification, by the 8 tests), a Pending requirement, the PR description, a runbook in `docs/runbooks/`, a Jira ticket or the epic, the glossary, the root `AGENTS.md` for a rule every capability follows, the decision log for a rule about the repo or its toolchain, or dropped, with the reason (history, repeated elsewhere, describes the code, roadmap timing).

Then start a refuter: a new general-purpose subagent through the Agent tool, never a fork, so it shares nothing with this conversation. Give it the original from the base branch (`git show origin/main:<path>`), the result and the log. Ask it to check both ways and report, with quotes:

- **Invented:** any requirement, reason, term, option or number the original never had, any changed MUST, SHOULD or MAY, any two of the original's statements merged under one ID, and any examples row whose outcome no requirement states.
- **Dropped:** any requirement, key decision, scope item, interface, permission or failure behaviour the result lacks and the log gives no destination.

Fix every finding. The reviewer checks the PR against the same log.

## 5. Check and hand over

- Update the capability's row in `designs/README.md` when a document, its link or its Status changes.
- Run the Markdown checks from the repo root, and report what they said:

  ```bash
  docker compose run --rm -T toolkit markdownlint-cli2
  docker compose run --rm -T toolkit lychee .
  ```

- Commit and open the PR only when the person asks, with the commit-push and open-pr skills. Say the kind of change, and for a decision change, show each changed ID before and after.
