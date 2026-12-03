# D1 - Host Baseline

<!-- design-template: d1 v1. Keep this line. -->

## Document Info

| | |
|---|---|
| **Author** | Senior Engineer |
| **Status** | Approved |
| **Epic** | AIC-50 |
| **Extends** | None |

## Summary

The **host baseline** gives every host the same starting setup, built only from this repository. The pipeline creates each host as a virtual machine (VM) in Amazon Web Services (AWS), running Ubuntu's current long-term support (LTS) release. It then applies the configuration code, which keeps the host's clock in step and runs a web server. The core rule: a host keeps nothing the code can't rebuild, so any host can be destroyed and created again, losing only its logs.

- **The pipeline creates, configures and replaces every host, and only Ubuntu's automatic security updates change a host outside it.**
- **The configuration code finds the hosts by asking AWS, so a new or replaced host needs no list edited by hand.**
- **A host accepts SSH and web traffic only from the pipeline's and the engineers' own addresses, and SSH logins only with a key.**

Every host refuses inbound traffic by default, and none stores sensitive data.

## Scenario

Without the baseline, someone sets up each host by hand, and no two come out the same. One host's clock drifts by several minutes, so its log times match nothing else's. Nobody can say which packages another host has, or rebuild it after a failure.

With the baseline, Sam, an engineer, adds the first host to dev:

- Sam merges a change that adds one host, `web-1`, to dev. The pipeline shows the plan: one medium general-purpose VM in dev's AWS account, running Ubuntu 26.04 LTS. Sam approves the plan, and the pipeline creates the VM.
- The pipeline asks AWS for dev's hosts, and finds `web-1` at its new public address. It checks `web-1`'s SSH host key against the fingerprint AWS reports for the VM.
- The pipeline connects with its own SSH key, from its fixed address. That address is one of dev's **listed addresses**, the only addresses that can reach dev's hosts.
- Ansible applies the baseline. `web-1`'s clock follows the Amazon Time Sync Service, and nginx starts and serves its default page. A second run finds nothing to change.
- From Sam's own listed address, Sam opens `web-1`'s address in a browser and sees the default page. A request from any other address gets no reply.
- Overnight, Ubuntu's automatic security updates install a fix on `web-1`.
- Sam changes the baseline's time sync settings. Sam first runs the playbook against dev in check mode, with Sam's own SSH key, and sees what would change on `web-1`. Sam merges the change, and the pipeline applies it to `web-1` in place.
- Ubuntu publishes a new 26.04 image. Sam merges a change that moves dev to it. The pipeline replaces `web-1` with a new VM from the new image, checks its new host key, and applies the same baseline. Only the old VM's logs are lost.

```mermaid
flowchart LR
    Sam(["Sam, an engineer"])
    Pipeline["The pipeline"]
    Archive["Ubuntu's package archive"]
    subgraph Dev["dev's AWS account"]
        Web1["web-1: Ubuntu LTS VM<br>time sync and nginx"]
        Time["Amazon Time Sync Service"]
    end
    Sam -->|merges a change| Pipeline
    Pipeline -->|creates or replaces the VM, and asks for hosts and host keys| Dev
    Pipeline -->|SSH from a listed address: applies the baseline| Web1
    Sam -->|SSH and web from a listed address| Web1
    Web1 -->|keeps its clock in step| Time
    Web1 -->|installs packages and security updates| Archive
```

## Scope

### In Scope

- **S-1**: Hosts as VMs in AWS, running Ubuntu's current LTS release with its automatic security updates, which the pipeline creates from this repository.
- **S-2**: Applying the baseline, and each change to it, to every host the pipeline created, found by asking AWS rather than from a list kept by hand.
- **S-3**: Time sync: every host keeps its clock in step with the Amazon Time Sync Service.
- **S-4**: A web server, nginx, on every host, serving its default page.
- **S-5**: Inbound access: every host accepts SSH and web traffic only from the listed addresses.
- **S-6**: Logins: SSH accepts only keys, with a key of its own for the pipeline and for each engineer.
- **S-7**: Host keys: the pipeline and engineers check each new host's SSH host key before they trust it.
- **S-8**: Replacement: the pipeline can destroy any host and create it again with the same baseline, losing only its logs.

### Out of Scope

- **The pipeline.** The baseline relies on it to run Terraform and then Ansible, from a fixed address, with its own SSH key and AWS credentials. The pipeline needs a design of its own.
- **A network for the hosts.** Hosts use the account's default network (KD-6). A network of their own belongs in a network design.
- **Patching beyond Ubuntu's automatic security updates**, such as restarting hosts to load a new kernel. Patching needs a design of its own.
- **Personal accounts on hosts.** Everyone logs in to one shared account (KD-9).
- **HTTPS.** The web server serves plain HTTP (KD-11).
- **What the web server serves beyond its default page.** A site or an application belongs to the capability that runs it.
- **Collecting logs and metrics, and alerts.** Each host keeps its own logs, and loses them when it is replaced.

## Approach

**The VM.** Terraform, run by the pipeline, owns each host's VM in the environment's AWS account. Each VM starts from Canonical's published Ubuntu LTS image, with Ubuntu's automatic security updates left on. It runs in the account's default network with a public address, and has a label that names its environment.

**The configuration.** After Terraform, the pipeline runs Ansible against every VM that has the environment's label. A change to the baseline reaches running hosts this way, in place. When a host is broken, or needs a new Ubuntu image, the pipeline destroys it and creates it again from code. Nobody repairs a host by hand.

**Trust boundaries.**

