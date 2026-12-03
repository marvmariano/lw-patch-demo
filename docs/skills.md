# Claude Code skills

A skill is a step-by-step procedure in `.claude/skills/` that Claude Code follows for one of this repo's routine tasks, such as committing or opening a PR. The skills follow the rules in [AGENTS.md](../AGENTS.md).

To start a skill, type `/<name>` in Claude Code, or ask in your own words. Claude starts a skill when your request is like one of its trigger phrases, so you don't need the exact words. Each skill keeps its phrases in the `when_to_use` field of its `SKILL.md`, and `/skill-triggers` prints them from there. The table below copies them.

| Skill | What it does | Trigger phrases |
|---|---|---|
| `start-work` | Creates a worktree and a `feature/` branch from `origin/main`, and switches the session into it. Given a Jira key, it checks that the ticket links an approved D2, and puts the key in the branch name. | "start work on X", "new branch for X", "set up a worktree for X", "create a worktree for X", "begin a new change" |
| `finish-work` | Once a PR merges or the work is abandoned, removes the worktree and the branch, locally and on GitHub, and updates the main checkout. It warns before deleting anything in the worktree's `plans/`. | "finish work on X", "clean up the worktree for X", "remove the worktree for X", "the PR merged, clean up", "abandon the branch for X" |
| `commit-push` | Runs the checks for what changed, commits with no attribution, and pushes. | "commit", "push", "commit and push", "commit this", "push this branch", "re-push", "push the fix to the PR" |
| `open-pr` | Writes the PR title and description, checks them with a script, shows them to you, and then opens the PR. | "open a PR", "create a PR", "raise a PR", "put up a PR", "PR this", "write the PR description", "draft the PR title", "update the PR description" |
| `approve-pr` | Approves a teammate's PR in one review, with any points that don't block the merge. | "approve the PR", "approve it", "write an approval message", "approve with non-blockers", "list the non-blockers and approve" |
| `post-pr-findings` | Posts review findings to a teammate's PR in one review, and says which ones block the merge. | "post the findings", "post the validated findings to the PR", "post these to the PR", "leave the findings as review comments", "comment the findings on the PR" |
| `handoff` | Writes `plans/handoff-<name>.md`, so that a new session can continue the work. | "create handoff", "create a handoff", "update the handoff", "replace the handoff", "write the handoff for the next session", "the handoff for the rebase and steps 1-4" |
| `plain-english` | Rewrites text in plain English, and checks it with a script. The other skills use its rules. | "rewrite this", "tighten this", "simplify this", "plain-English this", "this is unclear" |
| `write-design` | Writes a new D1 or D2 in `designs/`, to [How We Design](../designs/how-we-design.md). | "write a D1 for X", "draft a design for the network", "propose an approach for X", "write the D2 for X" |
| `amend-design` | Changes an existing design, and keeps every ID stable. | "update the D2 for X", "fix the network design", "answer the pending requirement", "shorten the D1", "the code changed, update the design" |
| `demo-video` | Records a narrated, subtitled video of a web app feature. | "make a demo video of the X feature", "record a narrated demo of this", "turn this flow into a subtitled video", "screencast this with voiceover", "get a demo ready to post" |
| `screenshot` | Takes a screenshot of one part of a web page, with a 20px border. | "screenshot the X", "take a screenshot of this dialog", "grab an image of the menu" |
| `skill-triggers` | Lists each skill's trigger phrases, and any phrase that two skills share. | None. Only a person can start it, by typing `/skill-triggers`. |

- **A session loads the skills from the checkout it starts in.** A skill that a branch adds or changes appears only in a session started in that branch's worktree, or after the branch merges.
- **A personal skill with the same name hides a project skill.** Personal skills are in `~/.claude/skills/`. Give yours different names, such as with a `local-` prefix, so that the project's skills still load.
- **Claude asks before it runs a checker script**, unless `.claude/settings.json` allows that script.
- **Drafts go in `plans/`**, which is gitignored, because the toolkit containers can read only the files in the checkout.
- **`demo-video` and `screenshot` need more than Docker on your Mac.** Both control Chrome through the chrome-devtools MCP server, which you add to Claude Code yourself. `screenshot` crops images with the macOS `sips` command. `demo-video` runs its build script with `uv`, needs `ffmpeg`, and downloads a voice model of about 340 MB on its first run.
