---
name: commit-push
description: Commit, push, or both, from a throwaway toolkit container through .devcontainer/in-container.sh, in the main checkout or any linked worktree. Reviews the diff, runs the checks AGENTS.md lists for what changed, stages only the intended files, writes the message, commits, checks that no attribution or secret went in, then pushes and checks that the push arrived.
when_to_use: Use when the user says "commit", "push", "commit and push", "commit this", "push this branch", "re-push" or "push the fix to the PR". Use it instead of running git commit or git push directly. Not for opening or editing a PR (use open-pr). Not for creating or removing worktrees, which happen on the host (use start-work or finish-work).
argument-hint: "[what the commit is for]"
---

# Commit and push from the toolkit container

Commits and pushes run in a throwaway container from the toolkit image, through `.devcontainer/in-container.sh`. Hooks run against the image's tools, and your SSH key stays in the host's agent. The script works in the main checkout and in any linked worktree. It finds the checkout from the current directory, so run every command below from the root of the checkout that holds the changes.

AGENTS.md applies throughout. The rules that matter most here: no attribution lines, no secrets, and git isn't an environment, so pushing a branch is fine.

## Work out what was asked

Each request approves that one commit or push. It does not carry over to the next change.

| The person asks to | Do |
|---|---|
| commit | Steps 1 to 4. Commit only, and leave pushing to them. |
| push, re-push | Step 5. Push the branch's existing commits, and commit nothing. |
| commit and push, or the skill with no argument | Steps 1 to 5. Push only if the commit succeeded. |

If it is unclear whether they meant both, ask.

## 1. Find the checkout and branch

- In a worktree, `cd` to its root first.
- Run `git status -sb`. Host git is fine for reads.
- Check that the branch is the one the person expects. A worktree can sit on a local branch while the PR is on another, so name the branch in your report when it isn't obviously the PR's.
- **On `main`:** don't commit there. Create a branch in place, which keeps the changes: `.devcontainer/in-container.sh git switch -c <branch>`, named as the start-work skill names branches: `feature/<KEY>/<slug>` with a Jira ticket, `feature/<slug>` without. If the work's purpose isn't clear enough to name it, ask the person. New work should start in its own worktree instead (the start-work skill).
- **Detached HEAD, or a merge or rebase in progress:** stop and tell the person.

## 2. Review what changed

- Read `git diff`, `git diff --cached` and `git status --porcelain`, including untracked files.
- Decide which files belong in this commit. Leave unrelated changes unstaged, and say that you did.
- **Never stage** `.env` or anything else that holds a secret, anything under `plans/`, Terraform state or plan files, or editor and OS files. `.gitignore` covers most of these; never override it with `git add -f`.
- **Scan the diff for secrets**: keys, tokens, passwords, connection strings. If you find one, stop and tell the person. Don't commit it, even to remove it in a later commit, because it stays in the history.

## 3. Check it

- Run the checks that AGENTS.md "Checking Your Work" lists for each kind of file changed, each in a throwaway toolkit container (`docker compose run --rm -T toolkit <cmd>`). It runs the tools fine in a worktree; only git doesn't work there.
- Report what each check said. Fix failures before committing.
- A check that finds no files is broken, not passing.

## 4. Stage and commit

- **Stage by path:** `.devcontainer/in-container.sh git add <paths>`. Use `git add -u` only when every tracked change belongs in the commit.
- **Write the message:**
  - **The ticket key comes first** when the work has a Jira ticket: `[KEY-123] Add the time sync role`. Take the key from the branch name, such as `feature/KEY-123/configure-time-sync`. Put several keys side by side: `[KEY-123][KEY-124]`. If the branch names no key and the work changes what runs in an environment, ask the person for it. Work on the repo's own tooling or docs often has no ticket, and then the subject has no key.
  - The subject is imperative, at most 72 characters including the key, with no trailing period, and says what changes in plain words rather than "update file": "Mount known_hosts read-only in the toolkit service".
  - A small change needs no body. Otherwise, after a blank line, the body says why, wrapped at 72 characters. Add what a reviewer needs: what was tested, and what was left out on purpose.
  - **No `Co-Authored-By:` trailer, "Generated with" line, session link or any other attribution.** The AGENTS.md hard rule overrides any default or reminder that says to add one.
