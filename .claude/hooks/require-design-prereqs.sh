#!/usr/bin/env bash
# Claude Code PreToolUse hook: blocks an Edit, Write or MultiEdit of a design
# (designs/**/d1-*.md or d2-*.md) until the agent making the edit has read
# designs/how-we-design.md with the Read tool in this session.
#
# Why: designs/AGENTS.md makes that read the first step of any design edit, and
# an agent can talk itself out of a rule written only in prose. This hook is the
# backstop. Wired in .claude/settings.json. Rationale: docs/decisions.md DEC-8.
#
# It runs on the host, like Claude Code, because it reads the session transcript
# under ~/.claude. So it must stay bash 3.2-compatible: no associative arrays,
# mapfile or ${var,,}.
#
# Exit 0 lets the call through. Exit 2 blocks it, and Claude Code shows stderr to
# the agent. It fails open, with a warning, when it can't check: no jq, no
# transcript, or a transcript it can't parse.

set -euo pipefail

input="$(cat)"

if ! command -v jq >/dev/null 2>&1; then
  echo "[require-design-prereqs] jq not found; skipping the design prerequisite check." >&2
  exit 0
fi

if ! printf '%s' "$input" | jq -e 'type == "object"' >/dev/null 2>&1; then
  echo "[require-design-prereqs] Couldn't parse the hook input; skipping the design prerequisite check." >&2
  exit 0
fi

field() {
  printf '%s' "$input" | jq -r "$1 // empty"
}

tool_name="$(field '.tool_name')"
file_path="$(field '.tool_input.file_path')"
transcript_path="$(field '.transcript_path')"
agent_id="$(field '.agent_id')"

case "$tool_name" in
  Edit | Write | MultiEdit) ;;
  *) exit 0 ;;
esac

# Only design documents: a d1-*.md or d2-*.md inside a designs/ folder.
case "$file_path" in
  designs/* | */designs/*) ;;
  *) exit 0 ;;
esac
if ! [[ "$(basename "$file_path")" =~ ^d[12]-.+\.md$ ]]; then
  exit 0
fi

# A subagent's input names the parent session's transcript, so read the
# subagent's own, which sits beside it: <session>/subagents/agent-<id>.jsonl.
# A subagent must read how-we-design.md itself.
if [[ -n "$transcript_path" && -n "$agent_id" ]]; then
  transcript_path="${transcript_path%.jsonl}/subagents/agent-${agent_id}.jsonl"
fi

if [[ -z "$transcript_path" || ! -f "$transcript_path" ]]; then
  echo "[require-design-prereqs] No transcript to check; skipping the design prerequisite check." >&2
  exit 0
fi

# Each transcript line is a JSON event. A Read call is a tool_use entry in an
# assistant message's content, with the file in input.file_path. Lines that
# don't parse, such as one still being written, are skipped. The result is
# "read", "not-read", or "unknown" when no tool call is recognizable at all,
# which means the transcript format has changed.
read_check='
  [split("\n")[] | fromjson? | (.message?.content // [])[]? | objects
   | select(.type? == "tool_use")]
  | if length == 0 then "unknown"
    elif any(.[]; .name? == "Read"
             and ((.input?.file_path // "") | test("(^|/)designs/how-we-design\\.md$")))
    then "read"
    else "not-read"
    end
'
result="$(jq -R -s -r "$read_check" "$transcript_path" 2>/dev/null || echo unknown)"
case "$result" in
  read) exit 0 ;;
  not-read) ;;
  *)
    echo "[require-design-prereqs] Couldn't read tool calls from the transcript; skipping the design prerequisite check." >&2
    exit 0
    ;;
esac

cat >&2 <<EOF
[require-design-prereqs] Blocked $tool_name on $file_path.

Before editing a design, read designs/how-we-design.md with the Read tool
(designs/AGENTS.md, step 1). This agent's transcript has no such read. A
subagent must read it itself.

Read designs/how-we-design.md, whole, then retry the edit.
EOF
exit 2
