# lw-patch-demo — Agent Instructions

Infrastructure as code: Terraform provisions, Ansible configures hosts, and Bash covers glue and one-off operations. Every rule here gives its reason. When something goes wrong that a rule would have caught, add the rule and its reason.

## Hard Rules

- **No change to a real environment happens locally**: not by you or a person, and not from the host or the toolkit container. Changes go through the pipeline. The pipeline doesn't exist yet, so until it does, real environments don't change from this repo.
  - **Never run these locally against anything real:**
    - `terraform apply` or `terraform destroy`;
    - `ansible-playbook` without `--check`;
    - an ad-hoc `ansible` command with a state-changing module;
    - a script without `--dry-run`.
  - **You may run** `terraform init`, `fmt`, `validate`, `plan`, `state list` and `state show`, and `ansible-playbook` with `--syntax-check`, `--list-hosts`, `--list-tasks` or `--check --diff`.
  - **The one exception is the lab.** The lab inventories, `ansible/inventories/lab-nonprod/` and `ansible/inventories/lab-prod/`, list only disposable virtual machines on your laptop. Playbooks may run against them without `--check`, from the toolkit container. A host anywhere else in them makes them real, and this rule applies in full (`docs/decisions.md` DEC-10).
  - **Enforcement:** `.claude/settings.json` blocks the common Terraform forms; this rule covers the rest.
  - **Credentials:** the container loads `.env`, so a command run there may carry real credentials. Where the platform allows it, keep the credentials in `.env` read-only, so a mistaken command can't change anything.
- **Git isn't an environment.** Anyone may commit and push locally, from the host or the container. The rule above is about real infrastructure, not the repository.
- **`--check` still runs some tasks.** A task marked `check_mode: false` runs for real under `--check`. Before a `--check` run against a real inventory, confirm that every such task in the play only reads.
- **Change Terraform state through code, never the CLI.** Use `moved {}`, `import {}` and `removed {}` blocks; they get reviewed in the PR and applied by the pipeline. `terraform state mv`, `state rm`, `state push`, `import`, `taint`, `untaint` and `force-unlock` change shared state, so they count as local changes: don't run them.
- **A change to what runs in an environment carries out an approved design.** Its Jira ticket's design URL points at the capability's approved D2 in `designs/`, and its PR names the ticket. Without that link, an approach nobody reviewed reaches the pipeline. Changes to the repo's own tooling and docs are exempt. This sandbox has no Jira project, so a PR links the design itself instead of a ticket (DEC-10). See [Designs and Decisions](#designs-and-decisions).
- **Code is the source of truth.** Terraform owns the resources it creates, and Ansible owns host configuration. Don't create, change or repair managed resources by hand (console, cloud CLI, SSH). Change the code, and let the pipeline apply it.
- **Prefer fixes in code.** When an apply or playbook fails, fix the module, role, ordering or state migration rather than working around it at runtime.
- **Recommend destroy/recreate when it is the right fix.** Don't steer around it when it is the safest way out of drift or a failed state transition. State the impact on each environment first. The pipeline carries it out, like any other change.
- **No secrets in the repo or the transcript.**
  - **Local secrets live only in `.env`**, which is gitignored; the toolkit container loads it. Never read, print or commit `.env`. Ask the person to set values in it.
  - **`.env.example` is committed** and lists every key `.env` needs, with no values. When code needs a new secret or setting, add its key to `.env.example` in the same change.
  - **No plaintext secrets** in `.tf`, `.tfvars`, inventory, `group_vars` or scripts.
  - **Don't print secret values**: no `env`, `printenv`, `set -x` or Ansible `debug` on anything that holds one.
- **Locally, a script that changes real state runs only with `--dry-run`.**
- **No attribution lines in commits or PRs.** Never add a `Co-Authored-By:` trailer (for anyone, human or tool), a "Generated with ..." line, a session link, or any other AI or tool attribution to a commit message or PR body. The person who commits and opens the PR owns the change. `.claude/settings.json` turns off Claude Code's own (`attribution`); this rule covers every tool and overrides any default or global instruction to add one.
- **Plans live in `plans/`**, which is gitignored. Don't commit planning documents.

## Tech Stack

| Layer | Tool |
|---|---|
| Provisioning | Terraform (provisional); no provider chosen yet |
| Configuration | ansible-core; collections pinned in `ansible/requirements.yml` |
| Scripting | Bash 5 |
| Linting | ansible-lint (`production` profile), yamllint, shellcheck, shfmt, markdownlint-cli2, lychee |
| Designs | Markdown and Mermaid in `designs/`, to the process in `designs/how-we-design.md` |
| Task runner | Taskfile |
| Toolchain | The `toolkit` container. Versions are pinned in `.devcontainer/Dockerfile` and `.devcontainer/requirements.txt`; don't restate them elsewhere. |

