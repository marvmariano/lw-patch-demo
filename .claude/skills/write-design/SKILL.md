---
name: write-design
description: Write a new D1 (proposal) or D2 (design) for a capability in designs/, to the templates, size caps and rules in designs/how-we-design.md, with a fresh-context self-review before handing it over.
when_to_use: Use when the user says "write a D1 for X", "draft a design for the network", "propose an approach for X" or "write the D2 for X". Not for changing an existing design (use amend-design). Not for runbooks or the decision log.
argument-hint: "<capability> [d1|d2]"
---

# Write a design

A capability has two designs. The **D1** sets the approach in plain language, through one scenario, for a teammate to approve. The **D2** is the contract the code is built from: its **Design part** holds every choice the approver must judge, and its **Specification** holds every other rule. This skill writes one of them.

The rules are in `designs/how-we-design.md` and `designs/AGENTS.md`. This skill is the procedure. Write the design in its own worktree and branch (the start-work skill), like any other change.

## 1. Gather what the person knows

Ask for what you can't find in the repo, in one message:

- **The capability**, and a kebab-case name for its folder, such as `network` or `delivery-pipeline`.
- **The Jira epic.** A D1's Document Info links it. If the epic doesn't exist yet, the person creates it: don't invent a key.
- **What they already know:** the need, the environments it affects, decisions already made, and any number they have, such as a target or a size.

For a D2, the D1 must be merged and `Approved` on `main`:

```bash
git show origin/main:designs/<capability>/d1-<capability>.md | grep -m1 'Status'
```

If it isn't merged, stop and say so. A D1 merges on its own first.

## 2. Read first

Read every file in the table in `designs/AGENTS.md` (step 1) that applies, whole, with the Read tool. A Claude Code hook blocks any edit to a `d1-*.md` or `d2-*.md` in `designs/` until this agent has read `designs/how-we-design.md`.

## 3. Write to the template

- Copy the template's structure exactly. Keep its `design-template` line, delete its guidance comments, and keep every section. Write None or N/A in a section that doesn't apply.
- Set Status to `Approved`, and fill every Document Info row.
- Follow each section's word budget in the template's guidance.
- **A D1** is plain language with no MUST, SHOULD or MAY. Its Scenario tells one story with named actors, such as an engineer, the pipeline, two environments and a host, with at least one Mermaid diagram, and shows every In Scope item in use. In Scope items are `S-n`. Out of Scope lists only what a reader would expect to be in. Each key decision is a `KD-n` with Reason and Turned down lines. The choice of provider or managed service is a key decision when the approach rests on it.
- **A D2** writes its Design part in reading order. Explain each term in bold before anything uses it. Its worked example reuses the D1's Scenario. Every flow has one examples table with `E-n` rows. The Design part has at least 3 diagrams: the parts, how they fit together, and the main flow.
- **Requirements**, in a D2 only: FR-n, NFR-n or SR-n, one testable statement each, with one MUST, SHOULD or MAY and a Reason line. Every FR has a Covers line naming the D1 scope items it delivers, and together they cover every scope item and go no further.
- **Where each requirement sits:** apply the 8 tests in `how-we-design.md` (Where a requirement sits). A choice that meets one goes in the Design part with a Turned down line that names an option. Every other rule goes in the Specification: SR-n in Security, NFR-n in Operations, FR-n in the other sections, with a From line when it carries out a key decision or a Design-part requirement.
- **Infrastructure specifics:**
  - The Settings table has a column for each environment, named as in the inventories and Terraform roots.
  - Interfaces list what other code or people rely on: outputs another layer reads through remote state, inventory groups and variables another role reads, endpoints with their protocol and port, identities other systems trust, and anything outside this repo that connects to the capability.
  - The Lifecycle says what the pipeline can change in place, what it replaces, what needs a destroy and recreate, and what must survive each.
  - Operations names the runbooks the capability needs in `docs/runbooks/`.
- **State the constraint and name the trap, and leave the mechanism to the code.** "A host's data volume MUST survive the host's replacement" stays true under any implementation. "The volume MUST use `prevent_destroy`" goes stale.
- **IDs:** number each kind across the document. There's no ID check yet, so take the highest ID of each kind and add one.
- **Never invent** a number, address range, size, retention period, limit, reason, requirement, or how a system outside this repo behaves. Ask the person, or settle the point as section 4 says.

## 4. Unknowns

A design has no Open Questions, Decisions or Assumptions section, and no TBD. Answer what you can from the D1, the related designs and the code. Put each unknown left where the Unknowns table in `how-we-design.md` says:

- **In a D1**, settle each approach question as a key decision, with a Cost line for the assumption it rests on. Leave details to the D2.
- **In a D2**, state as a requirement everything a D2 must state: who and what may reach or change what, what a failure does, what data is kept and for how long, what is exposed and to whom, and anything another design, layer or outside system reads. A guess says in its Reason line what will confirm it.
- **A Pending requirement** is only for a point that needs input from outside the code, such as a Customer requirement, a provider's behaviour or a benchmark, when no narrower requirement works. It links the Jira ticket or pull request it waits on. Ask the person for the ticket: never create one yourself.

## 5. Keep to the cap

Count the words in the toolkit container:

```bash
docker compose run --rm -T toolkit python3 .claude/skills/write-design/scripts/count-words.py designs/<capability>/d<n>-<capability>.md
```

The cap is a hard limit: 2,000 words for a D1, and 10,000 for a D2 with 3,500 for its Design part. If a draft goes over:

1. Move out anything another design owns, and state only this capability's use of it.
2. Propose a split along a real capability line (`how-we-design.md`, Base and extension designs).
3. Otherwise stop and ask the person. Only a person decides to go over, and the reason goes in the PR.

Never write tersely to fit.

## 6. Self-review in a fresh context

Start a subagent with the Agent tool, as a new general-purpose agent, never a fork, so it shares nothing with this conversation. Give it:

- the draft's path, the template's path, `designs/how-we-design.md` and `designs/AGENTS.md`;
- for a D2, the D1's path;
- the instruction to read each with the Read tool, whole, and to report, with line references, every item in `designs/AGENTS.md` step 5.

Fix what it finds. Tell the person about any finding you didn't fix, and why.

## 7. Check and hand over

- Add or update the capability's row in `designs/README.md`. Add a term to `designs/glossary.md` only when two or more designs use it substantively.
- Run the Markdown checks from the repo root, and report what they said:

  ```bash
  docker compose run --rm -T toolkit markdownlint-cli2
  docker compose run --rm -T toolkit lychee .
  ```

- Commit and open the PR only when the person asks, with the commit-push and open-pr skills. In the PR description, say:
  - what the design decides, by KD or requirement ID;
  - the word counts against the targets and caps;
  - the Jira epic, and what each Pending requirement waits on;
  - that any teammate other than the author can approve it, and that merging approves it.
- Remind the person what to do once it merges: point the epic's design URL at the design on `main`, and, for a D2, every ticket that builds the capability too.
