# Decision Log

How this repository and its toolchain work, and why. What the repository builds in environments is designed in [designs/](../designs/README.md) instead (DEC-7). Each entry, DEC-n, records its date, context, the decision and its consequences. Code comments, runbooks and `AGENTS.md` point here rather than restating it. Add new entries at the end; when a decision changes, add an entry that supersedes the old one rather than rewriting it.

## DEC-1. Agent instructions live in AGENTS.md

- **Date:** 2026-11-19
- **Context:** People and several AI tools work in this repo, and each tool looks for its own instruction file.
- **Decision:** `AGENTS.md` holds every convention and hard rule. `CLAUDE.md` is one line, `@AGENTS.md`, so Claude Code imports the same file.
- **Consequences:** Rules are written once and stay tool-neutral. When something goes wrong that a rule would have caught, add the rule and its reason to `AGENTS.md`.

## DEC-2. No change to a real environment happens locally

- **Date:** 2026-11-19
- **Context:** Terraform, Ansible and Bash scripts can all change real infrastructure, and the toolkit container may hold real credentials.
- **Decision:** Nobody changes a real environment from a local machine, whether from the host or the toolkit container. Local work is limited to reads: `terraform plan`, `ansible-playbook --check --diff`, and scripts with `--dry-run`. Terraform state commands count as changes. Changes will go through a pipeline. Git is not an environment: anyone may commit and push locally.
- **Consequences:** Until the pipeline exists, real environments don't change from this repo. `.claude/settings.json` denies the common Terraform forms (apply, destroy, state changes, and every host `terraform` command). There is no break-glass exception.

## DEC-3. Every dependency lives in a pinned toolkit container

- **Date:** 2026-11-19
- **Context:** Hosts differ (stock macOS has bash 3.2 and BSD tools), and installing toolchains on each machine drifts.
- **Decision:**
  - **The image:** `.devcontainer/Dockerfile` builds a simple image with Terraform, Taskfile, Ansible (ansible-core, ansible-lint, yamllint) and Bash tooling (shellcheck, shfmt).
  - **Pinning:** every tool is pinned, and Terraform is checked against HashiCorp's SHA256SUMS.
  - **Access:** the root `docker-compose.yml` runs it as the `toolkit` service. VS Code attaches to that same container, and host-side tools (Claude Code, a terminal) use `docker compose exec toolkit <cmd>`.
  - **Build platform:** it builds natively, with no forced `linux/amd64`.
  - **Version control:** the devcontainer is committed.
- **Consequences:**
  - **Host needs:** only Docker Desktop, git and Claude Code.
  - **Pin bumps:** bumping a pin means a rebuild.
  - **SSH and git:** the container uses Docker Desktop's forwarded SSH agent and a read-only `~/.gitconfig`, so git and Ansible's SSH connections work inside it without copying keys. That socket path exists only under Docker Desktop.
  - **Bash scripts** target the container (bash 5.2, GNU coreutils), not the host.

## DEC-4. Local secrets live in .env

- **Date:** 2026-11-19
- **Context:** Local work needs credentials, and no secret store has been chosen.
- **Decision:** Local secrets live in `.env`, which is gitignored and loaded into the toolkit container through an optional `env_file`. The committed `.env.example` lists every key with no values. Terraform reads `TF_VAR_<name>`, and Ansible reads `lookup('ansible.builtin.env', ...)`.
- **Consequences:**
  - Adding a secret means adding its key to `.env.example` in the same change.
  - Credentials in `.env` should be read-only where the platform allows, which backs up DEC-2.
  - Revisit this if a secret store is adopted.

## DEC-5. Terraform is kept provisionally

- **Date:** 2026-11-19
- **Context:** It isn't yet confirmed that this project will use Terraform, and no cloud provider has been chosen.
- **Decision:** Keep the provider-neutral Terraform rules in `AGENTS.md`, and Terraform in the image, marked provisional.
- **Consequences:**
  - tflint, provider-specific security rules and a cloud CLI wait for a provider.
  - If Terraform is dropped, remove its `AGENTS.md` section, the binary and its permission rules.