- **Inbound:** AWS's firewall for each VM admits SSH and web traffic only from the listed addresses (KD-7). These are the fixed public addresses of the pipeline and of each engineer, in the environment's settings.
- **Logins:** SSH accepts keys only, for one shared admin account (KD-9). Before trusting a new host's key, the pipeline and engineers check it against the fingerprint AWS reports for the VM (KD-10).
- **Outbound:** a host can send traffic anywhere (KD-8).
- **Cloud access:** Ansible's lookup uses read-only AWS credentials (KD-5).

**Security.** The capability stores no sensitive data. It departs from the security defaults by giving each host a public address (KD-6), and by serving plain HTTP (KD-11).

**Environments.** Only dev exists, and every environment gets the same baseline. Anything that differs by environment, such as the listed addresses and the number of hosts, is a setting of that environment.

## Key Decisions

- **KD-1**: Hosts are VMs in AWS, which the pipeline creates and replaces with Terraform.
  - Reason: the core rule needs hosts that code can create and destroy. AWS also provides the other parts the baseline uses: Canonical's Ubuntu images, a time service, and a lookup of VMs by label.
  - Turned down: machines that already exist outside a cloud, which Terraform can't create or replace.
  - Cost: ties the hosts to AWS. Moving to another cloud needs new Terraform, a new host lookup and a new time source.
- **KD-2**: Every host runs Ubuntu's current LTS release, from Canonical's published images.
  - Reason: an LTS release gets security fixes for years, so hosts rarely need a new release.
  - Turned down: Ubuntu's newest interim release, which stops getting fixes within months, so the pipeline would replace every host far more often.
- **KD-3**: Ansible applies each change to the baseline to running hosts in place, and the pipeline replaces a host only when it is broken or needs a new image.
  - Reason: a repair made by hand drifts from the code, while another Ansible run makes a small change without a new VM.
  - Turned down: building the baseline into an image and replacing every host on each change, which turns a one-line change into a new VM for every host.
  - Cost: an older host can keep something the code has since stopped installing, so it can differ from a new host. Each replacement also loses the host's logs.
- **KD-4**: Hosts keep Ubuntu's automatic security updates on, as the one exception to the rule that only the pipeline changes a host.
  - Reason: a known security hole stays open until its fix is installed, and the pipeline installs packages only when someone makes a change.
  - Turned down: switching the updates off and relying on new images, which leaves each fix uninstalled until someone replaces the host.
  - Cost: hosts change outside the pipeline, so two hosts can differ for a day, and an update can restart the web server without warning.
- **KD-5**: Ansible finds each environment's hosts by asking AWS for the VMs labelled with that environment.
  - Reason: a replaced host comes back with a new address, and a list kept by hand would point at the old one until someone edited it.
  - Turned down: a list of hosts in the repository, which needs a second change after every host change and is wrong in between.
  - Cost: Ansible needs read-only AWS credentials wherever it runs, including the toolkit container.
- **KD-6**: Hosts use the account's default network, each with a public address.
  - Reason: the default network gives a host a route to the internet, which both the pipeline's connection and Ubuntu's package archive need.
  - Turned down: a network created for this capability, which belongs in a network design that every capability shares.
  - Cost: only the firewall in KD-7 stands between each host and the internet. It also assumes the dev account still has its default network.
- **KD-7**: Each host accepts SSH and web traffic only from the listed addresses.
  - Reason: an SSH port open to the whole internet draws constant password guessing and attempts to exploit it.
  - Turned down: AWS Session Manager, which needs no open port, but adds AWS's tools and cloud permissions to the toolkit container and the pipeline.
  - Cost: assumes the pipeline and each engineer connect from a fixed address. An engineer whose address changes can't connect until a change through the pipeline adds the new one.
- **KD-8**: Hosts can send outbound traffic anywhere.
  - Reason: Ubuntu's package archive uses many addresses that change without notice, so a list of allowed destinations would break installs and updates.
  - Turned down: a web proxy that lets hosts reach only Ubuntu's archive, which adds a proxy for the capability to run.
  - Cost: a host that someone breaks into can reach anything on the internet.
- **KD-9**: SSH accepts keys only, for one shared admin account, and the pipeline and each engineer have their own key.
  - Reason: a password can be guessed, and a key of one's own can be removed on its own when someone leaves.
  - Turned down: a personal account for each engineer, which needs account management that this capability leaves out.
  - Cost: everyone who logs in has the same rights. Only the key's fingerprint in the host's logs shows who logged in.
- **KD-10**: The pipeline and engineers trust a new host's SSH key only after checking it against the fingerprint AWS reports for the VM.
  - Reason: a key trusted on first connection could belong to a machine pretending to be the host.
  - Turned down: the pipeline making each host's key itself and giving it to the VM as it starts, which puts a private key in the VM's start-up data.
  - Cost: rests on AWS reporting each new VM's fingerprint, from the VM's start-up output, before anyone connects. Every engineer also checks each new host by hand.
- **KD-11**: The web server serves plain HTTP, not HTTPS.
  - Reason: the hosts have no domain name, and their firewall blocks the checks a certificate authority makes before it issues a certificate that browsers trust. The default page contains nothing secret.
  - Turned down: HTTPS with a certificate each host makes for itself, which browsers warn about, so people learn to click past the warning.
  - Cost: anyone on the path between a listed address and the host can read or change the traffic. It is safe only while the web server serves nothing sensitive.
- **KD-12**: Hosts take their time from the Amazon Time Sync Service.
  - Reason: AWS runs it close to every VM, so clocks stay closer to true time than with servers across the internet.
  - Turned down: Ubuntu's default public time servers, which are further away across the internet, so each host's clock is less precise.

## Related Designs

| Design | How this capability uses it | What it has to change |
|---|---|---|
| None | N/A | N/A |
