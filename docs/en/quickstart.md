# Quick start

This page starts one process and shows the commands you use every day.

## 1. Install

```bash
uv tool install sentinel-pm
```

Other channels: [Install](install.md).

## 2. Start a process

```bash
sentinel run "python worker.py" --name worker
```

- `--name` gives the process a stable name. Later commands accept the name or the numeric ID.
- Without `--name`, Sentinel derives the name from the command.
- Add `--restart` and run `sentinel daemon start` when the local monitor must restart the process after exit.

The command starts in the background. Sentinel records the PID, the command, the working directory and the log paths.

## 3. Inspect it

```bash
sentinel list
sentinel status worker
sentinel dashboard
```

`sentinel list` shows every managed process and its state. `sentinel status worker` shows the PID, status, CPU, memory, uptime, restart flag, group, dependencies, working directory, command and log paths. `sentinel dashboard` and `sentinel dash` show a read-only live table.

## 4. Read the logs

```bash
sentinel logs worker
sentinel logs worker --follow
```

The default is the last 50 lines. `--follow` streams new lines until you press `Ctrl+C`.

## 5. Stop and start it

```bash
sentinel stop worker
sentinel restart worker
```

`sentinel stop` sends `SIGTERM` to the process group. Use `--force` to send `SIGKILL`.

## 6. Use a configuration file

`sentinel up` starts every process from one file. Sentinel looks for `sentinel.toml`, `sentinel.yaml` and `sentinel.yml` in the current directory.

```toml
[processes.db]
cmd = "postgres -D /srv/db"
restart = true

[processes.web]
cmd = "python app.py"
depends_on = ["db"]
group = "api"
```

```bash
sentinel up
```

See [Configuration](reference/config.md) for every key.

## 7. Delegate to systemd

When a process must survive logout or reboot, print a systemd user unit:

```bash
sentinel unit systemd web
```

Stop the Sentinel-managed instance first, then follow the printed `systemctl --user` steps. See [systemd handoff](guide/systemd.md).

## Boundaries

- Use Nix, devenv or direnv to define environments.
- Use containers or `systemd-run` for isolation, limits and alternate users.
- Use systemd for boot, long-lived supervision, restart policy and readiness.
- Use Prometheus for history and dashboards.

See [Scope](operations/scope.md) for the full boundary.

## Next steps

- [Processes](guide/processes.md)
- [Clusters](guide/clusters.md)
- [Dashboard](guide/dashboard.md)
- [systemd handoff](guide/systemd.md)
- [Isolation boundaries](guide/isolation.md)
