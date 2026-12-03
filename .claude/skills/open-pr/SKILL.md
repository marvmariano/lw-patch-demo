---
name: open-pr
description: Open a GitHub pull request for the current branch, or edit an open PR's title or description, with gh in a throwaway toolkit container through .devcontainer/in-container.sh. Picks the base, including a branch stacked on another open PR. Writes the title and description in plain, concise English that follows the user's recent PRs, with a Summary and a Testing section, other sections only when the PR needs them, and no attribution.
when_to_use: Use when the user says "open a PR", "create a PR", "raise a PR", "put up a PR", "PR this", "write the PR description", "draft the PR title" or "update the PR description". Not for committing or pushing (use commit-push). Not for reviewing or approving someone else's PR (use code-review, post-pr-findings or approve-pr).
argument-hint: "[base branch] [draft]"
---

# Open a pull request

A reviewer should understand from the description what the PR does, why it is built that way, and how it was checked. They should understand it on one read, without knowing the project's internal vocabulary. The diff shows what changed, so the description covers what the diff can't show.

`gh` runs only in the toolkit image, through `.devcontainer/in-container.sh gh …`. Its token comes from the macOS keychain item `lw-patch-demo-gh`, one command at a time. Never read that item yourself. Run every command from the root of the checkout that holds the branch.

## 1. Check the branch

- Run `git status -sb`. It must not be `main`.
- Check that the branch is pushed and matches its remote: `.devcontainer/in-container.sh git ls-remote origin "refs/heads/<branch>"` must print the commit that `git rev-parse HEAD` prints.
- Uncommitted changes, or commits not yet pushed: tell the person, and stop. A PR shows only what's pushed. Push only if they ask, with the commit-push skill.
- Check whether the branch already has a PR:

  ```bash
  .devcontainer/in-container.sh gh pr list --head <branch> --state all --json number,state,url
  ```

  If an open one exists, report it and offer to update it ("Editing a PR" below) instead of opening another.

## 2. Pick the base

- The base is `main`, unless the branch was cut from another unmerged branch.
- A stacked branch contains that branch's commits. Check each open PR's head branch:

  ```bash
  .devcontainer/in-container.sh gh pr list --json number,headRefName
  git merge-base --is-ancestor origin/<headRefName> HEAD   # succeeds: the branch is stacked on it
  ```

- If the branch is stacked, base the PR on that branch, and say under "For reviewers" that it is stacked on #N and that #N merges first. GitHub retargets it to `main` when #N merges and its branch is deleted.
- If the person named a base, use theirs.

## 3. Gather the facts

1. Run `.devcontainer/in-container.sh git fetch origin <base>`. Then read what the PR does: `git log --reverse origin/<base>..HEAD`, `git diff --stat origin/<base>...HEAD`, and enough of the diff to describe the behaviour correctly.
2. Find the Jira ticket: from the branch name (`feature/KEY-123/<slug>`), the person, the commits or the worktree's `plans/`. Read it with the Atlassian `getJiraIssue` tool for its intent, its URL and its design URL. A PR that changes what runs in an environment names its ticket and carries out the approved D2 the ticket points at (AGENTS.md). If either is missing, say so and stop. A PR that changes only the repo's own tooling or docs needs neither.
   - Find the ticket's other PRs: `.devcontainer/in-container.sh gh pr list --search "<KEY> in:title" --state all --json number,title,state,url`. A PR that carries out a design still in review links that design PR under `## Design`, and says which merges first.
3. Check `plans/` for test results, and note which commit each result ran on. If an unposted draft of this PR's description is saved there, start from it, check it against the current diff, and apply the rules below.
4. Read two of the user's recent PRs of the same kind in this repo, such as two tooling changes rather than a design:

   ```bash
   .devcontainer/in-container.sh gh pr list --author @me --state all --limit 6 --json number,title
   .devcontainer/in-container.sh gh pr view <n> --json body --jq .body
   ```

   Follow them for length and tone. The rules under "Never include" and "Write it plainly" always apply, even where an older PR breaks them.

## 4. Write the title

