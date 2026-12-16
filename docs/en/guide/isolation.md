# Isolation boundaries

Sentinel runs commands as the calling user on the host. It starts each command in a new session and signals the whole process group on stop. It does not wrap containers, write cgroup limits, change priority or switch users.

Use the table to move a removed setting to a tool that owns that job.

| Removed Sentinel setting | Replacement |
| --- | --- |
| `--docker-image`, `--docker-ports`, `--docker-volumes`, `--docker-engine` | Run the command with `docker` or `podman`, or write a container unit for systemd. |
| `--cpus`, `--memory`, `--pids-limit`, and the matching config keys | `systemd-run --user --scope -p CPUQuota=... -p MemoryMax=... -p TasksMax=...`, a systemd unit, or a container. |
| `--user`, process `user` | `systemd-run --uid=USER`, a systemd unit with `User=`, or a container. |
| `--nice`, `--ionice` | `systemd-run --nice=...` or the `Nice=` and `IOSchedulingClass=` settings of a systemd unit. |

## Container example

```bash
docker run --rm --name web -p 8080:80 nginx:alpine
```

## systemd-run example

```bash
systemd-run --user --scope --unit worker --nice=5 -p MemoryMax=512M python worker.py
```

## Sentinel still does

- Create a new session for each process.
- Signal the whole process group on stop.
- Check the PID creation time before it signals a recorded PID.
