#!/usr/bin/env bash
# Runs one git or gh command in a throwaway toolkit container, from the main checkout or any linked
# worktree. This is the one script that runs on the host, because it starts the container: it sticks
# to bash 3.2 and macOS tools. It needs Docker Desktop, which provides the SSH agent socket, and gh
# needs the macOS keychain, which holds its token. See docs/decisions.md DEC-6.
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: .devcontainer/in-container.sh git <git arguments...>
       .devcontainer/in-container.sh gh <gh arguments...>

Runs one git or gh command in a throwaway container from the toolkit image, in the current
checkout: the main one or a linked worktree. Git hooks run in the container too.

gh's token comes from the macOS keychain item "lw-patch-demo-gh" and is passed in for that one
command; nothing is stored in the container. The README's "GitHub CLI" section sets it up.

Examples:
  .devcontainer/in-container.sh git status
  .devcontainer/in-container.sh git push -u origin HEAD
  .devcontainer/in-container.sh gh pr create --fill
EOF
}

if [[ $# -eq 0 ]]; then
  usage >&2
  exit 2
fi
case "$1" in
  -h | --help)
    usage
    exit 0
    ;;
  git | gh)
    tool=$1
    shift
    ;;
  *)
    echo "Unknown command: $1 (expected git or gh)" >&2
    usage >&2
    exit 2
    ;;
esac
if [[ "$tool" == git && "${1:-}" == worktree ]]; then
  # The container sees only this checkout, so git there takes every other worktree for deleted.
  echo "Run git worktree commands on the host: the container can't see the other worktrees." >&2
  exit 2
fi

command -v docker >/dev/null || {
  echo "docker is required" >&2
  exit 1
}
command -v git >/dev/null || {
  echo "git is required on the host, to find the checkout" >&2
  exit 1
}

image=lw-patch-demo-toolkit:local
agent_socket=/run/host-services/ssh-auth.sock
known_hosts="$HOME/.ssh/known_hosts"
# Overridable so the plumbing can be tested with a throwaway keychain item.
keychain_service=${GH_TOKEN_KEYCHAIN_SERVICE:-lw-patch-demo-gh}

# Both are absolute host paths. In a linked worktree, the .git file is one line pointing into the main
# checkout's .git by its host path, so both are mounted at their host paths for that pointer to resolve.
work_tree=$(git rev-parse --show-toplevel)
common_dir=$(git rev-parse --path-format=absolute --git-common-dir)
work_dir=$(pwd -P)

# Identity comes from the host's git config through environment variables, so ~/.gitconfig isn't mounted.
name=$(git config user.name) || {
  echo "Set user.name in your git config on the host" >&2
  exit 1
}
email=$(git config user.email) || {
  echo "Set user.email in your git config on the host" >&2
  exit 1
}

if [[ ! -f "$known_hosts" ]]; then
  echo "$known_hosts is missing. Connect once from the host (ssh -T git@github.com) to record the host key." >&2
  exit 1
fi

# Never empty: bash 3.2 treats "${array[@]}" of an empty array as unbound under set -u.
tool_env=(-e GH_NO_UPDATE_NOTIFIER=1)
if [[ "$tool" == gh ]]; then
  command -v security >/dev/null || {
    echo "gh needs the macOS keychain (the security command) for its token" >&2
    exit 1
  }
  # The token goes into this script's environment and reaches docker by name only (-e GH_TOKEN), so it
  # never appears on a command line, in ps or in this script's output. git commands don't get it.
  account=$(id -un)
  if ! GH_TOKEN=$(security find-generic-password -a "$account" -s "$keychain_service" -w 2>/dev/null); then
    echo "No token in the keychain item \"$keychain_service\". The README's \"GitHub CLI\" section sets it up." >&2
    exit 1
  fi
  export GH_TOKEN
  tool_env+=(-e GH_TOKEN)
fi

if ! docker image inspect "$image" >/dev/null 2>&1; then
  echo "Building $image" >&2
  docker compose -f "$work_tree/docker-compose.yml" build toolkit >&2
fi

mounts=(
  -v "$work_tree:$work_tree"
  -v "$agent_socket:$agent_socket"
  -v "$known_hosts:/known_hosts:ro"
)
if [[ "$common_dir" != "$work_tree/.git" ]]; then
  # A linked worktree: commits write objects, refs and this worktree's index here, so it is read-write.
  mounts+=(-v "$common_dir:$common_dir")
fi

tty_flags=(-i)
if [[ -t 0 && -t 1 ]]; then
  tty_flags+=(-t)
fi

# GIT_SSH_COMMAND: an unknown host key fails instead of being trusted on first use, and the keepalives
#   stop the connection dropping while a long pre-push hook runs.
# safe.directory: the bind-mounted files may belong to a user other than the container's.
# gc.worktreePruneExpire=never: the other worktrees aren't mounted, so an automatic gc in the container
#   would otherwise prune their records once they are three months old.
# These apply to gh too, because gh runs git to find the repository and branch.
exec docker run --rm "${tty_flags[@]}" \
  "${mounts[@]}" \
  -w "$work_dir" \
  -e SSH_AUTH_SOCK="$agent_socket" \
  -e GIT_SSH_COMMAND="ssh -o UserKnownHostsFile=/known_hosts -o StrictHostKeyChecking=yes -o ServerAliveInterval=20 -o ServerAliveCountMax=60" \
  -e GIT_AUTHOR_NAME="$name" -e GIT_AUTHOR_EMAIL="$email" \
  -e GIT_COMMITTER_NAME="$name" -e GIT_COMMITTER_EMAIL="$email" \
  -e GIT_CONFIG_COUNT=2 \
  -e GIT_CONFIG_KEY_0=safe.directory -e GIT_CONFIG_VALUE_0='*' \
  -e GIT_CONFIG_KEY_1=gc.worktreePruneExpire -e GIT_CONFIG_VALUE_1=never \
  "${tool_env[@]}" \
  "$image" "$tool" "$@"
