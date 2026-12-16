# Processes

Sentinel starts each process in a new session. The process becomes the leader of its own process group. A stop signal reaches the group, including the children of a compound command.

## Start a process

```bash
sentinel run "python worker.py" --name worker --restart
```

| Option | Effect |
| --- | --- |
| `--name` | Stable name for later commands. Sentinel derives a name from the command without it. |
| `--restart` | Ask the local restart monitor to restart the process after it exits. |
| `--cwd` | Working directory. |
| `--env-file` | Load environment variables from a file. |
| `--depends-on` | Start after another process is running. |
| `--group` | Add the process to a group. |
| `--instances` | Start N instances with derived names. |
| `--scale` | Start a cluster in a range, for example `2-5`. |
| `--startup-timeout` | Fail when the process exits during the initial launch wait. |

`sentinel run --help` shows every option.

## Inspect a process

```bash
sentinel list
sentinel status worker
```

`list` shows the ID, name, PID, state, CPU, memory, uptime, restart flag, group and command. `status worker` shows the command, working directory, uptime, group, dependencies, cluster fields and log paths.

`list` and `status` are read-only. They do not restart a process or change the state file.

## Stop and restart

```bash
sentinel stop worker
sentinel stop worker --force
sentinel restart worker
```

`stop` sends `SIGTERM` to the process group. `--force` sends `SIGKILL`. `restart` stops the process and starts it again with the recorded settings.

## Restart on exit

`--restart` is best-effort local supervision. Start the monitor to enable it:

```bash
sentinel daemon start
sentinel daemon status
sentinel daemon stop
```

The daemon restarts processes that have the restart flag and cleans up dead records for other processes. It does not start on boot. Use `sentinel unit systemd` when systemd must own restart policy.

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

## Delegation

Use `sentinel unit systemd <name>` to turn a recorded process into a systemd user unit. For limits, isolation and alternate users, use `systemd-run` or a container. See [Isolation boundaries](isolation.md) and [systemd handoff](systemd.md).
