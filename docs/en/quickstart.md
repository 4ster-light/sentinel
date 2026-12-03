# Quick start

This page starts one process and shows the commands you use every day.

## 1. Install

```bash
uv tool install sentinel-pm
```

Other channels: [Install](install.md).

## 2. Start a process

```bash
sentinel run "python worker.py" --name worker --restart
```

- `--name` gives the process a stable name. Later commands accept the name or the numeric ID.
- `--restart` enables the restart policy. Sentinel restarts the process after it exits.
- Without `--name`, Sentinel derives the name from the command.

The command starts in the background. Sentinel records the PID, the command, the working directory and the log paths.

## 3. Inspect it

```bash
sentinel list
sentinel status worker
```

`sentinel list` shows every managed process and its state. `sentinel status worker` shows the PID, the uptime, CPU and memory, the group, the cluster and the health check result.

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
health_http = "http://localhost:8000/health"
depends_on = ["db"]
group = "api"
```

```bash
sentinel up
```

See [Configuration](reference/config.md) for every key.

## Next steps

- [Processes](guide/processes.md)
- [Clusters](guide/clusters.md)
- [Isolation](guide/isolation.md)
- [Metrics](guide/metrics.md)
