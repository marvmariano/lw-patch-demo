# D2 - Host Baseline

<!-- design-template: d2 v1. Keep this line. -->

## Document Info

| | |
|---|---|
| **Author** | Senior Engineer |
| **Status** | Approved |
| **D1** | [D1 - Host Baseline](./d1-pm-host-baseline.md) |

## Design

### The host baseline and its parts

The host baseline gives every host in an environment the same starting setup. Only dev exists. Each environment gets its own copy of every part, and environments share nothing.

- A **host** is one virtual machine (VM) in the environment's AWS account, in the account's default network, with a public address. It runs Ubuntu's current long-term support (LTS) release, from the image that Canonical, Ubuntu's publisher, makes for AWS. Its disk is encrypted. Each host has a short name, such as `web-1`.
- Each host proves who it is with its SSH **host key**. AWS reports the key's **fingerprint** in its record of the VM's start-up output, so the pipeline and engineers can check the key before they trust it.
- The **login keys** are the public SSH keys of the pipeline and of each engineer. Every host accepts them for one shared **login account**.
- The **firewall rules** are AWS's firewall for the environment's hosts (a security group). They admit SSH and web traffic only from the **listed addresses**: the fixed public addresses of the pipeline and of each engineer, kept in the environment's settings.
- The **hosts layer** is the Terraform layer that creates the firewall rules and the VMs.
- The **host lookup** is Ansible's list of hosts. Ansible builds it on every run by asking AWS for the running VMs that have this capability's **labels**, the name and value pairs AWS keeps on each resource (AWS calls them tags).
- The **baseline** is the Ansible configuration applied to every host the lookup finds. It sets the login keys, keeps the clock in step, runs nginx, and keeps Ubuntu's automatic security updates on.

```mermaid
flowchart TB
    Layer["Hosts layer: Terraform"]
    Lookup["Host lookup: Ansible"]
    Baseline["Baseline: Ansible"]
    subgraph Dev["dev's AWS account, us-east-1"]
        API["AWS's API"]
        subgraph Net["The account's default network"]
            FW["Firewall rules"]
            Web1["Host web-1: Ubuntu LTS VM"]
        end
    end
    Layer -->|creates| FW
    Layer -->|creates| Web1
    FW -->|admits only the listed addresses| Web1
    Lookup -->|asks for labelled VMs| API
    Baseline -->|SSH to each host the lookup finds| Web1
```