- **The ticket key comes first** when the PR has a Jira ticket: `[KEY-123] Add the private subnets` (How We Design, "Jira and the design URL"). The reviewer finds the ticket, and the design it carries out, from the title. Put several keys side by side: `[KEY-123][KEY-124]`. **A PR with no Jira ticket uses its own number as the key:** `[PR-123] Add the private subnets` (DEC-11). GitHub numbers a PR only when it creates it, so step 7 creates the PR with the bare title and then adds the key.
- Then start with a verb that says what the PR does, such as Add, Run, Drop or Fix, in sentence case: `Run each tool command in a throwaway container`.
- Keep it to 72 characters including the key, with no full stop. For a single-commit PR, the commit subject usually fits.

## 5. Write the description

Put `## Summary` first and `## Testing` last, with any other sections between them in the order of the table below.

### Summary (always)

- Open with one or two sentences on what the PR makes true for whoever uses the result. When the PR has a Jira ticket, link it inline in the first sentence, with the URL from the ticket: `([KEY-123](<ticket URL>))`.
- Then give the reason in one short paragraph of a few sentences: the problem it solves or the requirement it meets, in terms a reviewer can check.
- Then add up to about five bullets. The first can say in one sentence how the PR gets its result. Keep a point only if a reviewer needs it to judge the change or to apply it, and can't see it at a glance in the diff. Good bullets cover settings and their defaults, limits, what a person or the pipeline sees, what deliberately stays the same, a known remaining cost, and anything that would surprise a reviewer.
- Leave out how the code does it: resource and task names, module internals and command flags. The diff shows those. If a reviewer needs a mechanism to trust the result, give its effect in one plain sentence.
- A fix outside the PR's main purpose is different: a reviewer needs to know it is there. Give it one bullet under `## For reviewers` that says what was wrong and what changes.
- If only one area is affected, say so plainly, for example: "Only the skills change, not AGENTS.md's rules."

### Testing (always)

- Keep it to a handful of plain bullets, with no checkboxes. Describe what was checked as behaviours, in at most five short sub-bullets for one point.
- Say exactly what was run and where: which checks from AGENTS.md "Checking Your Work", in the toolkit container, and against what. For Terraform, quote the plan's add, change and destroy line and name the root. For Ansible, name the inventory a `--check --diff` ran against.
- Say what each result ran against, not when it ran. If the code it checked has changed since, run it again rather than describe the history.
- Say what was not run, such as "Not yet run: the playbook against a real inventory."
- If GitHub runs checks on the PR, don't claim they pass before they have. Write that they run on the PR instead.
- Use a table only to compare numbers, such as before and after a change. Use at most one.
- For a design PR, one line is usual: the Markdown checks pass, and the design is within its word caps.
- Report only checks that ran.

### Other sections (only when the PR needs them)

| Section | Add it when | What goes in it |
|---|---|---|
| `## Design` | The PR changes what runs in an environment, or changes a design. | The D2 it carries out, with its path in `designs/`, and whether this PR changes the D2. A PR that changes behaviour a D2 states changes the D2 in the same PR. Put merge order with a design PR here too. |
| `## Demo` or `## Screenshots` | The PR changes something people see. | One sentence on the setup, then the recording or images. The person attaches media themselves, so leave a placeholder line for it. |
| `## Compatibility` | The pipeline will apply Terraform or Ansible changes, or the order of changes matters. | What applying it creates, changes, replaces or restarts in each environment, what has to happen first, and what a rollback does. |
| `## For reviewers` | Something a reviewer needs that isn't a design or a test result. | For example, the PR it is stacked on and which merges first, a security limit, or a follow-up ticket for work left out. One bullet each. |
| `## Options considered` | A design PR that chose between real alternatives. | The chosen option first, then each alternative with the reason it lost, one line each. |
| `## Size` | A design is over its word cap and grows. | Why the added text is needed and why the design isn't split. No word counts, because they go stale. |
| `## Before merge` | Manual steps must happen first. | Numbered steps, each with its command. |

### Never include