## DEC-6. Git and gh run in a throwaway container, from any checkout

- **Date:** 2026-11-19, with gh added 2026-11-20
- **Context:**
  - In a linked worktree, `.git` is a one-line file pointing into the main checkout's `.git` by its absolute host path. The toolkit service mounts only the checkout, at `/workspaces/lw-patch-demo`, so git fails there in a worktree.
  - VS Code's `dev.containers.experimentalMountGitWorktreeCommonDir` setting doesn't fix this: it needs worktrees created with `--relative-paths`, and it skips Docker Compose configs.
  - gh should live in the container like every other tool, but no secret or key may be stored there. Unlike git over SSH, the GitHub API has no agent: gh must hold a token to call it.
- **Decision:** `.devcontainer/in-container.sh` runs one git or gh command in a `docker run --rm` container from the toolkit image:
  - **Mounts:** the checkout and, in a worktree, the main `.git` are mounted read-write at their host paths, so the worktree's pointer resolves. A commit writes objects, refs and the worktree's index into the main `.git`.
  - **Authorization:** Docker Desktop's SSH agent socket. The private keys never enter the container.
  - **Host keys:** `~/.ssh/known_hosts` is mounted read-only with `StrictHostKeyChecking=yes`, so an unknown host key fails instead of being trusted on first use. Keepalives stop long pre-push hooks from dropping the connection.
  - **Identity:** the host's `user.name` and `user.email` go in as `GIT_AUTHOR_*` and `GIT_COMMITTER_*`. `~/.gitconfig` isn't mounted.
  - **Per-command config:** `safe.directory=*`, because the mounted files may belong to another user. `gc.worktreePruneExpire=never`, because the other worktrees aren't mounted, and an automatic gc would otherwise prune their records after three months.
  - **gh's token:**
    - It is a fine-grained token limited to this repository (pull requests write, contents read), kept in the macOS keychain item `lw-patch-demo-gh`.
    - For a gh command only, the script reads it into its own environment and passes it as `-e GH_TOKEN`, by name, so it never appears on a command line.
    - It is never written to the image, a container, a Docker volume or `.env`, and git commands don't get it.
    - The `toolkit` service has gh but no token.
- **Consequences:**
  - Git works in a container from the main checkout and from every worktree. Git on the host still works.
  - **gh exists only in the image**, so the host needs nothing new.
  - **While a gh command runs, its container holds the token** in memory and in its environment, where `docker inspect` would show it. That is the least any API client needs. It is gone when the container is removed.
  - The token expires, so it needs rotating. The organization may have to approve fine-grained tokens before they work.
  - Claude Code is denied `security find-generic-password`, so an agent can't read the token into a transcript.
  - It is the one host-side script, so it targets bash 3.2.
  - It refuses `git worktree`, which belongs on the host.
  - **While it runs, the container can use every key in your SSH agent.** It can't copy them out. Your `~/.ssh/config` isn't mounted, so `IdentitiesOnly` doesn't apply and ssh offers every agent key in turn. To limit the container to one key, run a separate agent that holds only that key.
  - The remote URL must name the SSH user (`git@github.com:...`), because the host's ssh config isn't there.
  - When a pre-push gate arrives, install its hooks from the container, so they point at tools in the image.

## DEC-7. Infrastructure is designed in designs/ before it is built

- **Date:** 2026-11-20
- **Context:**
  - The infrastructure's shape (networks, access, the data kept, the pipeline) is expensive to change once built, and should be reviewed before any Terraform or Ansible builds it.
  - Lightworks' other projects design in two stages, a D1 that sets the approach and a D2 that the code is built from, with rules agents can write to. Their pages are written for a different organization and product.
  - This log already numbered its entries D1 to D6, which would collide with the design stages.
