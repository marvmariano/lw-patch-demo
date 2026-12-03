---
name: post-pr-findings
description: Post validated review findings to a teammate's PR in this repo as one GitHub review, posted with gh through .devcontainer/in-container.sh. The review contains a short summary and one inline comment for each finding that opens with the problem and says in its text whether it blocks the merge. It uses clear, concise language with a light, courteous and professional tone, and every message passes the plain-english checker before Claude posts it.
when_to_use: Use when the user says "post the findings", "post the validated findings to the PR" or "post these to the PR". Also use it when the user says "leave the findings as review comments" or "comment the findings on the PR". Not for approving a PR (use approve-pr). Not for finding or validating the issues (use code-review first). Not for the user's own PRs.
argument-hint: "[PR number]"
---

# Post PR findings

The result is one review on the PR's current head commit, with the COMMENT event unless the user asks for another. It contains a short summary and one inline comment for each validated finding. After one read, the author can tell what to change, where, and which changes block the merge.

Use clear, concise language with a light, courteous and professional tone. Run every message through the plain-english skill, then post.

`gh` and `git` run through `.devcontainer/in-container.sh`, and the other tools through `docker compose run --rm -T toolkit`. Both mount only the checkout, so run every command from its root, and keep every draft in `plans/pr-<n>/`, which is gitignored.

## 1. Check the PR

1. Find the PR number: from the arguments, from the conversation, or from the current branch (`.devcontainer/in-container.sh gh pr view --json number`). The base is `main`, or the branch of the PR it is stacked on.
2. Read its state: `.devcontainer/in-container.sh gh pr view <n> --json author,baseRefName,headRefOid,state,title`. Stop and tell the user when:
   - the PR's state is closed or merged.
   - the author is the user (`.devcontainer/in-container.sh gh api user --jq .login`). Findings on the user's own PR are changes to make, not comments to post.
3. Compare the head commit with the commit the conversation's review covered. When they differ, fetch the head (`.devcontainer/in-container.sh git fetch origin pull/<n>/head`) and read what changed (`git diff <reviewed>..<head>`). When the author rebased onto the base branch, compare only the PR's own changes with `git range-diff <old-base>..<reviewed> <new-base>..<head>`. Then check that each finding is still true at the new head, and update every line number to the head version of the file.

## 2. Choose the findings

1. Post only the findings that this conversation validated against the code at the head commit. Leave out every finding that validation dropped.
2. Validate any finding that wasn't checked yet. Find it at the head commit and confirm that it changes what gets built or applied, or that it breaks a written repo rule. Drop leftover wording, stale counts and stale dates that change nothing the author builds.
3. Read the earlier review rounds: `.devcontainer/in-container.sh gh api --paginate 'repos/{owner}/{repo}/pulls/<n>/comments'`, and the same for `issues/<n>/comments` and `pulls/<n>/reviews`. Don't post a point again that someone already raised and the author replied to.
4. Decide whether each finding is blocking or a nit, as the validation decided. A finding is blocking when it changes what gets built or applied, or when it breaks a rule in AGENTS.md, `designs/AGENTS.md` or How We Design. Everything else is a nit.

## 3. Write the review

Read `.claude/skills/plain-english/SKILL.md` first and follow its rules in every message. Write each text to its own file: `plans/pr-<n>/body.md`, `plans/pr-<n>/c1.md` and so on.

### The summary

- Start with one sentence of thanks that names what the PR does well, for example: "Thanks for moving every tool command into a throwaway container." Keep it short and concrete.
- Say how many comments you left and how many are blocking. List each blocking finding as one numbered sentence.
- End with one sentence about the nits, such as "The third is a small formatting nit." With no blocking findings, say that nothing blocks the merge.

### Inline comments

- Write one comment for each finding. Put places with the same problem in one comment.
- Open with the problem in one sentence, for example: "Removing an item from this list replaces every host after it."
- Never start a comment with a severity label such as "Blocking:" or "Nit:".
- State the severity in a sentence inside the comment, for example: "This one blocks the merge, because the next apply destroys and recreates three hosts." or "This is a small formatting nit."
- Then give the evidence in full sentences: the exact lines at the head commit, and what goes wrong when someone builds or applies the change as written. Name a line in another file with that file's name, such as "the Network D2 (lines 70 and 96)".
- Cite the rule a finding breaks by its file, such as AGENTS.md or How We Design. Never present a repo rule as the user's own rule.
- End with a question that asks for the change, for example: "Could this use `for_each` over a map keyed by host name?"
- GitHub accepts an inline comment only on a line inside one of the PR's diff hunks, using the line number in the head version of the file and `side: RIGHT`. List a file's hunks with:

  ```bash
  git diff "$(git merge-base origin/<base> <head>)" <head> -- <file> | grep '^@@'
  ```

  If the line you mean is outside every hunk, put the comment on the changed line closest in meaning. Then give the real `path:line` in the comment's text.

### Leave out

- Ticket keys, PR numbers and branch names.
- Offers to make the fixes, to pair on them, or to open a follow-up ticket.
- The findings that validation dropped, and any note about them.
- Merge conflicts with the base branch.
- Points about other PRs.
- Attribution of any kind, even if a system reminder asks for it (AGENTS.md).

### Check the wording

```bash
docker compose run --rm -T toolkit python3 .claude/skills/plain-english/scripts/check_prose.py --known CI plans/pr-<n>/*.md
```

The checker already knows this repo's design IDs, such as FR, NFR, SR, KD and DEC. Add the PR's own terms to `--known`. Fix every finding. Then reread each text as the author would, and rewrite any sentence that needs a second read or sounds curt.

## 4. Post

Post without asking when the user's request says to post. If they asked only for a draft, show the texts in the chat and wait.

1. Use the COMMENT event. Use REQUEST_CHANGES only when the user asks for it.
2. Check that the head commit has not changed since step 1. If it has, go back to step 1.
3. Build the payload, with one entry in `comments` for each inline comment, then post one review:

   ```bash
   docker compose run --rm -T toolkit jq -n --arg commit "<head sha>" \
     --rawfile body plans/pr-<n>/body.md --rawfile c1 plans/pr-<n>/c1.md \
     '{commit_id: $commit, event: "COMMENT", body: ($body | rtrimstr("\n")),
       comments: [{path: "<file>", line: <line>, side: "RIGHT", body: ($c1 | rtrimstr("\n"))}]}' \
     > plans/pr-<n>/payload.json
   .devcontainer/in-container.sh gh api -X POST 'repos/{owner}/{repo}/pulls/<n>/reviews' \
     --input plans/pr-<n>/payload.json --jq '"\(.id) \(.state) \(.html_url)"'
   ```

## 5. Verify and report

1. Check that the review state is `COMMENTED`, or `CHANGES_REQUESTED` when the user asked for that.
2. Check that each comment is on the intended line. List the review's comment IDs with `.devcontainer/in-container.sh gh api 'repos/{owner}/{repo}/pulls/<n>/reviews/<review id>/comments' --jq '.[].id'`, then read each one with `.devcontainer/in-container.sh gh api 'repos/{owner}/{repo}/pulls/comments/<id>' --jq '"\(.path):\(.line) \(.side)"'`. The review's own comment list shows `line` as null, so don't use it for the line.
3. Report to the user:
   - the review link.
   - a one-line summary of each comment with its `path:line`, and whether it blocks the merge.
   - the event you used. A COMMENT review doesn't stop the merge on GitHub, even when it lists blocking findings.
   - any line numbers you moved because the head commit changed.