## Repository Layout

```text
.devcontainer/         # toolkit image (Dockerfile, requirements.txt, devcontainer.json) and in-container.sh
docker-compose.yml     # the toolkit service; loads .env
.env.example           # every local secret/setting key, no values (.env is gitignored)
.markdownlint-cli2.jsonc, lychee.toml   # Markdown lint and link-check settings
designs/
  AGENTS.md            # agent rules for writing designs, loaded in this folder
  README.md            # the Design Index
  how-we-design.md     # the design process
  glossary.md
  templates/           # d1.md, d2.md
  <capability>/        # d1-<capability>.md, d2-<capability>.md
ansible/
  ansible.cfg          # no default inventory: always pass -i
  .ansible-lint
  .yamllint            # symlink to ../.yamllint, so ansible-lint uses the repo's yamllint rules
  requirements.yml     # collections, exact versions
  inventories/<env>/   # hosts.yml, group_vars/, host_vars/
  playbooks/
  roles/<role>/
scripts/               # Bash
terraform/
  modules/<name>/                # reusable modules
  environments/<env>/<layer>/    # roots; each has backend.tf
docs/
  decisions.md         # the decision log: how the repo and its toolchain work
  skills.md            # guide for people: what each Claude Code skill does
  ansible-workflow.md  # guide for people: one Ansible change, ticket to merge
  runbooks/
plans/                 # gitignored
```

## Toolchain

Every tool lives in the `toolkit` image, which `.devcontainer/Dockerfile` defines and `docker-compose.yml` runs. The host has only Docker Desktop, git and Claude Code. Don't install tools on the host, and don't use a host binary that happens to exist: the host's Terraform, for example, is older than the pinned one.

- **Run each command in a throwaway container:** `docker compose run --rm -T toolkit <cmd>`. Docker removes the container when the command exits, so nothing is left running and there's nothing to take down (DEC-9).
  - `-T` skips the TTY, which a non-interactive caller doesn't have.
  - To run in a subdirectory, add `-w /workspaces/lw-patch-demo/<dir>` before `toolkit`.
  - Don't start a long-running container with `docker compose up -d`. The service has no long-running command, so it would exit at once.
- **Build the image** with `docker compose build`, after changing a pin in `.devcontainer/`. `docker compose run` builds it the first time.
- **SSH works inside the container.** It uses the host's SSH agent, for git and for Ansible's SSH connections alike.
- **Each command loads `.env`**, so a change to `.env` applies to the next command.
- **VS Code's Reopen in Container** keeps a container only while a window is attached, and stops it when the window closes.

### Git and gh in a container

- **Git in the `toolkit` service works only in the main checkout.** In a linked worktree, `.git` is a one-line file pointing into the main checkout's `.git` by its host path, and the service doesn't mount that path.
- **To run git or gh in a container from any checkout or worktree**, use `.devcontainer/in-container.sh git <arguments>` or `.devcontainer/in-container.sh gh <arguments>`, for example `.devcontainer/in-container.sh git push -u origin HEAD`.
  - It runs one command in a throwaway container from the toolkit image, with the checkout and the main `.git` mounted at their host paths.
  - It uses your SSH agent, `~/.ssh/known_hosts` with strict host-key checking, and your host `user.name` and `user.email`.
  - Git hooks run in the container too.
  - Its stdin reaches the command, so `git commit -F -` takes a message from a heredoc. A message or PR-body file must sit inside the checkout, because nothing else is mounted.
- **Git on the host works too.** Use the script when the work has to happen in the container.
- **gh runs only through the script.** It isn't installed on the host, and in the `toolkit` service it has no token on purpose.
  - The script reads a fine-grained token from the macOS keychain item `lw-patch-demo-gh` and passes it in for that one command. Nothing is stored in the container, a volume or `.env`.
  - **Never read the keychain item yourself.** `.claude/settings.json` denies `security find-generic-password`, so the token can't reach the transcript.
  - If the item is missing, ask the person to follow the README's "GitHub CLI" section.
