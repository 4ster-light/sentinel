# Scope

Sentinel runs and inspects project-local commands on the current host with no service files and no privileged setup. It starts, stops, restarts, groups, logs and shows the commands that you already run in a terminal.

## Boundaries

| Job | Tool | Sentinel role |
| --- | --- | --- |
| Define project environments | Nix, devenv, direnv | Read one explicit env file when asked. |
| Boot and keep services alive | systemd, launchd | Generate a user unit with `sentinel unit systemd`. |
| Restart policy and readiness | systemd | Keep a best-effort local restart monitor while the daemon runs. |
| Isolate processes and set limits | containers, `systemd-run` | Run the command as the calling user on the host. |
| Observe history | Prometheus and exporters | Show one-shot CPU, memory and uptime in `status`. |
| Manage other hosts | SSH, Ansible, Nix deploy | None. |

## What Sentinel owns

- Starting, stopping and restarting commands on this host.
- Process groups, explicit clusters and port allocations.
- Per-process logs with size-based rotation.
- Project stacks through `sentinel up` with YAML or TOML.
- A read-only process and group view in `sentinel dashboard` and `sentinel dash`.
- A one-step handoff from a recorded process to a systemd user unit.

## What Sentinel does not own

- No daemon that survives reboot. Run `sentinel daemon start` for local restart-on-exit.
- No health checks, autoscaling or readiness probes. systemd owns those.
- No containers, cgroups, priority changes or user switching. Use a container or `systemd-run`.
- No Prometheus endpoint. Use a Prometheus exporter.
- No remote hosts. Use SSH or a configuration tool.
