# Toolkit image for lw-patch-demo: Terraform, Ansible, Taskfile, the GitHub CLI, Bash tooling
# and the Markdown checks.
# Host-side tools (Claude Code, a terminal) run each command in a throwaway container
# from it, `docker compose run --rm toolkit <cmd>`; VS Code uses it through devcontainer.json.
# Every tool is pinned: bump a version deliberately, then rebuild.
FROM python:3.14-slim-trixie

# Bash tooling (shellcheck, shfmt), plus git and openssh-client so commits,
# pushes and Ansible's SSH connections work from inside the container.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        bash \
        ca-certificates \
        curl \
        git \
        jq \
        less \
        openssh-client \
        shellcheck \
        shfmt \
        unzip \
    && rm -rf /var/lib/apt/lists/*

# Terraform from the official release zip, checked against HashiCorp's SHA256SUMS.
# The zip avoids the HashiCorp apt repo, which keys its sources entry on an Ubuntu
# codename that Debian trixie can't supply.
ARG TERRAFORM_VERSION=1.17.2
RUN set -eux; \
    arch="$(dpkg --print-architecture)"; \
    zip="terraform_${TERRAFORM_VERSION}_linux_${arch}.zip"; \
    base="https://releases.hashicorp.com/terraform/${TERRAFORM_VERSION}"; \
    cd /tmp; \
    curl -fsSLO "${base}/${zip}"; \
    curl -fsSL "${base}/terraform_${TERRAFORM_VERSION}_SHA256SUMS" | grep " ${zip}\$" | sha256sum -c -; \
    unzip -o "${zip}" terraform -d /usr/local/bin; \
    rm "${zip}"; \
    terraform version

# GitHub CLI from the release tarball, checked against the release's checksums file.
# No credential is stored in the image or the container: .devcontainer/in-container.sh
# passes a token from the host keychain for one command at a time (docs/decisions.md DEC-6).
ARG GH_VERSION=2.103.3
RUN set -eux; \
    arch="$(dpkg --print-architecture)"; \
    dir="gh_${GH_VERSION}_linux_${arch}"; \
    base="https://github.com/cli/cli/releases/download/v${GH_VERSION}"; \
    cd /tmp; \
    curl -fsSLO "${base}/${dir}.tar.gz"; \
    curl -fsSL "${base}/gh_${GH_VERSION}_checksums.txt" | grep " ${dir}.tar.gz\$" | sha256sum -c -; \
    tar -xzf "${dir}.tar.gz"; \
    install -m 0755 "${dir}/bin/gh" /usr/local/bin/gh; \
    rm -rf "${dir}" "${dir}.tar.gz"; \
    gh --version

# Node from the official release tarball, checked against the release's SHASUMS256.txt.
# It is here only for markdownlint-cli2, which lints the Markdown in designs/ and docs/.
# Debian's nodejs is too old for current markdownlint-cli2, which needs Node 22 or later.
ARG NODE_VERSION=24.22.2
RUN set -eux; \
    case "$(dpkg --print-architecture)" in \
        amd64) arch=x64 ;; \
        arm64) arch=arm64 ;; \
        *) echo "unsupported architecture" >&2; exit 1 ;; \
    esac; \
    dir="node-v${NODE_VERSION}-linux-${arch}"; \
    base="https://nodejs.org/dist/v${NODE_VERSION}"; \
    cd /tmp; \
    curl -fsSLO "${base}/${dir}.tar.gz"; \
    curl -fsSL "${base}/SHASUMS256.txt" | grep " ${dir}.tar.gz\$" | sha256sum -c -; \
    tar -xzf "${dir}.tar.gz" -C /usr/local --strip-components=1 --no-same-owner "${dir}/bin" "${dir}/lib"; \
    rm "${dir}.tar.gz"; \
    node --version

# markdownlint-cli2, with the rules in .markdownlint-cli2.jsonc. VS Code's
# markdownlint extension reads the same file.
ARG MARKDOWNLINT_CLI2_VERSION=0.24.0
RUN npm install -g --no-fund --no-audit "markdownlint-cli2@${MARKDOWNLINT_CLI2_VERSION}" \
    && markdownlint-cli2 --help | head -n 1

# lychee from the release tarball, checked against the release's .sha256 file. It
# checks internal links and their #anchors, with the settings in lychee.toml.
ARG LYCHEE_VERSION=0.24.2
RUN set -eux; \
    case "$(dpkg --print-architecture)" in \
        amd64) arch=x86_64 ;; \
        arm64) arch=aarch64 ;; \
        *) echo "unsupported architecture" >&2; exit 1 ;; \
    esac; \
    tgz="lychee-${arch}-unknown-linux-gnu.tar.gz"; \
    base="https://github.com/lycheeverse/lychee/releases/download/lychee-v${LYCHEE_VERSION}"; \
    cd /tmp; \
    curl -fsSLO "${base}/${tgz}"; \
    curl -fsSL "${base}/${tgz}.sha256" | sha256sum -c -; \
    mkdir lychee; \
    tar -xzf "${tgz}" -C lychee; \
    install -m 0755 "$(find lychee -type f -name lychee | head -n 1)" /usr/local/bin/lychee; \
    rm -rf lychee "${tgz}"; \
    lychee --version

# Taskfile through its official installer, which verifies the release checksum.
ARG TASK_VERSION=v3.54.0
RUN sh -c "$(curl -fsSL https://taskfile.dev/install.sh)" -- -b /usr/local/bin "${TASK_VERSION}" \
    && task --version

# Ansible and its linters, pinned in requirements.txt.
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --root-user-action=ignore -r /tmp/requirements.txt \
    && rm /tmp/requirements.txt \
    && ansible --version \
    && ansible-lint --version \
    && yamllint --version

WORKDIR /workspaces/lw-patch-demo
