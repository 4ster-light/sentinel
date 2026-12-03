---
hide:
  - navigation
---

<div class="hero" markdown>
<div class="hero-copy" markdown>

<p class="kicker">Process orchestrator</p>

# Supervise any process.

<p class="lede">Start a command. Sentinel keeps it alive, rotates its logs and shows its state. No service manager and no daemon required.</p>

<div class="actions">
<a href="quickstart.md" class="md-button md-button--primary">Get started</a>
<a href="install.md" class="text-link">Install</a>
</div>

<p class="meta">Linux · macOS · Python 3.14+ · GPL-3.0-or-later</p>

</div>

<div class="terminal">
<div class="terminal-head">sentinel</div>
<div class="terminal-body"><span class="p">$</span> sentinel run worker.py
<span class="ok">started</span> worker (pid 4821)

<span class="p">$</span> sentinel list
<span class="dim">ID  NAME    PID   STATE</span>
1   worker  4821  running

<span class="p">$</span> sentinel logs worker
<span class="dim">[12:04:11]</span> worker ready</div>
</div>

</div>

## What Sentinel does

<div class="grid cards" markdown>

-   :material-console-line:{ .lg .middle } **Process control**

    ---

    Start, stop, restart and inspect a process by name or ID. Keep its logs, group and cluster together.

    [:octicons-arrow-right-24: Process guide](guide/processes.md)

-   :material-shield-lock-outline:{ .lg .middle } **Isolation**

    ---

    Run a process in a container, or bound a native process with cgroups v2 CPU, memory and PID limits.

    [:octicons-arrow-right-24: Isolation](guide/isolation.md)

-   :material-chart-timeline-variant:{ .lg .middle } **Observability**

    ---

    Read CPU and memory metrics, expose Prometheus text, run health checks and restart on failure.

    [:octicons-arrow-right-24: Metrics](guide/metrics.md)

-   :material-server-network:{ .lg .middle } **Remote control**

    ---

    Manage another host over SSH with the same commands and the same state model.

    [:octicons-arrow-right-24: Remote hosts](guide/remote.md)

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

See [Install](install.md) for every channel.

## Your first process

```bash
sentinel run "python worker.py" --name worker --restart
sentinel list
sentinel logs worker --follow
```

Sentinel keeps state in `~/.sentinel/`. The `list` and `status` commands run one restart check when the daemon is not active.
