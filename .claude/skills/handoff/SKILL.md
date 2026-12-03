---
name: handoff
description: Create, update or replace a piece of work's handoff file in plans/ for the steps the user names, so a new session can pick up the work. The handoff states where the work stands and what to do next, and points to the files that give the new session context, such as plans, designs and code.
when_to_use: Use when the user says "create handoff", "create a handoff", "update the handoff", "replace the handoff" or "write the handoff for the next session". Also use it when the user names the steps a handoff covers, such as "the handoff for the rebase and steps 1-4". Not for the work's plan (update the plan itself). Not for a PR description (use open-pr).
argument-hint: "[the steps it covers, such as: the rebase and steps 1-4]"
---

# Create a handoff

A handoff is a Markdown file that a new session reads first, so it can continue the work without this conversation. It covers the steps the user names. It says what is done, what comes next and in what order, what is settled, and what needs the user's OK. It points to the files that give the new session context, such as plans, designs and code, instead of copying them.

## Where it goes

- Write it to `plans/handoff-<name>.md` in the work's worktree. With a Jira ticket, `<name>` is the key in lower case, such as `plans/handoff-key-123.md`. Without one, it is the branch name without `feature/`, such as `plans/handoff-known-hosts-mount.md`.
- `plans/` is gitignored. Check with `git check-ignore plans/handoff-<name>.md`, and never commit the handoff.
- Keep one handoff per ticket, or per piece of work without one. If one exists, update or replace it.

## Update or replace

1. Read the existing handoff in full.
2. Replace it when most of it is out of date, because the work has finished its steps or settled its decisions. Update it when only some sections changed.
3. Before you replace it, copy it to the scratchpad, and give the user the copy's full path.
4. Keep what is still true and that the next steps use, such as commands, conflict notes and pitfalls. Drop finished steps unless a next step depends on them.

## Check the state before writing

Check each fact now, and write down the date you checked. Don't copy facts from the old handoff, memory or a conversation summary without checking them.

- **Code:** the worktree path, branch, HEAD, whether it is clean and pushed, and `origin/main`'s HEAD after `.devcontainer/in-container.sh git fetch --prune origin`.
- **PRs:** the state, base, mergeable status, review decision, checks, and the open threads (how many, and whose), read with `.devcontainer/in-container.sh gh`. Include the PR this one is stacked on, if any.
- **Designs:** when the work changes a design in `designs/` or carries one out, the design's path and status on `main`, and any uncommitted edits to it.
- **Jira:** the ticket's status, its design URL, its links, and any follow-up tickets.
- **Plans:** the latest log entries and any open decisions in the work's plans in `plans/`.
- **Dry runs:** run any read-only check the next step depends on, such as `git merge-tree` before a rebase, or a `terraform plan` that AGENTS.md allows. Never run the step itself.

## What it contains

Use these sections, in this order:

1. **Title and purpose:** the work's name, its Jira key and link if it has one, and one or two sentences on what the work does.
2. **Start here:** the questions the new session asks the user before it runs anything, such as "OK to start the rebase?". Include every question still waiting for the user's answer, with the recommended answer and the other choices. The new session asks them, not this one.
3. **Steps in order:** the steps the user named, numbered as the user numbered them. Mark each step that needs the user's OK first, such as a rebase, force push, commit, push, posted reply, resolved thread, Jira change or design edit.
4. **Settled, don't reopen:** each decision already made, with where it is recorded, such as a plan section, a D2 requirement or a DEC entry.
5. **State (checked <date>):** the facts from the checks above.
6. **A table**, when the work is a list such as review findings or threads: the number, the ID, where it is, and the outcome.
7. **One section per step:** name the "Start here" question it waits on, if any. Then give what to do, the exact commands, the files it changes, the checks from AGENTS.md "Checking Your Work" that it needs, what to check afterwards, and what to log in the plan.
8. **Read first, in this order:** the files the next session needs for context. Give each one's full path and the parts to read:
   - **Plans:** the work's plan in `plans/`, by section.
   - **Designs:** the design's path, with a search string for each requirement or row that matters, or its ID, such as `FR-4`.
   - **Code:** file paths with the modules, roles, resources or functions to read.
   - **Reviews:** saved review text, PR, review and comment IDs, and the commands that fetch them.
   - **Scripts and drafts** that the steps use, and any that must not be reused.
9. **Environment notes:** how to run tools (`docker compose run --rm -T toolkit <cmd>`) and git and gh (`.devcontainer/in-container.sh`), and any shell pitfalls found in this session.
10. **Working rules:** the user's standing rules for this work, in the user's words, such as "Don't rebase or force-push until I say so." Add that no change to a real environment happens locally (AGENTS.md).

## How to write it

- Follow the plain-english skill's rules, then run its checker from the worktree's root: `docker compose run --rm -T toolkit python3 .claude/skills/plain-english/scripts/check_prose.py plans/handoff-<name>.md --known <acronyms>`. Fix each real finding, and keep literal technical words.
- Point to files instead of copying them. Write out only what a step needs to hand, such as a command, a conflict resolution or a decision in one line.
- Give full absolute paths for files outside the worktree, and for every worktree.
- Point to code by name or search string, not by line number. If you give a line number, name the commit it belongs to.
- Give commit SHAs, PR numbers, review, thread and comment IDs, and ticket keys.
- Say which facts may change before the next session, such as `main` moving or new review threads, and how to check them again.
- Write for a reader who has none of this conversation. Don't write "as discussed" or "see above", and don't refer to the chat.

## After writing

1. Check that every path, name, command and skill the handoff names exists, with `ls`, `git grep` or `git ls-tree origin/main`.
2. Add an entry to the plan's log saying the handoff was written or replaced, and what it covers.
3. If the user's memory has an entry for the work, point its next step at the handoff.
4. Tell the user, in a few lines, where the handoff is, what it covers, where the old one was backed up, and which questions the new session will ask them. Don't ask those questions in this session.

## Don't

- Don't start the next step while writing the handoff.
- Don't commit or push, post to a PR, or change Jira.
