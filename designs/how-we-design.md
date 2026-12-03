# How We Design

This page sets out how a capability in this repository is designed, reviewed and approved before anyone builds it. The writing rules for agents are in [AGENTS.md](./AGENTS.md), and the templates are in [templates](./templates/d1.md).

## Principles

| Principle | What it means |
|---|---|
| Decide before building | The shape of a capability is approved before Terraform or Ansible builds it. Changing a network, an identity model or the data kept is cheap on paper and expensive in an environment |
| Right-sized documents | A capability has two documents: a short D1 a person approves, and a D2 that the code is built from. Each has a target size and a cap |
| The approver's attention is the budget | A D2 puts everything a person must judge in its Design part. The rest is for the builder and the reviewer |
| Plain language | Each sentence carries one idea in everyday words, for a reader who knows the repository but not this capability |
| One home for each fact | A statement lives in the D2 if the code could contradict it, in the D1 or the PR if a person needs it only to approve, and in Jira if it is work still to do |
| Secure by default | Least privilege, encryption on every hop and nothing public are the starting point. A design that departs from one says so, as a choice the approver judges |

## What a capability is

A **capability** is one thing the infrastructure provides, such as the network, the delivery pipeline, remote access to hosts, secrets, or backups. It usually spans several Terraform modules and Ansible roles, and sometimes several layers. Each capability has one folder in `designs/`, holding its D1 and its D2.

## Stages

```mermaid
flowchart LR
    A[Jira epic] --> B[D1 Proposal]
    B -->|a teammate approves| C[D2 Design]
    C -->|a teammate approves| D[Jira tickets carry the design URL]
    D --> E[Pull requests]
    E -->|the pipeline applies| F[Environments]
```

| | D1 - Proposal | D2 - Design |
|---|---|---|
| Purpose | The capability's shape, shown through one scenario, and the key decisions that fix it | The contract the code is built from and checked against. Its Design part holds every choice the approver must judge, and its Specification holds every other rule |
| Who reads it | The approver, the team, and the agent that drafts the D2 | The approver reads the Design part. The engineer or agent who builds it reads both parts |
| The approver checks | The approach is sound and fits the rest of the infrastructure, and every choice that needs judging is a key decision that names the option turned down | Every choice in the Design part and what it turned down, each accepted gap and target, that the Design part carries out the D1, that the examples hold, and that the security model holds |
| Size | About 1,500 words. Cap 2,000 | About 5,000 words, 2,000 of them in the Design part. Cap 10,000, and 3,500 for the Design part |
| Template | [d1.md](./templates/d1.md) | [d2.md](./templates/d2.md) |

**Designs stop at D2.** A D2 is deep enough to build from. The work breakdown lives in Jira tickets, and the step-by-step detail lives in the pull requests and in runbooks under `docs/runbooks/`.

**A D1 merges on its own first.** The team talks the approach through while the D1 is written, and the D1 merges before any D2 or code, so nobody builds on an approach that is later turned down. A D2 merges before the pull requests that build it, because their tickets need its URL.

## Approval

Merging a design into `main` approves it. A design is drafted and reviewed in its pull request, and any teammate other than the author may approve a D1 or a D2. An amendment to a merged design goes through the same review.

A design's Status is one of:

| Status | Meaning |
|---|---|
| `Approved` | Merged with a teammate's approval. A new design is written as `Approved` in the pull request that proposes it |
| `Superseded` | Replaced by another design, which the Status cell links: `Superseded by [D2 - Network](../network/d2-network.md)` |
| `Abandoned` | No longer being pursued. It stays in the repository so its reasoning can be found |

## Jira and the design URL

Jira is where the design is enforced. Every ticket that changes what runs in an environment has its **design URL** set: the link to the approved design it carries out, on `main`.

- The URL points at the file on `main`, such as `https://github.com/lightworks-internal/lw-patch-demo/blob/main/designs/network/d2-network.md`, so it follows the design through later amendments.
- A capability's epic links its D1 until the D2 merges, then its D2. Each ticket under the epic that builds or changes the capability links the D2.
- **A ticket is not ready** until its design URL points at a design that is merged and `Approved`, and until every Pending requirement the ticket depends on is answered.
- **A pull request names its ticket** in its title, such as `[KEY-123] Add the private subnets`. The reviewer opens the ticket's design URL and checks the change against it.
- A ticket that changes only this repository's tooling, checks or documents needs no design URL. It cites the [decision log](../docs/decisions.md) entry it relies on, when one does.
- A Bug links the design whose requirement the code misses.

