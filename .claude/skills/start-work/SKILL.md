---
name: start-work
description: Start a new piece of work in its own git worktree and branch, cut from the latest origin/main, next to the main checkout, and switch the session into it. When the work has a Jira ticket, reads it to name the work and to check that it links an approved D2, and puts its key in the branch name.
when_to_use: Use when the user says "start work on X", "new branch for X", "set up a worktree for X", "create a worktree for X" or "begin a new change". Not for removing a worktree once its work is merged or abandoned (use finish-work). Not for committing or pushing (use commit-push). Not for opening a PR (use open-pr).
argument-hint: "<Jira key, or a short description of the work> [slug]"
---

# Start work in a new worktree

Each piece of work gets its own branch and worktree, cut from the latest `origin/main`, so the main checkout and other work stay untouched. The worktree sits next to the main checkout and is named after the work, and the session then switches into it. The finish-work skill removes it once the work merges or is abandoned. Worktrees are created and removed on the host; `.devcontainer/in-container.sh` refuses `git worktree`, because the container can't see the other worktrees.

## 1. Name it

- **When the person names a Jira ticket**, read it once with the Atlassian `getJiraIssue` tool and `view: "evidence"`, which also returns its custom fields, including the design URL.
  - If the work changes what runs in an environment, the ticket's design URL must point at an approved D2 in `designs/` (AGENTS.md). If the ticket has none, say so and ask before going on. Writing that design first, with the write-design skill, is a valid start.
  - A ticket to write or amend a D1 or D2 changes only this repo's documents, so it needs no design URL. Neither does work on the repo's own tooling or docs, which needs no ticket at all.
- **The slug** is 2 to 5 lowercase words joined by hyphens, such as `configure-time-sync`. Use the person's slug if they gave one. Otherwise make it from the ticket's summary, or from the request when there's no ticket. If the purpose isn't clear enough to name it, ask the person. Say which slug you chose.
- **The names** carry the ticket key when there is one, so that commit-push and open-pr can put it in the commit subject and the PR title:

  | | With a ticket | Without a ticket |
  |---|---|---|
  | Name | `<key in lower case>-<slug>`, such as `key-123-configure-time-sync` | `<slug>`, such as `known-hosts-mount` |
  | Branch | `feature/<KEY>/<slug>`, such as `feature/KEY-123/configure-time-sync` | `feature/<slug>` |
  | Worktree | `lw-patch-demo-<name>`, next to the main checkout | the same |

- **One worktree per ticket.** With a ticket, check for an existing one first: `git worktree list | grep -i -- "-<key>-"`. If one exists, report it and go to step 4 to switch into it, rather than starting a second.
- Find the paths from any checkout:

  ```bash
  main_checkout=$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")
  worktree="$(dirname "$main_checkout")/$(basename "$main_checkout")-<name>"
  branch="feature/<KEY>/<slug>"   # or feature/<slug> without a ticket
  ```

  Don't call the variable `path`: in zsh, macOS's default shell, `path` is tied to `PATH`, and setting it breaks every command after it.

## 2. Fetch and check

- **Leave the main checkout's files alone.** It may hold the person's uncommitted work. Run only commands that read or write its `.git` directory, such as `fetch`, `show-ref` and `worktree`. Never run `status`, `diff`, `stash`, `switch` or `checkout` there.
- Fetch through the container, from the main checkout, with a Bash timeout of 120000 ms: `cd "$main_checkout" && .devcontainer/in-container.sh git fetch --prune origin`. If it fails with `Permission denied (publickey)`, ask the person to run `! ssh-add`, then fetch again.
- Then check, in this order, and act on the first case that matches:

  | Check | What it means | Do |
  |---|---|---|
  | `$worktree` exists and `git -C "$worktree" branch --show-current` prints `$branch` | The work has started already | Report it as already there, and go to step 4. |
  | `$worktree` exists, on another branch or not a worktree of this repo | Something else owns the folder | Show the person, and stop. |
  | `git -C "$main_checkout" worktree list --porcelain` has the line `branch refs/heads/$branch` | Another checkout has the branch | If it's the main checkout, ask the person to switch the main checkout back to `main` themselves, then attach a worktree as in the next row. Don't switch it yourself, because that changes their files. If it's another worktree, show its path and stop. |
  | `git -C "$main_checkout" show-ref --verify --quiet "refs/heads/$branch"` succeeds | A branch with no worktree, left from earlier work | Ask whether to attach a worktree to it (`git -C "$main_checkout" worktree add "$worktree" "$branch"`) or pick another slug. |
  | `git -C "$main_checkout" show-ref --verify --quiet "refs/remotes/origin/$branch"` succeeds | Someone pushed the branch already | Ask whether to work on it (`git -C "$main_checkout" worktree add --track -b "$branch" "$worktree" "origin/$branch"`) or pick another slug. Never overwrite it. |

## 3. Create the worktree

On the host:

```bash
git -C "$main_checkout" worktree add --no-track -b "$branch" "$worktree" origin/main
```

`--no-track` keeps `origin/main` from becoming the branch's upstream, so a bare `git push` can't land on `main`. The first push sets the real one.

## 4. Switch into the worktree

Call the `EnterWorktree` tool with `path` set to `$worktree`, as an absolute path. The rest of the session then works in the worktree, and its commands run from the worktree's root.

- `EnterWorktree` accepts the path when the session started in this repo's main checkout, because `git worktree add` registered it there.
- It refuses when the session is already in another worktree, or started outside this repo: from there it only accepts worktrees under `.claude/worktrees/`. Then skip this step, and say so in the report.
- If the branch changes `.claude/` or `AGENTS.md`, suggest a new session in the worktree (`cd "$worktree" && claude`), so that its settings and skills come from the branch.

## 5. Get the worktree ready to run tools

- Nothing needs starting. Each tool runs in a throwaway container: `docker compose run --rm -T toolkit <cmd>` from the worktree's root, which mounts this worktree and is removed when the command exits.
- The image is shared between checkouts. If the branch changes `.devcontainer/`, run `docker compose build` in the worktree first.
- **Local secrets:** a new worktree has no `.env`. If the work needs one, ask the person to copy it from the main checkout themselves (`cp "$main_checkout/.env" "$worktree/"`). The next command picks it up. Never read or copy `.env` yourself.
- In the worktree, the toolkit container runs every tool except git. Run git through `.devcontainer/in-container.sh`.

## 6. Report and hand over

- Report the path, the branch, the base commit (`git -C "$worktree" log --oneline -1`), and whether the session switched into the worktree. When the work has a Jira ticket, add its key and the D2 its design URL points at.
- **All work happens in the worktree.** If the session didn't switch, edit files under `$worktree`, run commands with `cd "$worktree" && …`, and never edit the main checkout by mistake. For a long piece of work, suggest a new session in the worktree (`cd "$worktree" && claude`).
