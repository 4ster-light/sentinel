# Upgrade to 1.0

The 1.0 release freezes the command names, the configuration keys and the exit codes. This page records every removal and reduction.

## Policy

- A removal or a reduction gets an entry here before the release.
- A removed command fails as an unknown command.
- A removed option fails as an unknown option.
- A removed config key fails with a message and a replacement tool.
- The state file keeps its format. An upgrade does not need a migration. Old state loads without warnings. The removed `remotes` bucket is dropped on the next save.

## Changes

| Version | Change | Replacement |
| --- | --- | --- |
| 1.0 | Removed `sentinel startup` and its systemd, SysV and Windows templates. | `sentinel unit systemd <name>` or `--group <name>`. Write launchd or other units directly. |
| 1.0 | Removed `sentinel metrics` and the Prometheus endpoint, JSON, table and file exports. | `sentinel status` for a one-shot CPU, memory and uptime view. Use a Prometheus exporter for history. |
| 1.0 | Removed `sentinel dashboard` web server, SSE stream, control endpoints and `--host`, `--port` and `--control-token`. | `sentinel dashboard` or `sentinel dash` now shows a read-only live Rich table. Use `--refresh` or `--once`. |
| 1.0 | Removed `sentinel remote` and the `remotes` state bucket. | SSH and Ansible. |
| 1.0 | Removed container flags `--docker-image`, `--docker-ports`, `--docker-volumes`, `--docker-engine`. | Run `docker` or `podman` directly, or write a container unit. |
| 1.0 | Removed resource flags `--cpus`, `--memory`, `--pids-limit`. | `systemd-run`, a systemd unit or a container. |
| 1.0 | Removed `--user`, `--nice` and `--ionice`. | `systemd-run`, a systemd unit or a container. |
| 1.0 | Removed health check flags `--health-http`, `--health-tcp`, `--health-interval`, `--health-timeout`, `--health-failures`. | systemd readiness and watchdogs. |
| 1.0 | Removed autoscaling flags `--autoscale`, `--autoscale-cooldown`, `--autoscale-step` and `sentinel cluster autoscale`. | Manual `sentinel cluster scale <name> <N>`, or an orchestrator. |
| 1.0 | Removed config keys `user`, `health_http`, `health_tcp`, `health_interval`, `health_timeout`, `health_failures`, `autoscale`, `nice`, `ionice`, `cpus`, `memory`, `pids_limit` and `docker`. | Use the tool named in the error message. |
| 1.0 | `sentinel list` and `sentinel status` are read-only. Lazy restart is removed. | Run `sentinel daemon start` for restart-on-exit. |
| 1.0 | Health checks, autoscaling and container stop handling are removed from the daemon. | The daemon only restarts crash-flagged processes and cleans up dead records. |
| 1.0 | Removed the `sentinel_web` package and the FastAPI, uvicorn, Jinja2 and httpx dependencies. | The Rich dashboard in `sentinel_cli`. |
| 1.0 | SDist and wheel no longer contain `sentinel_web`. | None. |

## Check your setup

```bash
sentinel --help
sentinel run --help
sentinel up --config sentinel.toml
```

Run the commands that you use before the upgrade. Keep the output for a comparison.