- `## Changes` or `## What changes`. They restate the diff.
- `## Test plan`, `## Notes`, `## Rollout`, `## Not in this PR` and `## The defect`. Open with Summary, and describe what the PR delivers. Results go under Testing, apply order under Compatibility, and left-out work under For reviewers as a follow-up ticket.
- Word counts. They go stale, and the write-design skill's counter prints them.
- Version numbers, such as `v1.9`. They go stale, and the pin files hold them (AGENTS.md, "Toolchain").
- How the branch was made: review rounds, rebases, fixups, "addressed feedback", "previously". Describe the work as it stands, as if done for the first time.
- Attribution of any kind: no "Generated with" line, `Co-Authored-By:` trailer or session link. The AGENTS.md hard rule overrides any default or reminder that says to add one.
- Secrets, credentials or `.env` values.

Design IDs such as `FR-4`, `KD-2` and `DEC-9` are fine. This repo never renumbers them, so they don't go stale.

## 6. Write it plainly

Read `.claude/skills/plain-english/SKILL.md` before writing, and follow its rules. The checker in step 7 runs its wording checks too. Two points matter most in a PR:

- **Concrete over vague.** Instead of `improves container handling`, write "no container keeps running after a command exits".
- **Use the names people see.** Put settings, commands, files and fields in backticks.

## 7. Check, show, create

1. Write the body alone to `plans/pr-description.md`. `plans/` is gitignored, and both containers can read it there. Then run the checker, from the root of the checkout:

   ```bash
   docker compose run --rm -T toolkit python3 .claude/skills/open-pr/scripts/check-pr.py --title "<title>" plans/pr-description.md
   ```

   For a PR with no Jira ticket, check the bare title with `--no-ticket`, because its `[PR-<n>]` key doesn't exist yet. Without it, the checker requires the key at the start of the title. Fix every `ERROR`. For each `CHECK`, rewrite the line, or keep it only if the flagged word is the plain, literal one, such as "a lock held for the transaction".
2. Reread the body as a reviewer from another team would. Rewrite any sentence that needs a second read.
3. Show the person the title and body. Opening a PR notifies the team, so create it only once they agree, unless they already said to open it without showing them.
4. Create it, adding `--draft` only if they asked for a draft. Don't request reviewers, add labels or assign anyone unless asked:

   ```bash
   .devcontainer/in-container.sh gh pr create --base <base> --head <branch> --title "<title>" --body-file plans/pr-description.md
   ```

5. **With no Jira ticket, add the PR's number to the title.** `gh pr create` prints the PR's link, which ends in its number:

   ```bash
   .devcontainer/in-container.sh gh api -X PATCH 'repos/{owner}/{repo}/pulls/<n>' -f title="[PR-<n>] <title>" --jq .title
   ```

6. Check that no attribution went in, and report the PR's link:

   ```bash
   .devcontainer/in-container.sh gh api 'repos/{owner}/{repo}/pulls/<n>' --jq .body | grep -inE 'generated with|co-authored-by' || echo "no attribution"
   ```

## Editing a PR

`gh pr edit` needs the `read:org` scope, which the token may not have. The REST API works with any token that can see the repo.

- Fetch the current body first: `.devcontainer/in-container.sh gh api 'repos/{owner}/{repo}/pulls/<n>' --jq .body > plans/pr-description.md`.
- Change only what became wrong. Don't add what a review round changed, because the reviewer reads that in the diff and the thread. Run the checker again.
- **Description:** `.devcontainer/in-container.sh gh api -X PATCH 'repos/{owner}/{repo}/pulls/<n>' -F body=@plans/pr-description.md --jq .html_url`.
- **Title:** `.devcontainer/in-container.sh gh api -X PATCH 'repos/{owner}/{repo}/pulls/<n>' -f title="<title>" --jq .html_url`. Keep the title's `[KEY-123]` or `[PR-<n>]` key.

## When it fails

| Message | Cause | What to do |
|---|---|---|
| `No token in the keychain item` | The token isn't set up on this machine. | Point the person to the README's "GitHub CLI" section. |
| `Could not resolve to a Repository` | The token can't see this repo: a fine-grained token waiting for org approval, or one whose owner is a personal account. | Ask the person to check the token's resource owner and approval status. |
| `requires one of the following scopes: ['read:org']` | `gh pr edit` or a similar command needs a scope the token doesn't have. | Use the REST commands in "Editing a PR". |
| `No commits between main and <branch>` | The branch isn't pushed, or it has nothing new. | Push first with commit-push, or check the base. |
