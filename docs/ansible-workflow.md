# Example workflow: from a design to an Ansible playbook

This example follows a new capability from its first design to a merged playbook that sets up time sync on every host. [AGENTS.md](../AGENTS.md) has the rules for each step, and each table names the [skill](skills.md) that does the step.

The names are examples, not real ones:

| Name | What it is |
|---|---|
| `KEY-100` | The Jira epic for the `host-baseline` capability |
| `KEY-101` | The ticket to write the D1 |
| `KEY-102` | The ticket to write the D2 |
| `KEY-123` | The ticket to build the time sync playbook |
| `dev` | The environment |

## Ansible terms

| Term | What it is | Where it is in this repo |
|---|---|---|
| Inventory | The hosts in one environment that Ansible can connect to, sorted into groups | `ansible/inventories/<env>/hosts.yml` |
| Group | A named set of hosts in an inventory, such as `web`. The group `all` contains every host | `hosts.yml` |
| Group and host variables | Values for one environment, set for a group or for one host | `inventories/<env>/group_vars/` and `host_vars/` |
| Module | One kind of action on a host, such as installing a package (`ansible.builtin.package`) | ansible-core, or a collection |
| Collection | A package of modules and roles from Ansible Galaxy, pinned to an exact version | `ansible/requirements.yml` |
| Task | One named call to a module | A role's `tasks/main.yml` |
| Handler | A task that runs only when another task changed something, such as a restart after a config file changes | A role's `handlers/main.yml` |
| Template | A config file with variables in it, which Ansible fills in and writes to the host | A role's `templates/` |
| Role | The tasks, handlers, templates and default values for one job, such as time sync. Several playbooks can use one role | `ansible/roles/<role>/` |
| Play | A group of hosts, and the roles to run on them | Inside a playbook |
| Playbook | A YAML file with one or more plays. A playbook is what you run | `ansible/playbooks/<name>.yml` |
| Check mode | Ansible connects to the hosts and reports what it would change, without changing anything | The `--check --diff` flags |
| Idempotent | A second run changes nothing, and reports `changed=0` | A rule for every playbook, in [AGENTS.md](../AGENTS.md#idempotency-and-check-mode) |

**A runbook isn't an Ansible term.** In this repo, a runbook is a written procedure for a person, such as how to restore a backup, in `docs/runbooks/<topic>.md`. A playbook is code that Ansible runs. A capability's D2 says which runbooks it needs.

## The blocks of work

The work comes in three blocks. Each block has its own ticket, worktree, branch and PR, and its PR merges before the next block starts:

```mermaid
flowchart LR
    A["Block 1: the D1<br>KEY-101"] -->|merged| B["Block 2: the D2<br>KEY-102"]
    B -->|merged| C["Block 3: the playbook<br>KEY-123"]
```

- **The D1 merges before the D2 starts.** `write-design` reads the D1 from `origin/main`, and stops if it isn't there.
- **The D2 merges before the playbook starts.** `start-work` checks that the build ticket's design URL points at an approved D2.
- **A teammate reviews each PR.** [Review a teammate's PR](#review-a-teammates-pr) covers the reviewer's side.
- **One session can do a whole block.** `start-work` switches the session into the new worktree. A block can wait days for a review, so say "create a handoff" before you stop. The `handoff` skill writes `plans/handoff-<key>.md`, such as `plans/handoff-key-101.md`, for the next session to read.

## Block 1: the D1

| Step | What you do or ask Claude | Skill |
|---|---|---|
| 1. Create the tickets | In Jira, create the epic `KEY-100` and the ticket `KEY-101` under it | None. You create Jira items yourself |
| 2. Create a worktree and a branch | "start work on KEY-101" | `start-work` |
| 3. Draft the D1 | "write a D1 for host baseline" | `write-design` |
| 4. Read and change the draft | Edit the file yourself, or ask Claude for changes | None |
| 5. Commit and push | "commit and push" | `commit-push` |
| 6. Open the PR | "open a PR" | `open-pr` |
| 7. Get it approved | A teammate approves the PR, and then it merges | `approve-pr`, run by the teammate |
| 8. Point the epic at the D1 | In Jira, set `KEY-100`'s design URL to the D1 on `main` | None |
| 9. Clean up | "clean up the worktree for KEY-101" | `finish-work` |

**Step 2:** `KEY-101` writes a design, which changes only this repo's documents, so it needs no design URL. `start-work` creates the worktree `../lw-patch-demo-key-101-host-baseline-d1` on the branch `feature/KEY-101/host-baseline-d1`, from `origin/main`, and switches the session into it.

**Step 3:** `write-design` asks you, in one message, for the capability's folder name, the epic's key and what you already know. Then it writes `designs/host-baseline/d1-host-baseline.md` in the worktree and adds the capability's row to the [Design Index](../designs/README.md). It counts the words, has a fresh subagent review the draft, and runs the Markdown checks. It doesn't commit anything.

**Step 4:** Claude commits nothing until you say "commit and push", so change the draft as much as you need.

**Steps 5 and 6:** the commit subject and the PR title start with the key from the branch name, such as `[KEY-101] Add the host-baseline D1`.

**Step 7:** merging approves the D1, as [How We Design](../designs/how-we-design.md#approval) describes. The file already says `Status: Approved` in the PR, because `write-design` writes every new design that way.

**Step 8:** the design URL is the file on `main`, such as `https://github.com/lightworks-internal/lw-patch-demo/blob/main/designs/host-baseline/d1-host-baseline.md`.

## Block 2: the D2

| Step | What you do or ask Claude | Skill |
|---|---|---|
| 1. Create the ticket | In Jira, create `KEY-102` under the epic | None |
| 2. Create a worktree and a branch | "start work on KEY-102" | `start-work` |
| 3. Draft the D2 | "write the D2 for host baseline" | `write-design` |
| 4. Read and change the draft | Edit the file yourself, or ask Claude for changes | None |
| 5. Commit and push | "commit and push" | `commit-push` |
| 6. Open the PR | "open a PR" | `open-pr` |
| 7. Get it approved | A teammate approves the PR, and then it merges | `approve-pr`, run by the teammate |
| 8. Point the epic at the D2 | In Jira, change `KEY-100`'s design URL to the D2 on `main` | None |
| 9. Clean up | "clean up the worktree for KEY-102" | `finish-work` |

The steps work as in Block 1, with two differences:

- **Start only after the D1 merges.** The new branch is cut from `origin/main`, so it has the approved D1, and the D2 reuses the D1's scenario.
- **The D2 is the contract that Block 3 builds from.** It contains the requirements, the settings for each environment, and the runbooks the capability needs.

## Block 3: the playbook

| Step | What you do or ask Claude | Skill |
|---|---|---|
| 1. Create the ticket | In Jira, create `KEY-123` under the epic, with its design URL set to the D2 on `main` | None |
| 2. Create a worktree and a branch | "start work on KEY-123" | `start-work` |
| 3. Write the role, the playbook and the inventory | "build the time sync role and playbook from the host-baseline D2" | None. Claude follows [AGENTS.md "Ansible"](../AGENTS.md#ansible) |
| 4. Run the checks | "run the Ansible checks" | None. Claude follows [AGENTS.md "Checking Your Work"](../AGENTS.md#checking-your-work) |
| 5. Write a runbook, if the D2 asks for one | "write the runbook for time sync" | `plain-english` |
| 6. Update the D2, if the code changes what it says | "the code changed, update the D2 for host baseline" | `amend-design` |
| 7. Commit and push | "commit and push" | `commit-push` |
| 8. Open the PR | "open a PR" | `open-pr` |
| 9. Get it reviewed | A teammate reviews and approves the PR, and then it merges | `post-pr-findings` or `approve-pr`, run by the teammate |
| 10. Clean up | "clean up the worktree for KEY-123" | `finish-work` |

### 2. Start the work

"start work on KEY-123" reads the ticket and checks that its design URL points at an approved D2. If it doesn't, the skill stops and says so. It then creates the worktree `../lw-patch-demo-key-123-configure-time-sync`, on the branch `feature/KEY-123/configure-time-sync`, from `origin/main`, and switches the session into it.

- If the session can't switch, because it started in another worktree, start a new session in the new one: `cd ../lw-patch-demo-key-123-configure-time-sync && claude`.
- A new worktree has no `.env`. If the playbook needs secrets, copy `.env` from the main checkout yourself.

### 3. Write the code

For this example, Claude adds these files:

```text
ansible/
  inventories/dev/hosts.yml           # the hosts, in groups
  inventories/dev/group_vars/all.yml  # dev's values, such as its time servers
  roles/time_sync/
    defaults/main.yml                 # default values, each named time_sync_*
    meta/argument_specs.yml           # the role's inputs, which Ansible checks
    tasks/main.yml                    # install chrony, write its config, start it
    handlers/main.yml                 # restart chrony when its config changes
    templates/chrony.conf.j2          # the config file
  playbooks/time-sync.yml             # one play: every host runs time_sync
```

- ansible-lint accepts a role name only in lowercase letters, digits and underscores, so the role is `time_sync`.
- A new collection gets an exact version in `ansible/requirements.yml`.
- A new secret is read once from `.env` in `group_vars`, and its key goes in `.env.example` in the same change.

### 4. Check it

Run these from the worktree's root. Each one runs in a throwaway toolkit container, and none of them connects to a host:

```bash
docker compose run --rm -T -w /workspaces/lw-patch-demo/ansible toolkit ansible-lint
docker compose run --rm -T toolkit yamllint .
docker compose run --rm -T -w /workspaces/lw-patch-demo/ansible toolkit \
  ansible-playbook --syntax-check -i inventories/dev playbooks/time-sync.yml
docker compose run --rm -T -w /workspaces/lw-patch-demo/ansible toolkit \
  ansible-playbook --list-hosts --list-tasks -i inventories/dev playbooks/time-sync.yml
```

The last command lists the hosts the playbook would reach, and the tasks it would run on them.

If you can reach the environment's hosts over SSH, run the playbook in check mode. It shows what the playbook would change on each host, and changes nothing:

```bash
docker compose run --rm -T -w /workspaces/lw-patch-demo/ansible toolkit \
  ansible-playbook --check --diff -i inventories/dev playbooks/time-sync.yml
```

- **First, look for tasks marked `check_mode: false`.** They run for real even in check mode, so each one must only read.
- **A host whose key isn't in your Mac's `~/.ssh/known_hosts` fails** with `Host key verification failed`. Connect to it once from your Mac, and check its fingerprint.
- **Never run a playbook against a real environment without `--check`.** Only the pipeline makes real changes.

### 6. Keep the D2 true

A PR that changes behaviour the D2 states also changes the D2, in the same PR. `amend-design` makes the change and keeps every requirement ID the same.

### 10. After the merge

The pipeline will run the playbook against each environment after the merge. It doesn't exist yet, so for now a merge changes no environment.

"clean up the worktree for KEY-123" starts `finish-work`, which checks on GitHub that the PR merged. It warns you before deleting anything in the worktree's gitignored `plans/` folder, such as a handoff. It then removes the worktree and the branch, locally and on GitHub, and updates the main checkout.

## Review a teammate's PR

The reviewer is any teammate other than the author.

| Step | What you do or ask Claude | Skill |
|---|---|---|
| 1. Review a design PR | Read the design, and check what [How We Design](../designs/how-we-design.md#stages) says the approver checks | None |
| 1. Review a code PR | Open the ticket's design URL, then `/code-review <PR number>`, and check the change against the D2 | Claude Code's built-in `/code-review` |
| 2. Post what you found | "post the findings" | `post-pr-findings` |
| 3. Approve | "approve the PR", once nothing blocks the merge | `approve-pr` |

To fix a finding, the author changes the file in the block's worktree and asks Claude to "push the fix to the PR".