- **Manage worktrees on the host.** The script refuses `git worktree`, because the container can't see the other worktrees: git there treats them as deleted, and `git worktree prune` would remove their records.
- **Claude Code skills, in `.claude/skills/`, cover the workflow.** Use them rather than improvising the steps:
  - `start-work`: a new worktree and branch from `origin/main`, with the Jira key in the branch name when there is a ticket, and the session switched into it.
  - `finish-work`: the clean-up once the work merges or is abandoned. It removes the worktree and the branch, locally and on GitHub.
  - `commit-push`: review, checks, staging, the message, the commit and the push, all through the script.
  - `open-pr`: the base (including a branch stacked on another PR), a title and a description with no attribution, opened with gh through the script.
  - `approve-pr` and `post-pr-findings`: one review on a teammate's PR, posted with gh through the script.
  - `handoff`: a file in `plans/` that lets a new session pick up the work.
  - `plain-english`: the writing rules, with a checker, for text other people read. The other skills apply it.
- Why it works this way, and its security caveats: `docs/decisions.md` DEC-6.

## Checking Your Work

There is no pre-push gate yet. After a change, run the checks for what you touched in the toolkit container, and report what you ran and what it said. If a check reports nothing because it found no files, the check is broken. It is not a pass.

- **Terraform:**
  - `docker compose run --rm -T toolkit terraform fmt -check -recursive terraform/`
  - In each changed root: `docker compose run --rm -T -w /workspaces/lw-patch-demo/<root> toolkit terraform init -backend=false`, then the same with `terraform validate`.
  - Where you have access, run `terraform plan` the same way.
  - tflint isn't installed yet; it arrives with the provider's ruleset once a provider is chosen.
- **Ansible:**
  - `docker compose run --rm -T -w /workspaces/lw-patch-demo/ansible toolkit ansible-lint`
  - `docker compose run --rm -T -w /workspaces/lw-patch-demo/ansible toolkit ansible-playbook --syntax-check -i inventories/<env> playbooks/<playbook>.yml`
