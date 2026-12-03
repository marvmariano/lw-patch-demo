# D1 - Web Pool Patching

<!-- design-template: d1 v1. Keep this line. -->

## Document Info

| | |
|---|---|
| **Author** | Marvin Mariano |
| **Status** | Approved |
| **Epic** | None. The sandbox has no Jira project ([DEC-10](../../docs/decisions.md#dec-10-playbooks-change-the-disposable-lab-inventories-locally)) |
| **Extends** | None |

## Summary

Web pool patching applies vendor security fixes to a lab pool of web servers while the pool keeps serving. It proves a patching framework meant for reuse on the Customer's real sites. Its core rule: a server changes only once it is out of service, and only to a version on the approved list.

- **A patch reaches nonprod first, then one trial server in prod, then the rest of prod a group at a time.**
- **Every run passes the same checks, and a failed check stops the run and returns the failed server to its previous version.**
- **Every environment applies only versions from one numbered list of approved versions.**
- **Every run leaves a record of what changed, who ran it and what each check found, including runs that fail or are refused.**

The run fails closed: when a check fails or can't run, nothing more changes, except that the failed server returns to its previous version.

## Scenario

Ubuntu publishes a security notice for Apache. Without this capability, the Cloud/DevOps Engineer logs in to each web server and upgrades it by hand. The upgrade restarts Apache while the server still takes traffic, so users get errors. Afterwards, nobody can show which version runs where, or who approved the change.

The lab has 2 environments, nonprod and prod, each with its own load balancer. Each environment spreads its web servers across 2 **availability zones**, a and b. Each zone is a **maintenance domain**: a group of servers the pool can lose together. Prod has 4 web servers: web1 and web2 in zone a, and web3 and web4 in zone b. Nonprod has 1 web server in each zone. A run finishes one zone before it starts the next, and patches one server at a time. web1 is prod's **canary**, the first server in prod to take each patch. A probe sends 10 requests a second through each load balancer and counts every failure.

- The Cloud/DevOps Engineer runs the **intake**, which compares Ubuntu's new notices with the installed versions. It matches a fix for the Apache version on all 6 servers, rates it High, the second of 4 risk levels, and sets a 14-day target.
- The Cloud/DevOps Engineer adds the fix to the **compatibility matrix**, the numbered list of approved versions, as matrix version 2, which the Senior Engineer reviews and merges. Version 1 is what runs today.
- The web server is a **patch target**, a piece of software patched on its own. Its **patchability class** is A, so it can be patched with no notice to users. The Senior Engineer approves change plan CHG-1001.
- Each check in the run is a **gate**: the run goes on only when it passes. The Cloud/DevOps Engineer starts the run but forgets the change ID, so the first gate refuses it. Nothing changes, but the run writes an **evidence record**: who ran it, under which change, and what each gate found.
- On the second try, the run patches nonprod first, through the same gates. Both servers pass, so it moves on to prod.
- A **pre-check** confirms that web3 and web4 can handle prod's traffic with zone a out of service.
- The load balancer stops sending new requests to web1 and lets open ones finish. The run upgrades and restarts web1. A **post-check** confirms that it responds and runs version 2, and web1 returns to service.
- After a 10-minute **soak** with no new errors, web2 follows, then zone b. A final gate confirms that every server runs matrix version 2. The probe counts 0 failures in 15,000 requests over the 25-minute run in prod.
- On a later run, web1 fails its post-check. The **stop rule** halts the run: web1 goes back to version 1 and stays out of service, and web2 to web4 never change. The Cloud/DevOps Engineer follows the **runbook** to find the cause and return web1 to service.
- A kernel fix arrives. The kernel is a class B patch target, because each server reboots, so the run also needs the time of an announced maintenance window. The post-check confirms that each rebooted server runs the new kernel.

```mermaid
flowchart LR
    intake["Intake finds a fix"] --> matrix["Matrix version 2 merged"]
    matrix --> plan["Change plan approved"]
    plan --> start{"Change ID given?"}
    start -->|"no"| record["Evidence record"]
    start -->|"yes"| nonprod["Nonprod, zone a then zone b"]
    nonprod -->|"all gates pass"| pre{"Prod pre-check"}
    nonprod -->|"a gate fails"| stop
    pre -->|"the pool can handle it"| canary["Canary web1"]
    pre -->|"not enough healthy servers"| stop["Stop rule"]
    canary --> post{"Post-check and soak"}
    post -->|"pass"| restA["web2, then zone b"]
    restA --> close{"Final gate"}
    close --> record
    post -->|"fail"| back["web1 back to version 1"]
    back --> stop
    stop --> record
```

## Scope

### In Scope

- **S-1**: A disposable lab: in each environment, web servers across availability zones behind a load balancer, and a probe that counts failed requests.
- **S-2**: An inventory that gives each server its environment, its availability zone and its patchability class for each patch target.
- **S-3**: A compatibility matrix of approved versions for each patch target, kept as numbered versions that every environment shares.
- **S-4**: Intake that matches new vendor security notices to installed versions, and gives each match a risk level and a remediation target.
- **S-5**: Gates before, during and after a run, and a stop rule that halts the run when a gate fails.
- **S-6**: Rolling patches for the web server and the kernel, canary first and then one maintenance domain at a time.
- **S-7**: Rollback of a server to the previous matrix version.
- **S-8**: A runbook for each patch target.
- **S-9**: An evidence record for every run, including runs that fail or are refused.
- **S-10**: A promotion path: each matrix version runs in nonprod before prod, with the same release of the patching code.

### Out of Scope

- The Customer's real sites and their Kubernetes, GPU, firmware and storage patch targets. The Customer patching project (CUS002) covers them.
- The emergency route for Critical items, the top risk level. CUS002 sets it.
- A recurring schedule. Intake and runs start by hand, and CUS002 sets the real schedule.
- Patching the load balancers, the probe and the laptop. They are lab plumbing, rebuilt with the lab.

## Approach

The **framework** is everything a run uses apart from the product: the inventory, the matrix, the intake, the gates, the stop rule, the evidence record and the runbooks. The **controller**, the repository's toolkit container on the engineer's laptop, runs every patch. In a real environment, the pipeline would run it instead.

```mermaid
flowchart LR
    subgraph laptop["Engineer's laptop"]
        ctl["Controller"]
        probe["Probe"]
    end
    subgraph prod["Prod"]
        lbMain["Load balancer"]
        domA["Zone a web servers"]
        domB["Zone b web servers"]
    end
    subgraph nonprod["Nonprod"]
        lbNew["Load balancer"]
        domNewA["Zone a web server"]
        domNewB["Zone b web server"]
    end
    repo[("Repository: matrix, inventory, evidence records")]
    ctl -->|"takes servers in and out of service"| lbMain
    ctl -->|"takes servers in and out of service"| lbNew
    ctl -->|"patches"| domA
    ctl -->|"patches"| domB
    ctl -->|"patches"| domNewA
    ctl -->|"patches"| domNewB
    repo -->|"read"| ctl
    ctl -->|"writes records"| repo
    probe -->|"steady traffic"| lbMain
    probe -->|"steady traffic"| lbNew
    lbMain --> domA
    lbMain --> domB
    lbNew --> domNewA
    lbNew --> domNewB
```

**The lab.** Each environment's web servers and load balancer run as virtual machines (KD-2). The environments are separate, and neither reaches the other.

**The controller.** It is the only thing that changes a server or takes one in or out of service, and servers never connect back to it (KD-10).

**The gates.** The controller enforces the gates it can measure: the recorded change ID, spare capacity, the patched server's response and version, and errors during the soak. People approve each matrix version, by merging it, and each change plan (KD-11).

**Patch targets.** The web server and the kernel are separate patch targets, and each takes effect in its own way: a restart or a reboot. The framework reaches a target's product steps only through a fixed set of actions: take out of service, patch, make it take effect, check, return to service and roll back (KD-8).

**Security.** The lab stores no sensitive data or secrets: evidence records name only engineers and change IDs. Nothing is exposed beyond the laptop: the servers and load balancers are on a private network that only the laptop reaches.

## Key Decisions

- **KD-1**: The lab patches Apache web servers on Ubuntu's long-term support release.
  - Reason: Ubuntu publishes a long run of Apache fixes, some with regressions, so real notices drive intake. Both are familiar, so the effort goes into the framework.
  - Turned down: the existing OpenStack lab, which runs on one node, so it has no pool to roll through and no packaged fixes to triage.
- **KD-2**: The lab runs as virtual machines on the engineer's laptop.
  - Reason: the kernel needs servers that reboot, and only runs that change servers prove the framework.
  - Turned down: containers, which can't reboot into a new kernel, or cloud virtual machines, which bring cost, credentials and a real account.
  - Cost: all the virtual machines share one laptop, so the zones are labels and can't fail on their own.
- **KD-3**: A server leaves service at the load balancer before anything on it changes.
  - Reason: the package upgrade restarts Apache by itself, so a server still in service drops requests.
  - Turned down: patching in place behind a quick restart, which still fails open requests and can't cover reboots.
  - Cost: each environment needs enough spare capacity to run with a whole zone out of service.
- **KD-4**: Each run patches nonprod before prod. In prod, it patches the canary first, then one zone at a time.
  - Reason: a bad patch shows in nonprod, then on the canary, before it can reach the rest of prod.
  - Turned down: patching both environments, or a share of the pool, at once, which is faster but lets a bad patch spread further before a check.
- **KD-5**: A run applies only versions in the compatibility matrix, and every environment uses the same matrix.
  - Reason: the archive's newest version changes without warning, so a run that takes it can't be repeated or rolled back to a known state.
  - Turned down: upgrading to whatever the archive offers on the day, or a matrix for each environment, which lets them drift apart.
  - Cost: a reviewed matrix change comes before every patch.
- **KD-6**: A gate that fails, or can't run, stops the run and leaves every untouched server as it was. The failed server returns to the previous matrix version, out of service until a person returns it.
  - Reason: a run that stops halfway leaves the pool safe, and a person decides what happens next.
  - Turned down: continuing and reporting at the end, which spreads a bad patch, or returning the rolled-back server to service before anyone finds the cause.
  - Cost: the environment runs a server short until someone acts.
- **KD-7**: Servers take packages straight from Ubuntu's public archive, and the lab keeps the packages of every matrix version it installs.
  - Reason: the lab gets each fix as soon as Ubuntu announces it, and a rollback never depends on the archive keeping superseded versions.
  - Turned down: a local mirror, as the Customer's real sites use, which adds setup that teaches nothing about the framework.
  - Cost: the lab can't show the **mirror check**, the gate that confirms every package came from an approved mirror.
- **KD-8**: The gates, the matrix and the evidence record never call a product directly, only the fixed set of actions.
  - Reason: the framework has to extend to other patch targets, such as Kubernetes nodes or GPU drivers, by replacing only those actions.
  - Turned down: one script per product with the gates written in, which copies the gates into every new target.
  - Cost: a target with no load-balanced pool, such as firmware, needs its own way to take a server out of service.
- **KD-9**: Every run, including one that fails or is refused, writes an evidence record outside the lab, and the engineer commits it to the repository.
  - Reason: failed and refused runs prove that the gates work. Committed records outlive the lab and reach reviewers in a pull request.
  - Turned down: logs on the servers, which a rebuild loses, or records of successful runs only.
  - Cost: a record never committed is lost with the laptop.
- **KD-10**: The controller pushes every change with the engineer's own key, and servers never update themselves.
  - Reason: only the controller can take a server out of service first, and every change traces to a named person.
  - Turned down: automatic updates on each server, which patch while the server takes traffic, or a shared automation key, which hides who ran each change.
  - Cost: every engineer's key is trusted on every lab server.
- **KD-11**: The run checks that the people's gates were recorded, not that they were approved: a change ID always, and an announced window for class B.
  - Reason: the sandbox has no change system to check against.
  - Turned down: checking each change ID against a change system, as the Customer's real sites would.
  - Cost: any typed ID passes, so approval rests on people.

## Related Designs

| Design | How this capability uses it | What it has to change |
|---|---|---|
| None | N/A | N/A |
