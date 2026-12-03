---
name: plain-english
description: Write or rewrite text so a reader understands it on one read, in plain, concise English with no jargon, filler, vague wording or figurative phrasing. Includes a checker script that flags wordy phrases, passive voice, long sentences and undefined acronyms.
when_to_use: Use when writing text other people will read, such as a doc, runbook, design, decision log entry, Jira description, review comment or chat message. Also use it when the user says "rewrite this", "tighten this", "simplify this", "plain-English this" or "this is unclear". For PR titles and descriptions use open-pr, and for review comments on a teammate's PR use approve-pr or post-pr-findings, because they apply these rules. Not for changing what the text says.
argument-hint: "[file, or the text to rewrite]"
---

# Plain English

Write for a smart reader from another team who reads the text once, quickly, and may not have English as a first language. They should understand every sentence on the first read, without knowing the project's private vocabulary. If a sentence needs a second read, rewrite it.

## The rules

1. **Lead with the point.** Put the outcome or the answer in the first sentence. Background comes after, and only if the reader needs it.
2. **One idea per sentence.** Aim for under 20 words. Split anything over 30.
3. **Name who does what, in the active voice.** Write "The load balancer refuses the request", not `The request is refused`. Use the passive only when the actor doesn't matter.
4. **Be concrete.** Give numbers, names, conditions and an example. Replace a vague claim with what happens.
5. **Use plain words.** Pick the everyday word for the meaning: "use" not `utilise`, "start" not `initiate`, "about" not `with regard to`, "can" not `is able to`.
6. **Use literal verbs.** Code and systems don't think or decide. Write "contains", "includes", "returns", "stores", "runs", "accepts" or "refuses", not `carries`, `holds`, `answers`, `sits`, `lands`, `knows` or `wants`.
7. **Write full sentences.** Every sentence needs a verb. Keep "that", "when", "if" and the articles. Don't compress text into noun stubs to save space.
8. **No jargon.** Spell out each acronym the first time, as "Key Management Service (KMS)". Explain a specialist term in a few plain words, or use the plain description instead. Terms every reader on the project uses daily, such as PR, CI, SSH, TLS and D2, need no definition.
9. **Use one name for each thing.** Once you call something "the toolkit container", don't switch to "the dev box" for variety.
10. **Cut what doesn't help.** Delete filler, hedges, restatements and throat-clearing. Every sentence must tell the reader something new.
11. **Describe the current state.** A document says how the system works now. Leave out how it came to be (`previously`, `we changed`, `after review`) unless the text is about a change.
12. **Keep punctuation simple.** Don't use em dashes, or semicolons to join sentences. Write "for example" and "that is" instead of the Latin abbreviations. Avoid `and/or` and `file(s)`.
13. **Format only to help.** Use headings, bullets and tables when they make the text easier to scan. Bullets are full sentences. Use a table only for data that has rows and columns.

## Words and phrases to replace

| Instead of | Write |
|---|---|
| `in order to`, `for the purpose of` | to |
| `is able to`, `has the ability to` | can |
| `prior to`, `subsequent to` | before, after |
| `with regard to`, `in terms of` | about, for, or rephrase |
| `due to the fact that` | because |
| `it is worth noting that`, `note that` | delete it and state the point |
| `simply`, `just`, `basically`, `obviously` | delete |
| `very`, `really`, `quite`, `significantly` | delete, or give the number |
| `robust`, `seamless`, `leverage`, `comprehensive`, `enhance` | say what it does |
| `various`, `some changes`, `cleanup`, `etc.`, `as needed`, `properly` | name the items, the condition or the result |
| `improves handling of X` | say what happens to X now |
| `touch base`, `circle back`, `deep dive`, `going forward` | the plain meaning, or delete |
| `the config lives in`, `the token carries`, `the check answers 400` | the config is in, the token contains, the check returns 400 |

## Examples

| Before | After |
|---|---|
| `In order to improve robustness, the playbook now leverages a retry mechanism for various transient failures.` | `The playbook retries a failed package download up to 3 times, 10 seconds apart.` |
| `Old key revoked post-rotation; kept otherwise.` | `Terraform revokes the old key once every host uses the new one. Until then, both keys work.` |
| `The check is not this role's to report.` | `This role skips the firewall check, because the network role runs it.` |
| `Note that the word counter basically just warns.` | `The word counter reports a design's size and never fails.` |

## How to work

1. **Know the reader and the goal.** Decide who reads the text and what they must know or do after reading it. Cut anything that doesn't serve that.
2. **Keep the meaning.** Don't change facts, numbers, names, commands, code, identifiers or quoted text. If the original is wrong or unclear about a fact, ask or flag it rather than guess.
3. **Run the checker** in a throwaway toolkit container, from the root of the checkout:

   ```bash
   docker compose run --rm -T toolkit python3 .claude/skills/plain-english/scripts/check_prose.py <file>...
   ```

   The container mounts only the checkout. Pass a file from anywhere else, such as the scratchpad, on standard input: `... check_prose.py < <file>`.

   It flags wordy phrases, minimizers, sales and business words, vague words, figurative verbs, passive voice, undefined acronyms, dashes, semicolons and sentences over 30 words. Add acronyms the readers know with `--known ABC,DEF`. Each finding is a suggestion: fix it, or keep the text when the flagged word is the plain, literal one, such as "a lock held for the transaction".
4. **Reread it as the reader.** Read each sentence on its own. Rewrite any sentence you had to read twice, or that only makes sense if you know the code.
5. **Report briefly.** When rewriting someone's text, apply the changes and list the few that change meaning or emphasis, so they can check them.

## Where other rules apply as well

- PR titles and descriptions also follow the open-pr skill, and commit messages the commit-push skill.
- Designs also follow `designs/how-we-design.md`, `designs/AGENTS.md` and the templates in `designs/templates/`.
- Decision log entries also follow the format at the top of `docs/decisions.md`.