## What goes where

A statement belongs in the D2 if the code could contradict it. It is then a **requirement**, with an ID, a keyword and one line of reason. Anything a person needs only to approve the design goes in the D1 or in the pull request. The D1 states the same ground once, in plain language, as its Scope, and each D2 requirement names the scope item it delivers.

| What | Where |
|---|---|
| What this repository builds in an environment, and the choices that shape it | `designs/` |
| How this repository and its toolchain work: the container, the workflow, the safety rules | [docs/decisions.md](../docs/decisions.md) |
| Step-by-step procedures, such as a restore or a credential rotation | `docs/runbooks/` |
| Work still to do | Jira |
| The analysis behind a choice, and the long option comparison | The pull request that proposes it |

## Abstraction levels

### D1

The D1 fixes the capability's approach and shape. Its reader should learn what the capability does and how it is shaped, not how it is wired. Apply that test to the whole body, and watch the Approach, Key Decisions and Related Designs sections in particular, which drift toward D2 depth most often.

**Keep out of the D1:**

| Avoid | Why |
|---|---|
| Resource types and provider API names (`aws_vpc`, `google_compute_firewall`) | The concept survives a change of resource. Say what the resource does |
| Module, role, variable and output names | Implementation surface, which the D2 and the code own |
| Address ranges, instance sizes, port numbers and other numbers outside the Scenario | The D2 commits to numbers, in its Targets and Settings. The Scenario may use numbers to illustrate |
| Tool flags and configuration keys | Describe the property they express |
| A list of every resource the capability creates | The reader needs the shape, not the inventory |

**Keep in:**

- What the capability does and why it is needed.
- One scenario with named actors that shows each scope item in use.
- The structure: which environments get what, what is shared and what is separate, and where the trust boundaries are.
- The choice of provider, managed service or product, where the approach rests on it. That choice is a key decision, with the option turned down.
- The themes of changes elsewhere, such as "the network opens one path to the pipeline's runners".

### D2

The D2's readers are the approver and the engineer or agent who builds it. It pins the shape of the system so the builder has no architectural question left to settle.

**The Design part**, which the approver reads, in reading order: the capability's parts, with a diagram. The terms it borrows from other designs. The core rule, and a worked example that every examples table reuses. The lifecycle: what can change in place, what is replaced, what needs a destroy and recreate, and what must survive each. A map of how the parts fit together, across layers. The main flows, each with a diagram and examples. Who and what may reach what. The threats, with each gap the design accepts. The settings that differ by environment. The targets, the numbers the capability commits to.

**The Specification** holds every other rule: what each component does, the rules the capability always keeps, each flow's other rules, the interfaces, the rest of the security model, operations, and the dependencies.

**Interfaces** in infrastructure are whatever other code or people rely on:

- outputs another layer reads through remote state;
- inventory groups and variables another role reads;
- network endpoints others connect to, with their protocol and port;
- identities and credentials another system trusts or uses;
- anything outside this repository that connects to the capability, or that it connects to.

**Keep out of the D2:**

| Avoid | Why |
|---|---|
| HCL, YAML and shell snippets | The code and its pull request hold them |
| File paths and module or role directory names | The code decides the layout, and the pull request names the files |
| Resource addresses, and variable names that are not an interface | The code owns them. An output or variable another layer reads is an interface, and stays |
| Version pins | The lock files and the toolkit image pin versions |
| Plan output, apply steps and state migrations such as `moved {}` blocks | The pull request sequences them, and the pipeline runs them |
| Procedures | A runbook holds them. The D2 says which runbook must exist |
| Delivery phases, milestones and risk registers | Jira tracks them. Threats belong in the D2's Threats section |
| Long option comparisons | The pull request holds the analysis. The D2 keeps the requirement, one line of reason and one line on the option turned down |
| A Summary, and anything about the document itself | The D1's Summary is the capability's summary |

If you are writing a code block or pasting a file path in a D2, you have crossed into implementation, which belongs in the code and its pull request.

## Requirements

**Requirements** are the D2's numbered statements: FR-n for what the capability does, NFR-n for targets, settings and operations, and SR-n for security. A sentence is a requirement when you would file a Bug if the code did otherwise. Everything else explains, shows or draws its requirements.