- **FR-1**: The hosts layer in each environment MUST own every resource the capability creates, which are the firewall rules and the VMs.
  - Reason: the firewall rules exist only for these hosts, so they are created, changed and destroyed with them.
  - Turned down: the firewall rules in a separate network layer, which only a network design that every capability shares should create ([D1 KD-6](./d1-pm-host-baseline.md#key-decisions)).
  - Covers: S-1, S-5

A **burstable** VM type, such as `t3.medium`, has a guaranteed share of the processor, and earns credits to run faster for short spells.

- **NFR-1**: Each burstable VM MUST run in AWS's standard CPU credit mode, which never charges for extra processor time.
  - Reason: AWS starts burstable VMs in unlimited mode, which charges extra whenever a VM runs faster than its guaranteed share for longer than its credits last.
  - Turned down: unlimited mode, which keeps a busy VM at full speed, at a cost that changes with use.
  - Cost: under steady heavy load, a VM slows to its guaranteed share instead of costing more.
  - Covers: S-1

### Terms from other designs

| Term | Meaning here | Owned by |
|---|---|---|
| Capability | The host baseline is one capability | [Glossary](../glossary.md) |
| Environment | dev, the only environment | [Glossary](../glossary.md) |
| Layer | The hosts layer, which each environment plans and applies on its own | [Glossary](../glossary.md) |
| Pipeline | What creates, configures and replaces every host | [Glossary](../glossary.md) |

### The core rule

A host keeps nothing the code can't rebuild. The pipeline can destroy any host and create it again with the same baseline, and only the host's logs are lost.

- **FR-2**: The pipeline MUST be able to replace any host with a new VM that has the same name, labels and baseline.
  - Reason: a host that stores anything the code can't rebuild can't be replaced when it breaks or needs a new image.
  - Turned down: repairing a broken host by hand, which leaves it different from the code ([D1 KD-3](./d1-pm-host-baseline.md#key-decisions)).
  - Covers: S-8
- **FR-3**: Each host MUST keep its logs only on its own disk.
  - Reason: collecting logs is outside the D1's scope, so a host has nowhere else to keep them.
  - Turned down: sending each host's logs to a central store, which belongs to a design for logs and metrics.
  - Cost: a replacement loses the old host's logs.
  - Covers: S-8
- **FR-4**: Each host MUST rotate its logs on Ubuntu's default schedule.
  - Reason: logs that are never deleted would fill the disk.
  - Turned down: a retention period of the capability's own, which needs a number that nobody has given.
  - Cost: the capability commits to no retention period.
  - Covers: S-8

### Worked example

Sam, an engineer, adds the first host, `web-1`, to dev, as in the D1's Scenario. Sam merges the change, and the pipeline creates `web-1` as a `t3.medium` VM in `us-east-1`, from Canonical's Ubuntu 26.04 LTS image. The host lookup finds `web-1` at its new public address. The pipeline checks `web-1`'s host key against the fingerprint AWS reports, waits for start-up to finish, and applies the baseline. From a listed address, Sam opens `web-1` in a browser and sees nginx's default page.

Later, Sam changes the time sync settings, and the pipeline changes `web-1` in place. A new engineer joins, and Sam adds the engineer's key and address. When Canonical publishes a new 26.04 image, Sam moves dev to it, and the pipeline replaces `web-1` with a new VM of the same name.

### Lifecycle

The pipeline creates each host with the hosts layer, then applies the baseline. After that, each kind of change reaches a host in one of these ways:

| Change | What happens to the host | What the host keeps |
|---|---|---|
| The baseline, the login keys or the listed addresses | Changed in place, by Ansible or by the firewall rules | Everything |
| The VM type | AWS stops and starts the VM | Its disk and host key. Its public address changes |
| A larger disk | Grown in place. AWS allows one change to a disk every 6 hours, and the file system grows at the next start | Everything |
| A new image, or a host marked for replacement | Replaced by a new VM with the same name | Its name, labels and baseline. Its disk, logs, host key and public address are new |
| The region | Every host replaced | Each host's name, labels and baseline |
| A host removed from the settings | Destroyed | Nothing |

No other system relies on a host's address, so a new address breaks nothing except a host-key record kept by address (SR-2, SR-3).

- **FR-5**: A host's image MUST change only through a merged change that names the new image.
  - Reason: a new image replaces the host and loses its logs, so it needs a plan that someone reviews.
  - Turned down: looking up Canonical's newest image on each plan, which would replace every host whenever Canonical publishes one.
  - Cost: a host stays on its image until someone moves it, and meanwhile gets fixes only from automatic updates.
  - Covers: S-1, S-8
- **FR-6**: A merged change that marks one host for replacement in the environment's settings MUST make the pipeline replace that host alone.
  - Reason: a broken host needs a new VM with no other change, and Terraform plans no replacement while the code stays the same.
  - Turned down: forcing the replacement with a Terraform command option in one pipeline run, which leaves no reviewed change in the repository.
  - Covers: S-8

### How it fits together

The hosts layer reads nothing from any other layer, and no other layer reads its outputs. The only link between Terraform and Ansible is the labels: the hosts layer puts them on each VM, and the host lookup finds VMs by them.

```mermaid
flowchart LR
    Pipeline["The pipeline"]
    Engineer["An engineer's toolkit container"]
    subgraph Repo["This repository"]
        Layer["Hosts layer for dev"]
        Ansible["Host lookup and baseline"]
    end
    State[("The hosts layer's state")]
    subgraph AWS["dev's AWS account"]
        API["AWS's API"]
        Hosts["Hosts, with their labels"]
    end
    Pipeline -->|first, plans and applies| Layer
    Layer -->|keeps| State
    Layer -->|creates labelled VMs| API
    Pipeline -->|then runs| Ansible
    Engineer -->|runs in check mode| Ansible
    Ansible -->|finds VMs by label and reads fingerprints| API
    Ansible -->|SSH| Hosts
```

- **FR-7**: The host lookup MUST find only the running VMs whose labels match all of these:

  | Label | Value in dev |
  |---|---|
  | `Project` | `lw-patch-demo` |
  | `Environment` | `dev` |
  | `Capability` | `pm-host-baseline` |

  - Reason: Ansible configures every VM the lookup finds.
  - Turned down: matching on `Project` and `Environment` alone, which would also find any other VM with those labels in the account, such as a teammate's copy of these hosts.
  - Covers: S-2

### Add or replace a host

When a merged change adds a host, the pipeline:

1. Shows the plan, and after approval creates the VM with only the pipeline's login key authorized (SR-1).
2. Runs the host lookup, which finds the new VM by its labels.
3. Reads the VM's host-key fingerprint from AWS's record of its start-up output, and checks the key the VM offers against it before logging in (SR-19). It waits for the fingerprint for no longer than NFR-10 allows.
4. Waits for the VM's start-up configuration to finish (FR-17), for no longer than NFR-11 allows.
5. Applies the baseline, then checks each host's time sync and web server (FR-19, FR-23).

A replacement follows the same steps. Its plan shows the old VM destroyed and a new one created with the same name.

```mermaid
sequenceDiagram
    actor Sam
    participant P as Pipeline
    participant AWS as AWS's API
    participant W as web-1
    Sam->>P: merges a change that adds web-1
    P->>Sam: shows the plan
    Sam->>P: approves the plan
    P->>AWS: creates web-1 with its labels and the pipeline's key
    P->>AWS: asks for running VMs with the capability's labels
    AWS-->>P: web-1 and its public address
    loop up to 10 minutes
        P->>AWS: reads web-1's start-up output
    end
    AWS-->>P: web-1's host-key fingerprint
    P->>W: connects over SSH and checks the host key
    loop up to 10 minutes
        P->>W: waits for start-up to finish
    end
    P->>W: applies the baseline
    P->>W: checks time sync and the web server
```

- **FR-8**: The pipeline MUST run the baseline against every host the lookup finds, right after it applies the hosts layer, in the same run.
  - Reason: a new or replaced host has no baseline until Ansible runs, and nobody should rely on it before then.
  - Turned down: running the baseline on a schedule of its own, which leaves a new host without its baseline until the next scheduled run.
  - Covers: S-2
- **SR-1**: A new VM MUST start with only the pipeline's login key authorized.
  - Reason: Ansible needs a key on the host before its first connection, and it adds every other login key itself (SR-15).
  - Turned down: every login key in the VM's start-up data, which changes that data whenever someone joins or leaves. AWS changes a VM's start-up data only while the VM is stopped, which changes its public address.
  - Covers: S-6
- **SR-2**: The pipeline MUST keep trusting a host key it has checked when the host's public address changes and its key doesn't.
  - Reason: AWS gives a VM a new public address whenever it stops and starts, such as for a new VM type. A record kept by address would then fail the strict check (SR-21).
  - Turned down: a fixed public address for each host (an Elastic IP), which adds a resource for each host. A replacement still brings a new key, which needs a new check anyway.
  - Covers: S-7
- **SR-3**: Each engineer's SSH client MUST keep trusting a host key the engineer has checked when the host's public address changes and its key doesn't.
  - Reason: an engineer whose record fails after a routine stop and start may be tempted to skip the check.
  - Turned down: a fixed public address for each host, for the same reasons as in SR-2.
  - Checked by: the runbook for replacing a host (NFR-12), which sets up the record.
  - Covers: S-7

| ID | Given | When | Then | Rules |
|---|---|---|---|---|
| E-1 | dev has no hosts | Sam merges a change that adds `web-1` | The pipeline creates `web-1`, checks its host key, waits for start-up and applies the baseline. A second run reports no changes | FR-7, FR-8, FR-17, SR-1, SR-19 |
| E-2 | AWS hasn't yet recorded `web-1`'s fingerprint | The pipeline looks for it | The pipeline keeps looking, and after 10 minutes fails without logging in | NFR-10 |
| E-3 | The key `web-1` offers doesn't match AWS's fingerprint | The pipeline connects | The pipeline stops, and never logs in | SR-19, SR-21 |
| E-4 | `web-1`'s first automatic updates are still running | Ansible is ready to install nginx | Ansible waits, and fails after 10 minutes if the updates haven't finished | FR-17, NFR-11 |
| E-5 | Canonical has published a new 26.04 image | Sam merges a change that moves dev to it | The plan replaces `web-1`. The pipeline checks the new `web-1`'s host key, then applies the baseline. Only the old VM's logs are lost | FR-2, FR-3, FR-5, FR-10, SR-19 |
| E-6 | `web-1` is broken | Sam merges a change that marks `web-1` for replacement | The plan replaces only `web-1`. The pipeline checks the new host key, then applies the baseline | FR-6, FR-10, SR-19 |
| E-7 | The lookup finds no running VMs with dev's labels | The pipeline runs the baseline | The run fails, rather than passing with nothing done | FR-15 |

### Who and what may reach what

Every host refuses inbound traffic by default. AWS's API is the only way to create, change or find a host's VM.

- **SR-4**: The firewall rules MUST admit only these inbound paths to each host:

  | From | Path | What it needs |
  |---|---|---|
  | The listed addresses | SSH, 22/tcp | A login key (SR-15) |
  | The listed addresses | HTTP, 80/tcp | Nothing |

  - Reason: an SSH port open to the whole internet draws constant password guessing and attacks ([D1 KD-7](./d1-pm-host-baseline.md#key-decisions)).
  - Turned down: web traffic from anywhere, as most web servers allow, which shows each host to every scanner on the internet for a page only the team uses.
  - Covers: S-5
- **SR-5**: Each VM MUST have no AWS identity of its own.
  - Reason: nothing on a host calls AWS, so a broken-into host gains no AWS access.
  - Turned down: an identity for AWS Session Manager, a way to reach a host's shell through AWS's API instead of SSH, which D1 KD-7 turned down.
  - Covers: S-1
- **SR-6**: The AWS credentials that the host lookup uses MUST be able only to list VMs and read their start-up output.
  - Reason: the lookup runs in each engineer's toolkit container, so a leaked credential should reveal as little as possible.
  - Turned down: AWS's general read-only access, which can also read data in other services, such as stored files.
  - Covers: S-2, S-7
- **SR-7**: The pipeline's AWS credentials for the hosts layer MUST be able to change nothing in the account except this capability's VMs, its firewall rules and the hosts layer's state.
  - Reason: a mistake in this capability's code then can't reach anything else in the account.
  - Turned down: one administrator credential for the whole account, which lets any mistake reach any resource.
  - Covers: S-1
- **SR-8**: Pending: which account the pipeline and engineers log in to: Ubuntu's own `ubuntu` account, or a named account that Ansible creates.
  - Waits on: AIC-50.

### Threats

| Threat | Answered by |
|---|---|
| Someone steals an engineer's private key | SR-4 admits SSH only from the listed addresses, and SR-15 removes a key from every host on the next run |
| A machine pretends to be a new host, to catch the first login | SR-19 and SR-21: nobody logs in until the key matches AWS's fingerprint |
| A VM starts from an image that only looks like Ubuntu's | SR-22: only images from Canonical's AWS account |
| The lookup finds a teammate's VMs, and Ansible configures them | FR-7: the lookup matches the capability's label too |
| A broken-into host uses AWS to reach further | SR-5: the VM has no AWS identity. SR-24: its metadata needs a session token |
| AWS's Session Manager agent offers a way in that the D1 turned down | SR-25: Ansible removes the agent |
| Someone on the path changes a package a host installs | SR-26: packages come over HTTPS |
| A known security hole stays open on a host | FR-14: automatic security updates stay on |
| Anyone on the internet finds a host at its public address | SR-4 refuses all but the listed addresses, and SR-11 accepts the gap |
| A broken-into host reaches anything on the internet | SR-9 accepts the gap |
| Someone on the path reads or changes web traffic | SR-10 accepts the gap |
| Someone forges the time a host receives | SR-12 accepts the gap |

- **SR-9**: A host MAY send outbound traffic to any address.
  - Reason: Accepted gap. Ubuntu's archive uses addresses that change without notice ([D1 KD-8](./d1-pm-host-baseline.md#key-decisions)).
  - Turned down: a web proxy that lets hosts reach only Ubuntu's archive, which closes the gap but adds a proxy to run.
  - Covers: S-1
- **SR-10**: nginx MAY serve plain HTTP, with no HTTPS.
  - Reason: Accepted gap. The hosts have no domain name, and the default page contains nothing secret ([D1 KD-11](./d1-pm-host-baseline.md#key-decisions)).
  - Turned down: HTTPS, which closes the gap but needs a domain name and a certificate that browsers trust.
  - Covers: S-4
- **SR-11**: Each host MAY have a public address.
  - Reason: Accepted gap. In the default network, a VM reaches the internet only through a public address ([D1 KD-6](./d1-pm-host-baseline.md#key-decisions)).
  - Turned down: private addresses, which close the gap but need a network design with its own route out and a way in for SSH.
  - Cost: AWS charges for each public address by the hour.
  - Covers: S-1, S-5
- **SR-12**: A host MAY take its time from the Amazon Time Sync Service without authentication or encryption.
  - Reason: Accepted gap. AWS documents no authenticated form of the service, and a host reaches it at a local address inside AWS, with no route across the internet.
  - Turned down: an authenticated time source across the internet, which closes the gap but is further away, so the clock is less precise ([D1 KD-12](./d1-pm-host-baseline.md#key-decisions)).
  - Covers: S-3

### Settings

| ID | Setting | dev | Reason |
|---|---|---|---|
| NFR-2 | AWS region | `us-east-1` | Every VM, image and default network belongs to one region, so a change of region replaces every host. Nobody has asked for data to stay in Canada |
| NFR-3 | Ubuntu release | 26.04 LTS, for x86-64 | Ubuntu's current LTS release ([D1 KD-2](./d1-pm-host-baseline.md#key-decisions)). The VM type's processor sets x86-64 |
| NFR-4 | VM type | `t3.medium`, a burstable type with 2 vCPUs and 4 GiB of memory | The medium general-purpose size that the D1's Scenario names. `c7i.large`, the same size at a steady speed, costs more each hour |
| NFR-5 | Root disk | 8 GiB of gp3, AWS's general-purpose disk type | The Ubuntu image's own disk size. A larger disk is an in-place change (Lifecycle) |
| NFR-6 | Hosts | 1, named `web-1` | The D1's Scenario |
| NFR-7 | Listed addresses | The list in dev's settings | One list, beside the code that uses it, so a person joining or leaving needs one change |
| NFR-8 | Login keys | The pipeline's public key and each engineer's, listed in dev's settings | Everyone who logs in has a key of their own ([D1 KD-9](./d1-pm-host-baseline.md#key-decisions)) |

- **NFR-9**: Pending: dev's listed addresses. These are the pipeline's fixed address, and each engineer's fixed public address, which D1 KD-7 assumes each engineer has.
  - Waits on: AIC-50.

### Targets

| ID | Target | Value | Reason |
|---|---|---|---|
| NFR-10 | Longest wait for a new VM's host-key fingerprint, before the pipeline fails without logging in | 10 minutes | AWS records a VM's start-up output only after a delay. 10 minutes is a guess, which the first apply in dev confirms |
| NFR-11 | Longest wait for a new VM's package manager, before Ansible fails on that VM | 10 minutes | Start-up configuration (cloud-init) and the first automatic updates lock the package manager for a while. 10 minutes is a guess, which the first apply in dev confirms |

## Specification

### Components

**The hosts layer.** One Terraform root in each environment. For each host in the environment's settings, it creates a VM with these properties:

- Canonical's image for the release and processor in the settings, pinned by the image's ID in the region (FR-5, SR-22).
- The VM type and disk size from the settings (NFR-4, NFR-5), on an encrypted disk (SR-23).
- The labels from FR-7, and the host's name in its `Name` label (FR-9).
- Standard CPU credit mode (NFR-1).
- No AWS identity (SR-5), and metadata that refuses any request without a session token (SR-24).
- Only the pipeline's login key authorized at start (SR-1).

It also creates the environment's firewall rules (SR-4) in the account's default network, which it only looks up (FR-12). It has no outputs that another layer reads.

**The host lookup.** Ansible's inventory for each environment, built from AWS on every run (FR-7). It names each host by its `Name` label, and puts every host in one group (FR-24).

**The baseline.** The Ansible configuration that runs against that group. On each host, once start-up has finished (FR-17), it makes these changes:

- Refuses password logins, and sets the login account's authorized keys (SR-13, SR-15).
- Removes AWS's Session Manager agent (SR-25).
- Points the package manager at Ubuntu's archive over HTTPS (SR-26), and keeps automatic security updates on (FR-14).
- Sets the clock to follow the Amazon Time Sync Service (FR-18).
- Installs nginx from Ubuntu's archive, and starts it (FR-20, FR-21, FR-22).

**The checks after the apply.** The pipeline confirms each host's time sync and web server (FR-19, FR-23).

### Rules for the host baseline

- **FR-9**: Each VM MUST have its host's name, such as `web-1`, in its `Name` label.
  - Reason: the host lookup names each host by this label, and engineers find a host by it.
  - Covers: S-2
- **FR-10**: A replacement VM MUST take the name of the host it replaces.
  - Reason: the settings list hosts by name, so `web-1` stays `web-1` after its replacement.
  - From: FR-2
  - Covers: S-8
- **FR-11**: Each host MUST stay in the same subnet of the default network from one plan to the next, unless a merged change moves it.
  - Reason: AWS can't move a VM to another subnet, so a subnet chosen afresh on each plan could replace a host without warning.
  - Covers: S-1
- **FR-12**: The hosts layer MUST NOT create or change the account's default network.
  - Reason: the default network belongs to the account, and other resources in the account may use it.
  - From: D1 KD-6
  - Covers: S-1
- **FR-13**: Ansible MUST install each package without fixing its version.
  - Reason: a fixed version would undo each automatic security update on the next run.
  - From: D1 KD-4
  - Covers: S-1, S-4
- **FR-14**: Ansible MUST keep Ubuntu's automatic security updates turned on.
  - Reason: a known security hole stays open until its fix is installed, and the pipeline runs only when someone merges a change.
  - From: D1 KD-4
  - Covers: S-1
- **FR-15**: The baseline's run MUST fail when the host lookup finds no hosts.
  - Reason: a run over no hosts would pass with nothing done, and hide a broken lookup or a wrong label.
  - Covers: S-2
- **FR-16**: The pipeline's run MUST fail when the baseline fails on any host.
  - Reason: a run that passes over a half-configured host hides it. The baseline is safe to run again, so the next run finishes the job.
  - Covers: S-2
- **FR-17**: Ansible MUST NOT install packages on a new VM until its start-up configuration has finished.
  - Reason: start-up and the first automatic updates lock the package manager, so an install during that time fails.
  - Covers: S-2

### Change a host in place

A merged change to the baseline, the login keys or the listed addresses reaches every host on the pipeline's next run, in place (FR-8). Before merging, an engineer may run the baseline against dev in check mode, with their own key, from a listed address. Check mode shows what would change, and changes nothing. If the baseline fails on one host, the run fails (FR-16), and the next run finishes the job. Replacing the pipeline's own key takes two merged changes (SR-16).

| ID | Given | When | Then | Rules |
|---|---|---|---|---|
| E-8 | `web-1` has the baseline | Sam merges a change to the time sync settings | The pipeline changes `web-1` in place. A second run reports no changes | FR-8, FR-18 |
| E-9 | A new engineer joins | Sam merges a change that adds the engineer's key and address | The next run adds the key on `web-1`, and the firewall admits the address. `web-1` keeps its VM and its address | SR-4, SR-15, SR-1 |
| E-10 | An engineer leaves | Sam merges a change that removes the engineer's key and address | The next run removes the key from `web-1`, and the firewall stops admitting the address | SR-4, SR-15 |
| E-11 | dev moves to a larger VM type | The pipeline applies the change | AWS stops and starts `web-1`, which keeps its disk and host key but gets a new address. Sam's next login trusts the same key without a new check | SR-2, SR-3 |
| E-12 | `web-1` can't reach Ubuntu's archive | The pipeline runs the baseline | The run fails on `web-1`. A later run finishes the job once the archive is reachable again | FR-16 |
| E-13 | The pipeline's key must be replaced | Sam merges the new key, then removes the old one after the next run | The first run adds the new key on `web-1`. The next run logs in with it and removes the old one | SR-15, SR-16 |

### Time sync

Each host keeps its clock in step with the Amazon Time Sync Service, which AWS runs close to every VM ([D1 KD-12](./d1-pm-host-baseline.md#key-decisions)).

- **FR-18**: Each host MUST take its time only from the Amazon Time Sync Service.
  - Reason: a second source, such as Ubuntu's public time servers, would mix in time from servers further away across the internet.
  - From: D1 KD-12
  - Covers: S-3
- **FR-19**: After each apply, the pipeline's run MUST fail on any host that isn't synchronized to the Amazon Time Sync Service.
  - Reason: a host can run its time service and still not be synchronized, such as when it can't reach the source.
  - Covers: S-3

| ID | Given | When | Then | Rules |
|---|---|---|---|---|
| E-14 | The pipeline has applied the baseline to `web-1` | The time check runs | It finds `web-1` synchronized to the Amazon Time Sync Service | FR-18, FR-19 |
| E-15 | `web-1` can't reach the time service | The time check runs | The run fails on `web-1` | FR-19 |

### Web server

- **FR-20**: Each host MUST run nginx.
  - Reason: S-4 names nginx. Apache, the option not taken, would serve a default page as well, so nothing else depends on the choice.
  - Covers: S-4
- **FR-21**: Ansible MUST install nginx from Ubuntu's archive.
  - Reason: Ubuntu's automatic security updates cover its own archive. nginx's own package source, the option not taken, is outside them.
  - Covers: S-4
- **FR-22**: nginx MUST serve its default page over HTTP on port 80.
  - Reason: the default page is all that S-4 asks for. A site or an application belongs to the capability that runs it.
  - From: D1 KD-11
  - Covers: S-4
- **FR-23**: After each apply, the pipeline's run MUST fail on any host that doesn't return nginx's default page on port 80.
  - Reason: nginx can be installed and still not serve, such as when another program uses the port.
  - Covers: S-4

| ID | Given | When | Then | Rules |
|---|---|---|---|---|
| E-16 | `web-1` has the baseline | Sam opens `web-1`'s address from a listed address | Sam sees nginx's default page | FR-20, FR-22, SR-4 |
| E-17 | `web-1` has the baseline | Someone opens `web-1`'s address from any other address | No reply | SR-4 |
| E-18 | Overnight, automatic updates installed a newer nginx on `web-1` | The pipeline next runs the baseline | Ansible keeps the newer version, and reports no change for nginx | FR-13, FR-14 |

### Interfaces

- **FR-24**: The host lookup MUST put every host it finds in the inventory group `pm_host_baseline`.
  - Reason: a playbook that configures these hosts targets this group, never a list of addresses that goes stale.
  - Covers: S-2

| Interface | What it provides | When it fails |
|---|---|---|
| Labels on each VM | `Project`, `Environment` and `Capability` (FR-7), and the host's name in `Name` (FR-9) | A VM with a wrong label is left out of the lookup. If the lookup finds none, the run fails (FR-15) |
| Inventory group `pm_host_baseline` | Every running host in the environment, named by its `Name` label (FR-24) | An empty group fails the run (FR-15) |
| SSH, 22/tcp | Each host's public address, from the listed addresses, for the login account (SR-4, SR-8) | The pipeline never logs in to a host whose key doesn't match (SR-19) |
| HTTP, 80/tcp | nginx's default page at each host's public address, from the listed addresses (SR-4, FR-22) | The web check fails the run (FR-23) |
| Login keys | The pipeline's key and each engineer's, from dev's settings (NFR-8) | A key left out of the list leaves every host on the next run (SR-15) |
| AWS's API | Creates VMs and firewall rules, finds VMs by label, and returns each VM's start-up output | The plan or the lookup fails, and nothing changes on any host |
| Ubuntu's package archive, over HTTPS | nginx and the automatic security updates (SR-26) | The run fails on that host (FR-16) |
| Amazon Time Sync Service | Each host's only time source (FR-18) | The time check fails the run (FR-19) |
| The toolkit container | Runs the lookup and check-mode runs, with read-only AWS credentials (SR-6) | Without the credentials, an engineer can't run the baseline against dev |

A host's public address changes when the VM stops and starts or is replaced, so people find a host's current address through the lookup, never from a saved list.

### Security

The capability has no secrets of its own. Public keys and listed addresses are settings in this repository. Private login keys stay in each engineer's SSH agent, which the toolkit container uses, and in the pipeline's own secret store. AWS credentials reach the toolkit container from its local settings, read-only where AWS allows, as the repository's [Hard Rules](../../AGENTS.md#hard-rules) require. SSH and AWS's API are encrypted, and Threats lists each hop that isn't.

- **SR-13**: Each host's SSH MUST refuse password logins.
  - Reason: a password can be guessed.
  - From: D1 KD-9
  - Covers: S-6
- **SR-14**: The pipeline and each engineer MUST each log in with a key of their own.
  - Reason: a key of one's own can be removed on its own when someone leaves.
  - From: D1 KD-9
  - Checked by: a review of the login keys in each change to dev's settings.
  - Covers: S-6
- **SR-15**: On every run, Ansible MUST set the login account's authorized keys to exactly the environment's login keys.
  - Reason: a removed key must leave every running host on the next run, not only hosts created later.
  - From: D1 KD-9
  - Covers: S-6
- **SR-16**: The pipeline MUST keep logging in with its old key until Ansible has added its new key to every running host.
  - Reason: Ansible adds keys over SSH, so a pipeline that switched keys in one change would be locked out of every running host.
  - Covers: S-6
- **SR-17**: A change to the key a new VM starts with MUST NOT stop, start or replace a running VM.
  - Reason: the start-up key matters only for a VM's first connection, and Ansible keeps every running host's keys current (SR-15).
  - Covers: S-6
- **SR-18**: A private login key MUST NOT be stored in this repository, in a VM's start-up data or on a host.
  - Reason: anyone who can read any of these could log in to every host.
  - Covers: S-6
- **SR-19**: The pipeline MUST NOT log in to a new VM before its host key matches the fingerprint in AWS's record of its start-up output.
  - Reason: a key trusted on first connection could belong to a machine pretending to be the host.
  - From: D1 KD-10
  - Covers: S-7
- **SR-20**: Each engineer MUST check a new VM's host key against the fingerprint in AWS's record of its start-up output before logging in to it.
  - Reason: engineers connect to new hosts too, and each connection that skips the check could reach a machine pretending to be the host.
  - From: D1 KD-10
  - Checked by: the runbook for replacing a host (NFR-12).
  - Covers: S-7
- **SR-21**: Every SSH connection to a host MUST refuse a host key that hasn't been checked.
  - Reason: trusting an unknown key on first use, as a fallback, would undo the check in SR-19.
  - From: D1 KD-10
  - Covers: S-7
- **SR-22**: Each VM MUST start from an image that Canonical's AWS account published.
  - Reason: anyone can publish a public image named like Ubuntu's.
  - Covers: S-1
- **SR-23**: Each VM's disk MUST be encrypted with AWS's managed key for disks.
  - Reason: the disk stores no sensitive data. A key that this capability creates, the option not taken, would add a key and its access rules to manage for no gain here.
  - Covers: S-1
- **SR-24**: Each VM's metadata service MUST refuse any request without a session token.
  - Reason: without a token, any process on the host that is tricked into fetching a local address can read the VM's metadata, including its start-up data.
  - Covers: S-1
- **SR-25**: Ansible MUST remove AWS's Session Manager agent from each host.
  - Reason: Canonical's Ubuntu images for AWS include the agent. It can register the host with AWS if the account turns on AWS's default host management, which opens a way in that D1 KD-7 turned down.
  - From: D1 KD-7
  - Covers: S-5
- **SR-26**: Each host's package manager MUST fetch from Ubuntu's archive over HTTPS.
  - Reason: a flaw in apt let someone on the network path install a package that failed verification over plain HTTP, and AWS recommends HTTPS ([AWS security bulletin 2026-172](https://aws.amazon.com/security/security-bulletins/2026-172-aws/)). Plain HTTP, the option not taken, relies on apt's signature checks alone.
  - Covers: S-1, S-4
- **SR-27**: Each host MUST log the fingerprint of the key used for each SSH login.
  - Reason: everyone shares one login account, so the fingerprint is the only record of who logged in.
  - From: D1 KD-9
  - Covers: S-6

### Operations

- **NFR-12**: These runbooks MUST exist in `docs/runbooks/`:

  | Runbook | What it covers |
  |---|---|
  | Replace a host | Marking a host for replacement (FR-6), then checking its new host key against AWS's fingerprint and recording it (SR-3, SR-20) |
  | Change who can log in | Adding or removing an engineer's key and listed address, and replacing the pipeline's key in two changes (SR-15, SR-16, NFR-7, NFR-8) |
  | Check time sync | Checking that a host is synchronized to the Amazon Time Sync Service (FR-18) |

  - Reason: engineers check each new host's key themselves (D1 KD-10), and key and address changes need the same steps every time.
  - Checked by: a review of `docs/runbooks/` before the first apply in dev.

**Monitoring and alerts:** none. Collecting logs and metrics, and alerts, are outside the D1's scope.

**Backups:** none. A host stores nothing the code can't rebuild (FR-2).

**Patching:** Ubuntu's automatic security updates only (FR-14). Restarting a host to load a new kernel is outside the D1's scope.

**Scaling:** change the number of hosts in dev's settings (NFR-6). Each new host follows [Add or replace a host](#add-or-replace-a-host), and a removed host is destroyed.

### Dependencies

| Dependency | What this capability relies on |
|---|---|
| The pipeline, which has no design yet | Runs the hosts layer, then the baseline (FR-8). It connects from a fixed listed address (NFR-9), with its own SSH key (SR-14) and AWS credentials (SR-7) |
| Terraform's shared state, which the repository hasn't chosen | One state for each hosts layer, shared by the pipeline and engineers, with a lock so two runs can't apply at once. The repository's [Terraform rules](../../AGENTS.md#security-defaults) treat state as secret. Until it exists, the hosts layer can plan only with local state |
| AWS, through dev's account in `us-east-1` | The default network ([D1 KD-6](./d1-pm-host-baseline.md#key-decisions)), VMs, firewall rules, each VM's start-up output with its host-key fingerprints, and the Amazon Time Sync Service |
| Canonical | Ubuntu 26.04 LTS images published for AWS (SR-22) |
| Ubuntu's package archive | nginx and the automatic security updates, over HTTPS (SR-26) |
| The toolkit container | Ansible's AWS lookup, and read-only AWS credentials for it (SR-6). It has neither yet |
