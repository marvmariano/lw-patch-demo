---
name: finish-work
description: Finish a piece of work once its PR has merged or been abandoned. Checks on GitHub what happened to the PR, then removes the worktree and the branch, locally and on GitHub, closes an abandoned PR, and updates the main checkout. Confirms before removing anything, and never forces.
when_to_use: Use when the user says "finish work on X", "clean up the worktree for X", "remove the worktree for X", "the PR merged, clean up" or "abandon the branch for X". Not for starting work (use start-work). Not for committing or pushing (use commit-push).
argument-hint: "<Jira key, branch or worktree name>"
---

# Finish work and remove its worktree

The start-work skill creates each piece of work in its own worktree and branch. This skill removes them once the work's PR has merged, or once the person abandons it. Worktrees are removed on the host; `.devcontainer/in-container.sh` refuses `git worktree`, because the container can't see the other worktrees.

Confirm with the person before removing anything, and never force a removal or a deletion.

## 1. Find the worktree and the branch

- Find the main checkout from any checkout: `main_checkout=$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")`. Don't call a variable `path`: in zsh, `path` is tied to `PATH`.
- List the worktrees with `git -C "$main_checkout" worktree list`, and pick the one the person named:
  - A Jira key, such as `KEY-123`, matches `lw-patch-demo-key-123-<slug>` on `feature/KEY-123/<slug>`.
  - Work without a ticket matches `lw-patch-demo-<slug>` on `feature/<slug>`.
  - If more than one matches, list them and ask which.
- Set `worktree` to its path, and read its branch: `branch=$(git -C "$worktree" branch --show-current)`.
- **Leave the worktree first.** If the session is working in the worktree you're removing, call `ExitWorktree` with `action: "keep"`. The session goes back to the main checkout, and the worktree stays for the steps below to remove.

## 2. Find out what happened to the PR

Ask GitHub, not `git branch --merged`: a squash or rebase merge rewrites the commits, so git doesn't see the branch as merged.

```bash
cd "$main_checkout" && .devcontainer/in-container.sh git fetch --prune origin
.devcontainer/in-container.sh gh pr list --head "$branch" --state all --json number,state,url,headRefOid
```

- **A `MERGED` PR:** the work is merged. Keep its `headRefOid` for step 5.
- **A `CLOSED` PR:** the work is abandoned.
- **An `OPEN` PR, or no PR:** the work isn't finished. Stop, and ask whether the person is abandoning it. Carry on only if they are.

## 3. Check what removing the worktree loses

- **Uncommitted or untracked files:** `git -C "$worktree" status --porcelain`. Git refuses to remove a worktree that has them. Show them to the person rather than forcing.
- **Plans and handoffs:** `plans/` is gitignored, so removing the worktree deletes it without a warning. If `ls "$worktree/plans"` lists anything, show it, and ask whether the person wants to keep a copy first.
- **Commits that aren't on GitHub:** for abandoned work, show `git -C "$main_checkout" log --oneline origin/main.."$branch"`. Those commits go when the branch goes.

## 4. Remove the worktree

1. **Remove anything Docker left for it**, such as a container VS Code stopped: `cd "$worktree" && docker compose down`. It is safe when there is nothing to remove.
2. **Remove the worktree**, on the host: `git -C "$main_checkout" worktree remove "$worktree"`.

## 5. Delete the branch

1. **The local branch:** `git -C "$main_checkout" branch -d "$branch"`. It refuses after a squash or rebase merge, and for abandoned work, because the commits aren't in `main`.
   - **Merged:** check that the PR holds every local commit: `git -C "$main_checkout" merge-base --is-ancestor "$branch" <headRefOid>`. If that succeeds, `-D` loses nothing, so use it. If it fails, show `git -C "$main_checkout" log --oneline <headRefOid>.."$branch"` and ask.
   - **Abandoned:** use `-D` only once the person agrees to discard the commits from step 3.
2. **An abandoned PR that's still open:** close it through the REST API, which works with the token's scopes (see open-pr, "Editing a PR"): `.devcontainer/in-container.sh gh api -X PATCH 'repos/{owner}/{repo}/pulls/<n>' -f state=closed --jq .state`.
3. **The remote branch, if it still exists** (`git -C "$main_checkout" show-ref --verify --quiet "refs/remotes/origin/$branch"` succeeds): `cd "$main_checkout" && .devcontainer/in-container.sh git push origin --delete "$branch"`. GitHub may have deleted it already on merge.

## 6. Update the main checkout

Check its branch: `git -C "$main_checkout" branch --show-current`.

- **On `main`:** `cd "$main_checkout" && .devcontainer/in-container.sh git pull --ff-only`.
- **On any other branch:** skip this step. The fetch in step 2 already updated `origin/main`, which new work is cut from. Don't switch branches in the main checkout, because it may hold work in progress.

## 7. Report

In a sentence or two: what happened to the PR, what was removed (the worktree, the local branch, the remote branch, the PR if closed), anything kept or skipped and why, and where `main` now points.