Each requirement is one statement that a check or a reviewer could test as written. It starts with who or what acts, states one condition and one behaviour, and carries one keyword, with the meanings of [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119) and [RFC 8174](https://www.rfc-editor.org/rfc/rfc8174), in capitals only:

| Keyword | Meaning |
|---|---|
| MUST | Absolute. Code that breaks it is a defect |
| SHOULD | Required unless there is a valid reason in a particular case, understood and recorded |
| MAY | Truly optional |

A statement that a Bug report could name only half of is two requirements, and the second takes a letter suffix beside the first (FR-10a). A second requirement hides most often behind "and", "with" or "while" after the keyword.

**Fields.** Each requirement carries its fields as nested bullets:

| Field | When | What it says |
|---|---|---|
| Reason | Always, except on a Pending requirement | What goes wrong without the rule, or who relies on it. It never restates the statement |
| Covers | On every FR, and on an SR or NFR when a scope item applies | The D1 scope items it delivers, by their `S-n` IDs |
| Turned down | On every requirement in the Design part, apart from a Pending one and a row of the Settings or Targets table | An option a competent engineer might have taken, and why not |
| Cost | Only where a choice has a cost | What the choice gives up, or the assumption it rests on |
| From | On a Specification rule that carries out a key decision or a Design-part requirement | The key decision or requirement it carries out, by its ID |
| Checked by | Only when no automated check can test it as written | What checks it instead, such as a restore drill or a review |
| Waits on | Only on a Pending requirement | The Jira ticket or pull request that gets the answer |

```markdown
- **SR-3**: Every hop between the load balancer and the hosts MUST use TLS.
  - Reason: traffic inside the private network still crosses shared infrastructure.
  - Turned down: TLS only at the load balancer, which leaves the inner hop readable by anything on the subnet.
  - Covers: S-2
```

**Three forms.** A bullet, as above. A table row: a table whose header has an ID column and a Reason column holds one requirement per row, such as the Settings table. A body table: one requirement whose body is a table, such as a list of allowed network paths, where a Bug names the row.

### Where a requirement sits

A requirement is a **choice** when a competent engineer could reasonably have done otherwise. A choice the approver must judge sits in the Design part with a Turned down line, beside the part of the model or the flow it shapes. A choice needs judging when it meets any of these tests:

| Test | A choice meets it when it |
|---|---|
| The core rule | Sets the core rule, or an exception to it |
| A shape that is hard to undo | Fixes the topology, the address plan, the account or project structure, which layer owns a resource, or a name other resources are keyed on. Changing it later means a destroy and recreate, or a state migration |
| Trust | Decides who or what may reach or change what: a network path, an identity's permissions, how a credential is issued or verified, or a way around a control |
| A protection left open | Accepts a threat, lets a control fail open, leaves a hop in plaintext, exposes an endpoint publicly, or skips a check in some case |
| Data kept | Decides what data, state, logs or backups are kept, for how long, and what a destroy loses beyond recovery |
| A number | Commits to a number: availability, recovery time or point, capacity, a size, a limit, a retention period, a cost ceiling |
| Outside the capability | Binds another design, another layer, or a system outside this repository to build to it |
| A cost | Gives up something an operator or user will notice, such as money, downtime during a change or a manual step, or rests on an assumption that could prove wrong |

Most rules meet none of the tests. Any other choice is a **minor choice**: it sits in the Specification, and its Reason names the option not taken.

A rule that carries out a key decision or a Design-part requirement without choosing anything further names it in a From line, and sits in the Specification. So does a **trap**, a rule with no reasonable alternative, such as replacing a host only after its successor passes its health check. Its reason names the trap. An accepted gap sits under Threats, and a number the capability commits to sits in the Targets table. In the Specification, SR-n sit in Security, NFR-n in Operations, and FR-n in the other sections.

### Examples before rules

Every flow has one examples table, built on the worked example:

```markdown
| ID | Given | When | Then | Rules |
|---|---|---|---|---|
| E-1 | Host web-2 fails its health check | The pipeline replaces it | web-3 joins the pool before web-2 is destroyed | FR-4, NFR-2 |
```

Each row has its own ID, numbered across the document, so a check can name the row it plays out. The Rules column names the requirements each row exercises.

### How a requirement is checked

A requirement names its check, or a check names the requirement. In infrastructure, the check is usually one of these:

| Check | Catches |
|---|---|
| A variable's validation, `terraform validate` | A bad input, before a plan |
| `terraform test` | A module that breaks its requirements |
| The plan the pipeline shows for review | An unexpected destroy or replacement |
| A policy check on the plan | A rule every resource must keep, such as encryption or tags |
| `ansible-lint`, `--check --diff`, and a second run that reports `changed=0` | Unsafe tasks, drift, and tasks that are not idempotent |
| An Ansible assertion, or a smoke test after the pipeline applies | Behaviour the plan can't show |

A requirement that none of these can check has a Checked by line, such as a restore drill each quarter, or a review of which component holds a credential.

### Key decisions

A D1 records each choice the approver must judge as a key decision, KD-1, KD-2, in the same format as a requirement but with no keyword: the decision in one sentence, then nested Reason and Turned down bullets, and a Cost bullet when it has one. A sentence anywhere else in the D1 that commits the capability to one option is a key decision too, when it meets one of the tests above.

### IDs and headings never change

An ID is never renumbered or reused, including a D1's `S-n` and KD-n and a D2's `E-n`. A new item takes the next number, or a letter suffix (FR-9a) to sit beside the item it belongs with. Numbering runs across the whole document, so a requirement keeps its ID when it moves. A heading another design links to is never renamed, unless the same pull request repoints every link into it.

## Implementation choices

The D2 holds the implementation choices a person must judge before someone builds them, in a form that survives a refactor. State what must hold, name the trap in the reason, and leave the mechanism to the code.

| Kind | Examples | Where it goes |
|---|---|---|
| Expensive to reverse, easy to get wrong, or crossing a boundary | A database's volume survives a host replacement. Two environments never share a credential. The pipeline's identity can't change its own permissions | The D2, as a requirement with the trap in its reason |
| No judgment in it, and free for the code to change | Resource names, module boundaries, how a variable is structured, which Ansible module does a task | The code, and the pull request that changes it |
| The same in every capability | Pinning, tagging, idempotency, `--check` safety, how secrets reach Terraform and Ansible | [AGENTS.md](../AGENTS.md), applied to every pull request |

For example, "A host's data volume MUST survive the host's replacement" holds under any mechanism, and its reason names the trap: a volume created inside the host's resource is destroyed with it. "The volume MUST be a separate resource with `prevent_destroy`" names one mechanism, and goes stale the first time the code does it another way.

## Unknowns

A design has no Open Questions section and no TBD. The design holds what is true or decided, and Jira holds the work still to do. Each thing still unknown has one home:

| Kind of unknown | Where it goes | Who settles it |
|---|---|---|
| An approach question: some plausible answer would falsify a sentence in the D1 | A key decision before the D1 merges, with a Cost line for the assumption it rests on, or a spike ticket that answers it first | The D1's approver |
| Something the D2 must state that the team can decide | A requirement, where the tests above place it. A guess says in its Reason what will confirm it | The D2's approver |
| Something the D2 must state that only input from outside the code can settle, such as a provider's behaviour, a Customer requirement or a benchmark | A Pending requirement in the Design part, with the Jira ticket or pull request it waits on | A teammate, when it is answered |
| Owned by another design | That design decides it. This D2 links its requirement under Dependencies, or holds a Pending requirement that waits on that design's pull request or ticket | That design's approver |
| A detail the D2 will state, raised before the D2 exists | The capability's epic in Jira, until the D2 states it | The D2's approver |
| Anything else | Nothing. The code decides a detail, and a question the design already answers is dropped | Nobody |

**What a D2 must state:** who and what may reach or change what, what a failure does, what data is kept and for how long, what is exposed and to whom, and anything another design, layer or outside system reads.

**A Pending requirement** sits in the section its answer will shape, under the next ID of its kind, so the ID stays when it is answered:

```markdown
- **NFR-6**: Pending: whether backups are kept for 30 days or 90.
  - Waits on: [KEY-42](https://example.atlassian.net/browse/KEY-42), the Customer's retention policy.
```

Try a narrower requirement first, one that lets the work go ahead with nothing left Pending. A D2 merges with Pending requirements only when the rest of it can be built without them. Answering one is a change to the design: under the same ID, the pull request replaces the question with the requirement, its keyword, its Reason and its Turned down line, and removes the Waits on line.

**After the D2 merges**, code that misses a requirement is a Bug, unless the code is right, and then the requirement changes. Designs and code share this repository, so a pull request that changes behaviour a D2 states changes the D2 in the same pull request.

## Plain language

Write for a reader who knows the repository but not this capability.

- One idea per sentence. Aim for about 20 words, and split anything over 35.
- Use the everyday word. Explain a term of art once, in bold, before anything uses it, and use it the same way after.
- Put a contract identifier in backticks beside the plain words, never in their place: "the hosts' inventory group (`web`)".
- A Reason says what goes wrong without the rule, or who relies on it.
- Numbers in a D1 appear only in its Scenario.
- Nothing about the document itself, such as "this document describes" or "this section covers".
- Canadian English, no em dashes, few semicolons, plain numerals, the current state only, and no roadmap timing.

| Avoid | Write |
|---|---|
| Utilize, leverage | Use |
| Spin up, stand up | Create |
| Tear down | Destroy |
| Blast radius | What a failure or a mistake can reach |
| Hardened | Name the controls |
| Robust, seamless | Say what it does |
| Ingress, egress (in prose) | Inbound, outbound |

## Diagrams

Diagrams are Mermaid, which GitHub renders: `flowchart`, `sequenceDiagram`, `stateDiagram-v2`. A D1 has at least 1, in its Scenario. A D2 has at least 3 in its Design part: the capability's parts, how they fit together, and the main flow.

## Size

| Document | Target | Cap |
|---|---|---|
| D1 | About 1,500 words, a 10-minute read | 2,000 words |
| D2 | About 5,000 words | 10,000 words |
| D2 Design part | About 2,000 words, a 15-minute read | 3,500 words |

Size counts prose and tables, and skips code blocks, diagrams and comments. A D2's examples tables and its terms table have their own allowance of 1,500 words. When a design reaches its cap:

1. Move out anything another design owns, and state only this capability's use of it.
2. Split along a real capability line (see [Base and extension designs](#base-and-extension-designs)).
3. Or give the approver, in the pull request, the reason it needs the length.

Writing tersely to fit is a defect: dropped articles and verbs, undefined abbreviations, and tables of fragments. An agent treats the cap as a hard limit, and only a person decides to go over.

## Base and extension designs

A part of a capability gets its own design only along a real line: it works and ships without the rest, and either more than one capability uses it or it changes on its own timeline. A capability is never split just to fit a word count.

- A mechanism that two designs describe belongs in the one design that owns it, and the others state only their use of it.
- An extension's D1 names the designs it builds on in its Extends row. A base never lists its extensions.
- Every extension has its own D1 and D2. Folders stay flat.

## Links between designs

A link into another design points at a section and names the requirement it relies on in its text, such as `[Network SR-3](../network/d2-network.md#security)`. A D2's Dependencies table says what the capability relies on from another design. What this capability's own code does is a requirement in its own D2, even where another design owns the idea. A D2 has no Assumptions section: what it needs from another design is a requirement there, or a Pending requirement here.

## Terms and the glossary

A term used by one design is explained where it first appears in that design, in bold. A D2 lists each term it borrows from another design in its Terms from other designs table. A term used substantively by two or more designs goes in the [glossary](./glossary.md), which defines the concept and stops, with no implementation detail.

## Writing the Summary

The D1's Summary is the capability's summary, and the first and sometimes only section a reader reads. The D2 has none.

- Open with one short paragraph: what the capability is, and its core rule, stated directly.
- Follow with 2 to 4 bullets, each a structural decision in plain English with a bold lead-in that reads as a full statement: "**Each environment has its own network, and none can reach another's.**"
- Close with one sentence on the safety posture, such as default-deny, private by default or fail-closed.
- Keep links, resource names and acronyms a first-time reader hasn't seen out of it.

## Naming and location

```text
designs/
├── README.md               # the Design Index
├── how-we-design.md        # this page
├── glossary.md
├── templates/
│   ├── d1.md
│   └── d2.md
└── <capability>/           # one folder per capability, flat
    ├── d1-<capability>.md
    └── d2-<capability>.md
```

Every design keeps its template's `design-template` line, which names the template and its version. A new design declares the current template, and every Document Info row has a value, with no placeholder left.

## Security in design

| Stage | What to cover |
|---|---|
| D1 | Say in the Approach whether the capability holds sensitive data, changes who or what can reach what, or exposes anything beyond the private network |
| D2 | Who and what may reach what, and the threats with what answers each, in the Design part. The rest of the access rules, encryption, secrets handling and audit in the Specification's Security section |

The security defaults in [AGENTS.md](../AGENTS.md) apply to every design: least privilege, encryption at rest and on every hop, and nothing public. A design that departs from one states the departure as a requirement in its Design part. A plaintext hop or a public endpoint is an accepted gap under Threats, with its reason and what closing it would take.