- **Bash:** `docker compose run --rm -T toolkit shellcheck scripts/*.sh .devcontainer/*.sh .claude/hooks/*.sh`, `docker compose run --rm -T toolkit shfmt -d scripts/ .devcontainer/ .claude/hooks/`, and `docker compose run --rm -T toolkit bash -n <script>`. For a host-side script (see [Where scripts run](#where-scripts-run)), also run `/bin/bash -n <script>` on the host.
- **YAML:** `docker compose run --rm -T toolkit yamllint .`
- **Markdown**, including designs: `docker compose run --rm -T toolkit markdownlint-cli2` and `docker compose run --rm -T toolkit lychee .`, from the repo root. lychee checks links inside the repo and their `#anchors`, and skips external sites.

## Terraform

**Provisional:** Terraform's role in this repo isn't confirmed yet, and no provider has been chosen. These rules apply to any Terraform code that is added. If Terraform is dropped, remove this section.

### Versions and locks

- Every root (a directory with `backend.tf`) pins `required_version` and every provider with an exact `= X.Y.Z`, and commits its `.terraform.lock.hcl`.
- Child modules set `>=` floors only.
- All roots use the same provider versions.
- Lock for every platform that people and CI run on:

```bash
terraform providers lock -platform=linux_amd64 -platform=linux_arm64 -platform=darwin_arm64
```

### Structure

- **Modules** live in `terraform/modules/<name>/` with `main.tf`, `variables.tf`, `outputs.tf` and `versions.tf`, plus `policies/` when they load policy documents. Roots add `backend.tf` and `providers.tf`.
- **Don't repeat logic across roots.** Logic used by two roots goes in a module, and roots stay thin. `backend.tf` is the one per-root file you can't avoid, because backend blocks can't use variables.
- **Read another layer's outputs** through `terraform_remote_state` behind a local alias: `local.base = data.terraform_remote_state.base.outputs`.

### Style

- Code is `terraform fmt` clean as written.
- Label the primary or only resource of a type `this`. Use a semantic label only when a module has several resources of one type.
- Sort the blocks in `variables.tf` and `outputs.tf` alphabetically.
  - Every variable has a `type` and a `description`, and every output a `description`.
  - Mark secret values `sensitive = true`.
  - Add a `validation` block wherever a bad value would otherwise fail only at apply.
- Never hardcode account, project, subscription or tenant IDs. Read them from a data source or a variable.

### Plan-time safety

- **Gate an optional feature on a `bool` variable, not on whether a string is empty.** A predicate on a computed value, such as another module's output, is unknown at plan time and fails with `Invalid count argument` on fresh state. A bool is always known.

  ```hcl
  resource "<type>" "this" {
    count = var.enable_access_logging ? 1 : 0
    # ...
  }
  ```

- **Optional resources and blocks:** use `count = cond ? 1 : 0` for a whole optional resource, and a `dynamic` block with `for_each = cond ? [1] : []` for an optional nested block.
- **Collections:** use `for_each` over a map or set with stable keys, not `count` over a list. Removing an item from a list shifts every later index, and Terraform then destroys and recreates all of them.

### Changing addresses

These changes move a resource's state address:

- renaming a resource or module;
- wrapping resources in a new module;
- changing a `for_each` key.

Without a migration, Terraform destroys the old object and creates a new one. Add a `moved {}` block in the same change.

Before calling a change done, run `terraform plan` and confirm there are no unexpected destroys or replacements (`-/+`). Quote the plan's add/change/destroy line.

### Policy documents as YAML

Where a provider takes a JSON policy document (IAM, bucket and key policies), write it as YAML in the module's `policies/` and load it:

```hcl
policy = jsonencode(yamldecode(templatefile("${path.module}/policies/<name>.yaml", local.policy_vars)))
```

Never inline `jsonencode({...})` policies in `.tf` files. YAML is easier to read, diff and review.

### Tags

- Every resource carries `Project`, `Environment` and `Module` through `local.common_tags`.
- Where the provider supports default tags, they add `ManagedBy = "terraform"`.
- Adapt key names to the provider's rules once one is chosen: GCP labels, for example, must be lowercase.

```hcl
locals {
  common_tags = merge(var.tags, {
    Project     = var.project
    Environment = var.environment
    Module      = "<module-name>"
  })
}
```

### Security defaults

- **Least privilege.** Scope every permission to specific resources. Use a wildcard only for an action that can't be scoped to a resource, and narrow it with conditions.
- **Encrypt at rest, and in transit on every hop**, including traffic inside a private network or cluster. A plaintext hop is an accepted gap in the capability's D2, with its reason, never a default.
- **Expose nothing publicly** unless a D2 requirement says so.
- **Secrets reach Terraform as `TF_VAR_<name>`** in `.env`, into a variable marked `sensitive = true` with no default. `sensitive` hides a value from plan output but not from state, so treat state as secret.
- **After module work, run `/security-review`.**

## Ansible

### Running

- Run Ansible commands from `ansible/`, so that `ansible.cfg` and `.ansible-lint` apply.
- `ansible.cfg` sets no default inventory. Always pass `-i inventories/<env>`, so that no command reaches hosts by accident.
- **Host keys come from the host's `~/.ssh/known_hosts`**, which the container mounts read-only. A host whose key isn't recorded there fails with `Host key verification failed`. Ask the person to connect to it once from the host and check its fingerprint. Don't turn off `host_key_checking`, because a key trusted on first use can't be verified.
- Pin collections to exact versions in `requirements.yml`, and install them with `ansible-galaxy collection install -r requirements.yml` (into the gitignored `collections/`). Prefer collections to standalone Galaxy roles.

### Tasks

- **Use fully qualified names** for every module and plugin: `ansible.builtin.template`, not `template`.
- **Name** every play, block and task.
- **Use a module before `command`, `shell` or `raw`.** When no module fits:
  - Prefer `command`. Use `shell` only for pipes, redirection or globbing, and then set `set -o pipefail` and `executable: /bin/bash`.
  - Add `creates:`/`removes:` or `changed_when:` so the task is idempotent and reports change honestly. Add `failed_when:` when exit codes need interpreting.
- **File permissions:** set `mode` explicitly (quoted: `"0644"`) on every `file`, `copy` and `template` task, and `owner`/`group` where they matter.
- **Handlers:** restart or reload services through handlers, never unconditionally in a task.
- **Privilege:** put `become: true` on the tasks or blocks that need it, not on whole plays.
- **Templates:** start templated config files with `{{ ansible_managed | comment }}`.
- **YAML:** booleans are `true`/`false`, and files start with `---`.

### Idempotency and check mode

- **A second run of a playbook reports `changed=0`.** A task that reports changed on every run is a bug.
- **A playbook runs cleanly under `--check --diff`.** `command` and `shell` tasks don't execute in check mode, so whatever they register has no `stdout` or `rc`. Guard the tasks that use it with `when: not ansible_check_mode`, or mark the probe `check_mode: false` if it only reads.
- **`check_mode: false` is only for read-only tasks.** Those tasks really run under `--check`.

### Variables

- **Role defaults** go in `defaults/main.yml`, prefixed with the role name (`nginx_listen_port`). `vars/main.yml` is only for constants that shouldn't be overridden.
- **Document role inputs** in `meta/argument_specs.yml`; Ansible validates them when the role runs.
- **Environment-specific values** go in the inventory (`inventories/<env>/group_vars/`, `host_vars/`), never in roles or playbooks. Don't hardcode hosts, IPs or credentials in roles.

### Secrets

- **Secrets come from the environment**, which the toolkit container loads from `.env`.
  - Read each secret once in `group_vars`, and have roles use the plain variable name. A search then shows where each secret enters.
  - Pass `default=Undefined`, so an unset secret fails the run instead of silently becoming an empty string:

    ```yaml
    db_password: "{{ lookup('ansible.builtin.env', 'DB_PASSWORD', default=Undefined) }}"
    ```

- **`no_log: true`** on any task that takes or returns a secret. Never `debug` a secret.

## Bash

### Basics

- Scripts live in `scripts/`, are named `kebab-case.sh`, are executable, and start with `#!/usr/bin/env bash` and `set -euo pipefail`.
- Every script has a `usage()` function and `--help`, takes long-form flags, and fails with the usage message on an unknown argument.
- Errors go to stderr with a non-zero exit.
- Check required commands up front (`command -v jq >/dev/null || { echo "jq is required" >&2; exit 1; }`). Don't depend on a tool the devcontainer doesn't install.
- Create temp files with `mktemp` and remove them with `trap ... EXIT`.

### Safety

- **A command that changes real state goes through a `run` wrapper** that honours `--dry-run`. Reads run directly, so a dry run still shows real lookups:

  ```bash
  DRY_RUN=false
  run() {
    echo "    \$ $*"
    if [[ "$DRY_RUN" == "false" ]]; then
      "$@"
    fi
  }
  ```

- **Make scripts safe to re-run.** Check whether something exists before creating it, so a re-run after a partial failure finishes the job.
- **When a script loops over files, hosts or resources, fail if the list is empty.** A check that passes over zero items is broken, not clean. A validation script once depended on an uninstalled tool, looped over no files, and printed "All checks passed" for weeks.
- **Don't pass secrets as command-line arguments.** They show in `ps` and in `run`'s echo. Use environment variables or `0600` files, and don't `set -x` in a script that handles secrets.

### Style

- Clean under `shellcheck` with the repo's `.shellcheckrc`. A `# shellcheck disable=SCxxxx` gives its reason on the same line.
- Formatted by `shfmt`, which reads its settings from `.editorconfig`.
- Quote every expansion and pass arguments on as `"$@"`.
- Build argument lists in arrays, use `[[ ]]` and `$(...)`, and declare function variables `local`.

### Where scripts run

- **Scripts run only in the toolkit container**, on bash 5.2 with GNU coreutils, so bash 4+ features and GNU flags are fine.
- **Don't write scripts for the host.** It has bash 3.2, BSD tools, and none of the tools scripts call.
  - **There are two exceptions**, which can't run inside the container:
    - `.devcontainer/in-container.sh`, because it starts the container;
    - Claude Code hooks in `.claude/hooks/`, because Claude Code runs on the host and the hooks read its session transcripts there (DEC-8).
  - Keep them bash 3.2-compatible (no associative arrays, `mapfile` or `${var,,}`), and check them with `/bin/bash -n` on the host as well as the linters. A hook may use only what macOS ships, such as `/usr/bin/jq`, and fails open when a tool is missing.
- **Run them** with `docker compose run --rm -T toolkit scripts/<name>.sh`.

## Designs and Decisions

Rationale has two homes, split by subject. Point code comments and runbooks at the requirement or the decision rather than restating it.

- **Designs** in `designs/` hold what this repo builds in environments: one folder per capability, with a D1 that sets the approach and a D2 the code is built from.
  - [designs/how-we-design.md](designs/how-we-design.md) is the process, and [designs/AGENTS.md](designs/AGENTS.md) has the rules for writing or amending a design. Read both before touching a design.
  - In Claude Code, the `write-design` and `amend-design` skills follow that process. A hook blocks an edit to a `d1-*.md` or `d2-*.md` in `designs/` until the agent making it has read `designs/how-we-design.md` (DEC-8).
  - Any teammate other than the author approves a D1 or a D2, and merging approves it. Designs stop at D2: never write a D3.
  - Before building, check that the work's Jira ticket links an approved D2. If the ticket or the design is missing, say so rather than building.
  - A PR that changes behaviour a D2 states changes the D2 in the same PR.
- **The decision log**, `docs/decisions.md`, holds how this repo and its toolchain work: the container, the workflow, the safety rules. Each entry is DEC-n, with its date, context, the decision and its consequences.
- **Procedures** go in `docs/runbooks/<topic>.md`.
