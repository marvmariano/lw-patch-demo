# Designs

Each capability this repository builds is designed before it is built, in two documents: a D1 that sets the approach, and a D2 that the code is built from. Merging a design approves it, and the Jira tickets that build it link it by URL.

- [How We Design](./how-we-design.md): the process, the rules for each document, and who approves.
- [D1 template](./templates/d1.md) and [D2 template](./templates/d2.md).
- [Glossary](./glossary.md): terms used across designs.
- [AGENTS.md](./AGENTS.md): how an agent writes or amends a design.

## Start a design

1. Check the index below for related or duplicate work.
2. Create `designs/<capability>/d1-<capability>.md` from the [D1 template](./templates/d1.md), and add a row below.
3. Open a pull request. A teammate other than the author approves it, and the merge sets the design to `Approved`.
4. Set the capability's Jira epic's design URL to the merged D1.
5. Write the D2 the same way, then link it from the epic and every ticket that builds the capability.

## Index

<!--
One row per capability, in alphabetical order. Link each document that exists with its Status, and write None for one that doesn't exist yet. Change a row only when a document, its link or its Status changes.
-->

| Capability | D1 - Proposal | D2 - Design |
|---|---|---|
| Host baseline | [D1 - Host Baseline](./pm-host-baseline/d1-pm-host-baseline.md): Approved | [D2 - Host Baseline](./pm-host-baseline/d2-pm-host-baseline.md): Approved |
| Web pool patching | [D1 - Web Pool Patching](./web-pool-patching/d1-web-pool-patching.md): Approved | None |
