---
name: skill-triggers
description: Print the trigger phrases of this repo's skills as a table, and list each phrase that two of them share.
disable-model-invocation: true
---

# Trigger phrases of this repo's skills

!`docker compose run --rm -T toolkit python3 .claude/skills/skill-triggers/scripts/list_triggers.py`

Show the output above to the user as it is. If the second table lists any phrase, add one sentence for each row that says which skill should keep the phrase and how to change the other skill's `when_to_use`.