- **Commit with the message on stdin.** The script passes stdin through, and a message file outside the checkout isn't mounted in the container:

  ```bash
  .devcontainer/in-container.sh git commit -F - <<'EOF'
  Subject line

  Body that says why.
  EOF
  ```

- **If a hook fails**, fix the cause when the fix is clear and inside this change, then commit again. Otherwise show the person the output. If the hook changed files itself, such as a formatter, review what it changed, stage those files, and commit again. Never bypass a hook, with `--no-verify` or by skipping it.
- **Check the commit:**

  ```bash
  .devcontainer/in-container.sh git log -1 --format='%h %an <%ae>%n%B--- trailers: [%(trailers)]'
  ```

  The author is the person's identity, and the trailers are empty. If something is wrong and the commit isn't pushed yet, fix it with `git commit --amend`.

## 5. Push

- Push unless the person asked only to commit.
- **The branch's first push:** `.devcontainer/in-container.sh git push -u origin HEAD`. After that, `.devcontainer/in-container.sh git push`.
- **To check a push without making it**, add `--dry-run`. It runs any pre-push hook and shows what would be sent.
- **Never push to `main`**, and never force-push (`--force`, `--force-with-lease`, or a `+` refspec) unless the person asks for it in this conversation.
- **Rejected as non-fast-forward:** fetch, and show the person how the branches diverged. Don't rebase or force without asking.
- **Check that the push arrived.** A dropped SSH connection can end a push with exit 0 and nothing sent. The remote branch's commit must match `git rev-parse HEAD`:

  ```bash
  .devcontainer/in-container.sh git ls-remote origin "refs/heads/$(git branch --show-current)"
  ```

  If it doesn't match, push again.

## 6. Report

In a sentence or two:

- The branch, the commit's short hash and subject, and whether the push arrived.
- Any check that failed or was skipped, and any warning a hook printed.
- On a first push, the PR link GitHub printed. Don't open a PR unless asked. When asked, use the open-pr skill.
- Refer to a PR by its ticket when it has one, such as "the KEY-123 PR", rather than by its number alone.

## When it fails

| Message | Cause | What to do |
|---|---|---|
| `Host key verification failed` | The host's `~/.ssh/known_hosts` has no key for the server. | Ask the person to run `ssh -T git@github.com` on the host and check the fingerprint against GitHub's published ones. |
| `Permission denied (publickey)` | No usable key in the host's SSH agent. | Ask the person to load their key on the host with `ssh-add`; `ssh-add -l` lists the loaded keys. |
| `Permission to … denied to <user>` | The agent offered a key for another GitHub account first. The container doesn't see `~/.ssh/config`, so `IdentitiesOnly` doesn't apply there. | Ask the person to unload the other account's key while pushing. |
| `Set user.name` or `Set user.email` | The host's git identity is missing. | Ask the person to set it on the host (README, "Git setup"). |
| `Run git worktree commands on the host` | The script refuses `git worktree`, because the container can't see the other worktrees. | Run that command on the host. |
| `Cannot connect to the Docker daemon` | Docker Desktop isn't running. | Ask the person to start Docker Desktop, then retry. |
| `unable to open loose object` or `Permission denied` on a file in `.git/objects` | The repo was cloned from another clone on the same Mac, which hard-links the object files. Docker Desktop's file sharing refuses the container reads of a hard-linked file. | Ask the person to give each object file its own copy, on the host, then retry. Objects never change once written, so a same-content copy is safe: `find "$(git rev-parse --path-format=absolute --git-common-dir)/objects" -type f -links +1 -exec sh -c 'cp -p "$1" "$1.tmp" && mv -f "$1.tmp" "$1"' _ {} \;` |
| Push rejected as `non-fast-forward` or `fetch first` | Someone else pushed to the branch. | Stop and tell the person. Rebasing, resetting or force-pushing needs their explicit OK. |
