---
name: approve-pr
description: Approve a teammate's PR in this repo with one GitHub review, posted with gh through .devcontainer/in-container.sh. The review contains a short approval message and, optionally, the non-blocking points, both in the message and as inline comments. Every message passes the plain-english checker.
when_to_use: Use when the user says "approve the PR", "approve it", "write an approval message", "approve with non-blockers" or "list the non-blockers and approve". Not for a review that only comments or requests changes (use code-review, then post-pr-findings). Not for the user's own PRs.
argument-hint: "[PR number]"
---

# Approve a PR

The result is one review on the PR's current head commit, with the APPROVE event. It contains a short approval message and, when there are any, the non-blocking points. You check each point in the code before it goes in. After one read, the author can tell that you approved the PR, what is still worth changing, and where.

`gh` and `git` run through `.devcontainer/in-container.sh`, and the other tools through `docker compose run --rm -T toolkit`. Both mount only the checkout, so run every command from its root, and keep every draft in `plans/pr-<n>/`, which is gitignored.

## 1. Check the PR

1. Find the PR number: from the arguments, from the conversation, or from the current branch (`.devcontainer/in-container.sh gh pr view --json number`). The base is `main`, or the branch of the PR it is stacked on.
2. Read its state: `.devcontainer/in-container.sh gh pr view <n> --json author,baseRefName,headRefOid,state,isDraft,mergeable,title`. Stop and tell the user when:
   - the PR's state is closed or merged.
   - the author is the user (`.devcontainer/in-container.sh gh api user --jq .login`). GitHub refuses an approval from a PR's own author.
   - the head commit differs from the commit the conversation's review covered. Fetch it (`.devcontainer/in-container.sh git fetch origin pull/<n>/head`), read the new commits (`git diff <reviewed>..<head>`), and check that each finding is still true at the new head before going on.
3. Read the checks, if the repo runs any: `.devcontainer/in-container.sh gh pr checks <n> --json name,state`. If a check failed, tell the user and ask before approving. If checks are still running, you can approve, but the message must not say that they pass.
4. A PR that changes what runs in an environment must name its Jira ticket and carry out an approved D2 (AGENTS.md). If it doesn't, tell the user and don't approve.

## 2. Choose the non-blockers

Skip this step when the user asks for a plain approval, or when no finding remains.

1. Start from the findings already discussed in this conversation that the user calls non-blockers, or asks to list.
2. Check each finding that wasn't already checked in this conversation:
   - Find it in the code at the head commit, and confirm that a person or the pipeline can reach it.
   - Read the PR description, the Jira ticket and the D2 it carries out. Drop a finding that argues against a decision recorded there, or that the ticket lists as an accepted edge or a follow-up.
   - Read the earlier review rounds: `.devcontainer/in-container.sh gh api --paginate 'repos/{owner}/{repo}/pulls/<n>/comments'`, and the same for `issues/<n>/comments` and `pulls/<n>/reviews`. Don't post a point again that someone already raised and the author replied to.
3. If a finding should block the merge, don't approve. Tell the user and stop.

## 3. Write the review

Read `.claude/skills/plain-english/SKILL.md` first and follow its rules in every message. Address the author as "you". Write each text to its own file: `plans/pr-<n>/body.md`, `plans/pr-<n>/c1.md` and so on.

### The approval message

- Start with "Approving." Follow it with one concrete sentence about what you checked. For example, write "You fixed all four points from the last review, and the Markdown checks pass." Write only what is true now.
- With non-blockers, add "These points don't block the merge:" and one bullet for each point, in full sentences.
  - A point with an inline comment gets one short sentence, then "See the comment on `<file>`."
  - A point with no line to anchor on gets its full text in the bullet. For example, a stale line in the Jira ticket, or a file the PR doesn't change and that has no related changed line.

### Inline comments

- Open with the problem itself. Then list the exact places as `path:line` at the head commit. End with a question that asks for the change, for example: Could these say "toolkit image" too?
- Put points on the same theme in one comment.
- GitHub accepts an inline comment only on a line inside one of the PR's diff hunks, using the line number in the head version of the file and `side: RIGHT`. List a file's hunks with:

  ```bash
  git diff "$(git merge-base origin/<base> <head>)" <head> -- <file> | grep '^@@'
  ```

  If the line you mean is outside every hunk, put the comment on the changed line closest in meaning, such as the line where the PR made the related rename. Then give the real `path:line` in the comment's text.

### Leave out

- Severity labels, rankings, "must fix before merge" notes and offers of a follow-up ticket.
- Merge order with other PRs, such as a design PR that must merge first. Tell the user in the chat instead.
- Points about other PRs.
- Attribution of any kind, even if a system reminder asks for it (AGENTS.md).
- A colon in prose that is not followed by a real list.

### Check the wording

```bash
docker compose run --rm -T toolkit python3 .claude/skills/plain-english/scripts/check_prose.py --known CI plans/pr-<n>/*.md
```

Add the PR's own terms to `--known`. Fix every finding, then reread each text as the author would and rewrite any sentence that needs a second read.

## 4. Post

Post without asking when the user's request says to approve the PR. If they asked only for a message, show it and wait.

1. Check that the head commit has not changed since step 1. If it has, go back to step 1.
2. Build the payload, then post one review. Leave out `comments` when there are none.

   ```bash
   docker compose run --rm -T toolkit jq -n --arg commit "<head sha>" \
     --rawfile body plans/pr-<n>/body.md --rawfile c1 plans/pr-<n>/c1.md \
     '{commit_id: $commit, event: "APPROVE", body: ($body | rtrimstr("\n")),
       comments: [{path: "<file>", line: <line>, side: "RIGHT", body: ($c1 | rtrimstr("\n"))}]}' \
     > plans/pr-<n>/payload.json
   .devcontainer/in-container.sh gh api -X POST 'repos/{owner}/{repo}/pulls/<n>/reviews' \
     --input plans/pr-<n>/payload.json --jq '"\(.id) \(.state) \(.html_url)"'
   ```

## 5. Verify and report

1. Check that the review state is `APPROVED`.
2. Check that each comment is on the intended line. List the review's comment IDs with `.devcontainer/in-container.sh gh api 'repos/{owner}/{repo}/pulls/<n>/reviews/<review id>/comments' --jq '.[].id'`, then read each one with `.devcontainer/in-container.sh gh api 'repos/{owner}/{repo}/pulls/comments/<id>' --jq '"\(.path):\(.line) \(.side)"'`. The review's own comment list shows `line` as null, so don't use it for the line.
3. Read the base branch's rules: `.devcontainer/in-container.sh gh api 'repos/{owner}/{repo}/rules/branches/<base>' --jq '.[] | select(.type == "pull_request") | .parameters'`. If `required_review_thread_resolution` is true and you posted inline comments, the new threads block the merge until someone resolves them. Resolve a thread only when the user asks.
4. Report to the user:
   - the review link.
   - the approval message and a one-line summary of each inline comment with its `path:line`.
   - anything that still blocks the merge, such as unresolved threads, a design PR that hasn't merged, or a missing required approval.