- **Decision:**
  - **Where:** a top-level `designs/` folder, one folder per capability, each with a D1 and a D2. Designs stop at D2.
  - **Process:** `designs/how-we-design.md` and the templates in `designs/templates/`, written for this repository: infrastructure sections, keep-out lists and examples, and nothing carried over from another organization.
  - **Agent rules:** `designs/AGENTS.md`, which `designs/CLAUDE.md` imports, so they load only when working in that folder.
  - **Approval:** any teammate other than the author approves a D1 or a D2, and merging approves it.
  - **Enforcement:** every Jira ticket that changes what runs in an environment carries the design URL of the approved D2 it carries out, and its PR names the ticket.
  - **IDs:** this log's entries are renamed DEC-1 to DEC-6, so D1 and D2 mean only the design stages.
  - **Checks:** markdownlint-cli2 and lychee, pinned in the toolkit image, lint the Markdown and check internal links and anchors. Node is in the image only for markdownlint-cli2.
- **Consequences:**
  - Rationale has two homes, split by subject: this log for the repository and its toolchain, and `designs/` for what runs in environments.
  - Until design structure and size checks exist, the reviewer and the agent's self-review hold designs to their templates.
  - Approval is enforced only once `main` requires an approving review.
  - A ticket can't link a design that doesn't exist yet, so the first infrastructure work starts with a D1.

## DEC-8. A hook makes agents read How We Design before editing a design

- **Date:** 2026-11-20
- **Context:**
  - `designs/AGENTS.md` makes reading `designs/how-we-design.md` the first step of any design edit. An agent can talk itself out of a rule written only in prose, and a design written from memory drifts from the process.
  - Claude Code hooks run on the host, where Claude Code runs. A hook that checks what the agent has read must read the session transcript under `~/.claude`, which the toolkit container doesn't mount.
- **Decision:**
  - `.claude/hooks/require-design-prereqs.sh` runs before every Edit, Write and MultiEdit, through `.claude/settings.json`.
  - It blocks an edit to a `d1-*.md` or `d2-*.md` in `designs/` until the transcript of the agent making the edit shows a Read of `designs/how-we-design.md`. A subagent's own transcript is checked, so a subagent must read the page itself.
  - It fails open, with a warning, when it can't check: no `jq`, no transcript, or a transcript with no tool call it recognizes, which would mean the format has changed. Lines it can't parse, such as one still being written, are skipped.
  - The `write-design` and `amend-design` skills carry the procedure, including a word counter for the size caps and a review by a fresh subagent.
- **Consequences:**
  - The hook is a second host-side script, beside `in-container.sh`. It stays bash 3.2-compatible and uses only `/usr/bin/jq`, which macOS ships.
  - Only Claude Code enforces the read. Other tools rely on `designs/AGENTS.md`.
  - The check depends on Claude Code's transcript layout, `<session>.jsonl` with subagents in `<session>/subagents/agent-<id>.jsonl`. If that changes, the hook fails open or blocks wrongly, and needs updating.

## DEC-9. Each tool command runs in a throwaway container

- **Date:** 2026-11-21
- **Supersedes:** the Access bullet of DEC-3, which had host-side tools run commands in a long-running container with `docker compose exec`.
- **Context:**
  - Each checkout and worktree started its own long-running toolkit container, and nothing stopped it. Containers piled up after their work had merged, and an old one kept running an outdated image after a rebuild.
  - git and gh already run in a throwaway container, one per command (DEC-6).
- **Decision:**
  - Host-side tools, such as Claude Code and a terminal, run each command with `docker compose run --rm -T toolkit <cmd>`. Docker removes the container when the command exits.
  - The `toolkit` service has no long-running command, and it uses Docker's default bridge network, so `run` leaves no container or network behind.
  - VS Code supplies its own command to keep a container up while a window is attached (`overrideCommand`), and stops it when the window closes (`shutdownAction: stopCompose`).
  - Claude Code's deny rules match any `docker compose` command, whatever starts the container, and its allow rules match `docker compose run --rm`.
