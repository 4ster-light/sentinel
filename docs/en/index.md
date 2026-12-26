---
hide:
  - navigation
---

<div class="hero" markdown>
<div class="hero-copy" markdown>

<p class="kicker">Sentinel</p>

# A language-agnostic local process runner.

<p class="lede">Start background commands on your host, read rotated stdout and stderr logs, organize processes into groups and clusters, and print a systemd user unit when a process needs to persist.</p>

<div class="actions">
<a href="quickstart.md" class="md-button md-button--primary">Get started</a>
<a href="tutorials/local-stack.md" class="text-link">Tutorials</a>
<a href="install.md" class="text-link">Install</a>
</div>

<p class="meta">Linux · macOS · Python 3.14+ · GPL-3.0-or-later</p>

</div>

<div class="terminal">
<div class="terminal-head">sentinel</div>
<div class="terminal-body"><span class="p">$</span> sentinel run "python worker.py" -n worker
<span class="ok">✓ Started</span> worker (id: 1, pid: 4821)

<span class="p">$</span> sentinel list
<span class="dim">ID  NAME    PID   STATUS</span>
1   worker  4821  running

<span class="p">$</span> sentinel logs worker
<span class="dim">[12:04:11]</span> worker ready</div>
</div>

</div>

## What Sentinel does

<div class="grid cards" markdown>

-   :material-console-line:{ .lg .middle } **Process control**

    ---

    Start, stop, restart and inspect a command by name or ID. Keep logs, groups and clusters in one local state.

    [:octicons-arrow-right-24: Process guide](guide/processes.md)

-   :material-monitor-dashboard:{ .lg .middle } **Live view**

    ---

    Watch processes and groups in a read-only Rich table with `sentinel dashboard` or `sentinel dash`.

    [:octicons-arrow-right-24: Dashboard](guide/dashboard.md)

-   :material-lan-connect:{ .lg .middle } **systemd handoff**

    ---

    Generate a systemd user unit from a recorded process and print the `systemctl` steps.

    [:octicons-arrow-right-24: systemd handoff](guide/systemd.md)

-   :material-border-outside:{ .lg .middle } **Clear boundaries**

    ---

    Use Nix or devenv for environments, containers or `systemd-run` for isolation and Prometheus for history.

    [:octicons-arrow-right-24: Scope](operations/scope.md)

</div>

## Install

=== "Fedora"

    ```bash
    sudo dnf copr enable 4ster-light/sentinel-pm
    sudo dnf install sentinel-pm
    ```

=== "Nix"

    ```bash
    nix profile add github:4ster-light/sentinel
    ```

=== "PyPI"

    ```bash
    uv tool install sentinel-pm
    ```

=== "From source"

    ```bash
    uv tool install git+https://github.com/4ster-light/sentinel
    ```

    Or with `pip`:

    ```bash
    pip install git+https://github.com/4ster-light/sentinel
    ```

See [Install](install.md) for every channel and planned distribution packages.

## Your first process

```bash
sentinel run "python worker.py" --name worker
sentinel list
sentinel logs worker --follow
```

Sentinel keeps state in `~/.sentinel/`. `list` and `status` are read-only. To restart a process after exit, run `sentinel daemon start`. For boot and long-lived services, use `sentinel unit systemd`.
