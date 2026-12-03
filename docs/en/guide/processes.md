# Processes

Sentinel starts each process in a new session. The process becomes the leader of its own process group. A stop signal reaches the group, including the children of a compound command.

## Start a process

```bash
sentinel run "python worker.py" --name worker --restart
```

| Option | Effect |
| --- | --- |
| `--name` | Stable name for later commands. Sentinel derives a name from the command without it. |
| `--restart` | Restart the process after it exits. |
| `--cwd` | Working directory. |
| `--env-file` | Load environment variables from a file. |
| `--user` | Run as a system user, by name or UID. |
| `--health-http` | HTTP health check. |
| `--health-tcp` | TCP health check. |
| `--depends-on` | Start after another process is running. |
| `--group` | Add the process to a group. |
| `--instances` | Start N instances with derived names. |
| `--scale` | Start a cluster in a range, for example `2-5`. |

`sentinel run --help` shows every option.

## Inspect a process

```bash
sentinel list
sentinel status worker
```

`list` shows the ID, name, PID, state, CPU, memory and group. `status worker` shows the command, working directory, uptime, health check result and cluster fields.

## Stop and restart

```bash
sentinel stop worker
sentinel stop worker --force
sentinel restart worker
```

`stop` sends `SIGTERM` to the process group. `--force` sends `SIGKILL`. `restart` stops the process and starts it again with the recorded settings.

## Groups

```bash
sentinel group create workers
sentinel group add workers 1
sentinel group list
sentinel group start workers
sentinel group stop workers
sentinel group delete workers --with-processes
```

A group carries environment variables and an env file. Every process in the group inherits them.

## Batch operations

```bash
sentinel stopall
sentinel startall
sentinel restartall
sentinel clean
```

`clean` removes dead processes from the state file.

## Health checks

```bash
sentinel run "python app.py" --name api --restart \
  --health-http http://localhost:8000/health \
  --health-interval 10 --health-timeout 2 --health-failures 3
```

A failed check marks the process for restart. The restart needs `--restart`. The daemon runs checks every 5 seconds. Without the daemon, `list` and `status` run one check.