- **Consequences:**
  - Nothing is left running, so there is nothing to take down. start-work no longer starts a container, and its clean-up's `docker compose down` only removes a container VS Code stopped.
  - Each command takes about 0.2 seconds longer to start than `exec` into a running container did.
  - Each command reads `.env` and uses the current image, so a change to either applies to the next command, with no container to recreate.
  - Nothing persists in a container between commands. A command can rely only on the image and the mounted checkout.

## DEC-10. Playbooks change the disposable lab inventories locally

- **Date:** 2026-12-02
- **Context:**
  - This repository is a sandbox, copied from the original repository at commit `2b7b1f4`, for learning to build a patching framework from a design.
  - Only runs that really patch, restart and reboot servers prove the framework. DEC-2 allows only `--check` runs locally.
  - The lab is virtual machines on the engineer's laptop, created and destroyed from this repository. Nobody else uses them, and nothing on them matters once they are gone.
  - The sandbox has no Jira project.
- **Decision:**
  - The lab inventories, `ansible/inventories/lab-nonprod/` and `ansible/inventories/lab-prod/`, are disposable local environments, not real ones. Playbooks may run against them without `--check`, from the toolkit container.
  - A lab inventory lists only lab virtual machines on the engineer's laptop. A host anywhere else makes it a real inventory, and DEC-2 applies to it in full.
  - Every other inventory, and any Terraform root, stays under DEC-2.
  - A design's Document Info writes None in its Epic row, with the reason. A pull request that builds from a design links the design instead of a ticket.
- **Consequences:**
  - The first hard rule in `AGENTS.md` names the lab inventories as its one exception.
  - Evidence records from lab runs are demo output. They prove nothing about a real environment.
  - If the sandbox ever manages a real host, or the work moves into the original repository, a new entry supersedes this one.

## DEC-11. A PR with no Jira ticket uses its number as its title's key

- **Date:** 2026-12-02
- **Context:**
  - In the original repository, a PR title starts with its Jira key, such as `[KEY-123]`, and a PR with no ticket has no key.
  - This sandbox has no Jira project (DEC-10), so none of its PR titles would have a key, and they would lose the shape the team's PR titles have.
- **Decision:**
  - A PR with no Jira ticket starts its title with its own number: `[PR-123] Add the private subnets`.
  - GitHub numbers a PR only when it creates it, so the open-pr skill creates the PR with the bare title, then adds the key.
  - Commit subjects have no key, because the PR doesn't exist yet at commit time.
- **Consequences:**
  - Titles keep the original repository's shape. The open-pr checker already accepts `[PR-123]` as a key, so it doesn't change.
  - Opening a PR takes one more call, to add the key to its title.
  - A PR with a Jira ticket uses the ticket's key, as in the original repository.

## DEC-12. The engineer approves their own PRs in the sandbox

- **Date:** 2026-12-02
- **Context:**
  - In the original repository, a teammate other than the author approves each design, and merging approves it (DEC-7).
  - One engineer works in this sandbox, so no second person reviews its PRs.
- **Decision:**
  - The engineer reviews and merges their own PRs, standing in for a second approver.
  - The engineer records each review in a PR comment, because GitHub doesn't let an author approve their own PR.
- **Consequences:**
  - A sandbox design is approved without a second person's judgment, so it is practice, not a reviewed design.
  - Work that moves into the original repository goes through that repository's normal review.

## Open

Deliberately deferred, as of 2026-11-19:

- **Cloud provider:** determines tflint, provider security rules and the cloud CLI.
- **What Ansible manages:** the inventory source. Host keys come from the host's `~/.ssh/known_hosts`, mounted read-only, for now. Revisit that if the managed hosts are many or short-lived.
- **Environment names, and a Jira key** for commit and branch naming.
- **The pipeline (plan on PR, apply on merge):** the only path for real changes once it exists.
- **Not yet set up:**
  - a pre-push gate and `validate.sh`;
  - a Claude Code `PreToolUse` guard hook for commands that change real environments;
  - `CODEOWNERS`, and an approving review required on `main`;
  - design structure and size checks that fail a build (the `write-design` skill's counter only reports);
  - `REVIEW.md`;
  - Molecule;
  - trivy/checkov.
