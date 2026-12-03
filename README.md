# lw-patch-demo

A sandbox for learning to build a patching framework from a design, copied from the original repository. It manages no real environment: its only targets are disposable lab virtual machines on your laptop ([DEC-10](docs/decisions.md#dec-10-playbooks-change-the-disposable-lab-inventories-locally)).

Infrastructure as code: Terraform provisions, Ansible configures hosts, and Bash covers glue and one-off operations.

## Toolchain

Every tool runs in the `toolkit` container; the host needs only Docker Desktop and git. Each command gets its own throwaway container, which Docker removes when the command exits, so nothing is left running. Do the [Git setup](#git-setup) first: the container mounts your `~/.gitconfig` and `~/.ssh/known_hosts`, and won't start without them.

```bash
cp .env.example .env                                   # local secrets (gitignored)
docker compose build                                   # build the image (again after a pin changes)
docker compose run --rm toolkit terraform version      # run any tool in a throwaway container
.devcontainer/in-container.sh git push -u origin HEAD  # git or gh in a throwaway container, from any checkout or worktree
```

Or open the folder in VS Code and choose **Reopen in Container**. VS Code keeps that container while the window is open, and stops it when the window closes.

## Git setup

Git talks to GitHub over SSH, with a key held in your Mac's SSH agent. Docker Desktop shares that agent with containers, so your private key never gets copied into one. Set this up once per machine, on the host.

1. **Set your identity** in your global git config. Use your work email.

   ```bash
   git config --global user.name "Your Name"
   git config --global user.email "you@light.works"
   ```

   Set these directly in `~/.gitconfig`, not through an `include` or `includeIf`. The toolkit container mounts `~/.gitconfig` but can't follow an include to a path on your Mac, so git there wouldn't know who you are.

2. **Have an SSH key on your GitHub account.** The account needs access to the `lightworks-internal` organization. To create a key:

   ```bash
   ssh-keygen -t ed25519 -C "you@light.works"
   ```

   Add the `.pub` file's contents under GitHub → **Settings → SSH and GPG keys**. If the organization enforces SAML single sign-on, choose **Configure SSO** next to the key and authorize it.

3. **Load the key into the agent**, and have macOS reload it after a restart:

   ```bash
   ssh-add --apple-use-keychain ~/.ssh/id_ed25519
   ssh-add -l   # the key should be listed
   ```

   In `~/.ssh/config`:

   ```text
   Host github.com
     AddKeysToAgent yes
     UseKeychain yes
     IdentityFile ~/.ssh/id_ed25519
   ```

4. **Trust GitHub's host key.** Connect once, and check that the fingerprint matches one of [GitHub's published fingerprints](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints) before you accept it:

   ```bash
   ssh -T git@github.com   # expect: Hi <your-github-user>! You've successfully authenticated...
   ```

5. **Clone with the SSH URL**, which names the SSH user, so it works without your `~/.ssh/config`:

   ```bash
   git clone git@github.com:lightworks-internal/lw-patch-demo.git
   ```

   Don't use an HTTPS remote. Git in the toolkit container has no credential helper, so it can't authenticate one.

6. **Set up the GitHub CLI's token**, for pull requests, as [GitHub CLI](#github-cli) describes. `gh` runs only in the toolkit image, so there's nothing to install or log in to on the host.

### What reaches the toolkit container

- **It gets:**
  - the SSH agent, through Docker Desktop;
  - a read-only `~/.gitconfig`;
  - a read-only `~/.ssh/known_hosts`. The container can't add to it, so a host whose key isn't recorded fails with `Host key verification failed`. Connect to that host once from your Mac to record its key.
- **It doesn't get:**
  - `~/.ssh/config`. Host aliases, per-host keys and `IdentitiesOnly` don't apply, so ssh offers every key in the agent in turn, and GitHub accepts the first one it recognizes. If you have keys for more than one GitHub account loaded, the container may connect as the wrong account.
  - credential helpers such as `osxkeychain`, so HTTPS remotes can't authenticate.
  - signing programs. If your `~/.gitconfig` turns on commit signing with gpg or an app such as 1Password, commits in the container fail.
- **Git in the toolkit service works in the main checkout only.** In a linked worktree, `.git` points into the main checkout's `.git` by its path on your Mac, which the service doesn't mount.
- **For git anywhere, use `.devcontainer/in-container.sh git …`**, for example `.devcontainer/in-container.sh git push -u origin HEAD`. It runs one command in a throwaway container with the checkout and the main `.git` mounted at their paths on your Mac, so it works in the main checkout and in every worktree.
  - It mounts `known_hosts` and uses the SSH agent, like the toolkit service.
  - It passes your name and email as environment variables instead of mounting `~/.gitconfig`.
  - Run `git worktree` commands on the host: the script refuses them, because the container can't see the other worktrees.

## GitHub CLI

`gh` runs in the toolkit image, through `.devcontainer/in-container.sh gh <arguments>`. Its token stays in your macOS keychain and is passed in for one command at a time, so no token is stored in a container, a Docker volume or `.env`. Set it up once:

1. **Create a fine-grained personal access token** on GitHub: your avatar → **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**.
   - **Resource owner:** `lightworks-internal`
   - **Expiration:** 90 days or less
   - **Repository access:** Only select repositories → `lw-patch-demo`
   - **Repository permissions:** Pull requests: Read and write. Contents: Read-only. GitHub adds Metadata: Read-only itself.

   If the organization requires approval for fine-grained tokens, the token works only once an owner approves it. Until then, gh reports `Could not resolve to a Repository`.

   **If you can't wait for approval,** a classic token works at once: **Tokens (classic) → Generate new token (classic)**, with the `repo` and `read:org` scopes and a short expiry. It reaches every repository your account can, not just this one, so replace it once the fine-grained token is approved, then delete it on GitHub.

2. **Store it in your keychain.** Run this in your own terminal, not through an AI tool, so the token never reaches a transcript. It prompts for the value twice, which keeps it out of your shell history:

   ```bash
   security add-generic-password -a "$USER" -s lw-patch-demo-gh -w
   ```

3. **Check it** from the repository:

   ```bash
   .devcontainer/in-container.sh gh pr list
   ```

When the token expires, or to swap a classic token for the approved fine-grained one, store the new token with the same command plus `-U`, which replaces the old value.

## Guides

- [Claude Code skills](docs/skills.md): the skills that do this repo's routine tasks, such as starting work, committing and opening a PR, and the phrases that start each one.
- [Example workflow: from a design to an Ansible playbook](docs/ansible-workflow.md): a new capability in three blocks of work, the D1, the D2 and the playbook, each from its Jira ticket to the merge. It also covers the reviewer's side, the Ansible terms it uses and the skill that does each step.

## Layout

```text
.claude/         Claude Code settings, hooks and skills
.devcontainer/   toolkit image
ansible/         Ansible config, inventories, playbooks, roles
designs/         D1 and D2 designs, one folder per capability, and the design process
scripts/         Bash
terraform/       modules and environment roots (provisional)
docs/            the decision log, runbooks and guides
```

## Conventions

People and agents follow [AGENTS.md](AGENTS.md). What the repo builds is designed in [designs/](designs/README.md) before it is built, and every Jira ticket that changes an environment links its approved design. How the repo and its toolchain work, and why, is in the [decision log](docs/decisions.md).

No change to a real environment happens locally. Local work is limited to `terraform plan`, `ansible-playbook --check --diff` and scripts with `--dry-run`; real changes go through the pipeline.
