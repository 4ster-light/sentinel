# Processes

Sentinel starts each process in a new session. The process becomes the leader of its own process group. A stop signal reaches the group, including the children of a compound command.

## Start a process

```bash
sentinel run "python worker.py" --name worker --restart
```

| Option | Effect |
| --- | --- |
| `--name`, `-n` | Stable name for later commands. Sentinel derives a name from the command when omitted. |
| `--restart`, `-r` | Ask the local restart monitor to restart the process after it exits. |
| `--cwd` | Working directory for the process. |
| `--env-file`, `-e` | Load environment variables from a file. |
| `--depends-on`, `-d` | Start only after another recorded process is running. Repeat the option for multiple dependencies. |
| `--group`, `-g` | Add the process to an existing group. |
| `--instances`, `-c` | Start N instances with derived names (`<name>-1`, `<name>-2`, and so on). |
| `--scale` | Start a cluster in a range, for example `2-5`. |
| `--startup-timeout`, `-S` | Wait up to this many seconds after launch and fail when the process exits during that window. |
| `--shell` | Read one command argument as a shell command line. |
| `--literal` | Read one command argument as a literal executable path. |

When you pass one command string, Sentinel runs it through a shell unless you pass `--literal`. When you pass multiple arguments (for example after `--`), Sentinel joins them directly without shell expansion.

`sentinel run --help` shows every option.

## Inspect a process

```bash
sentinel list
sentinel status worker
```

`list` shows the ID, name, PID, state, CPU, memory, uptime, restart flag, group and command. `status worker` shows the PID, status, CPU, memory, uptime, restart flag, group, dependencies, working directory, command and log paths.

`list` and `status` are read-only. They do not restart a process or change the state file.

## Environment variables

Sentinel merges environment variables in this order, from lowest priority to highest priority:

1. The current shell environment.
2. `~/.sentinel/.env` and `./.env` when those files exist.
3. Group environment variables (`--env KEY=VALUE` on `sentinel group create`).
4. The group environment file (`--env-file` on `sentinel group create`).
5. The process environment file (`--env-file` on `sentinel run` or `env_file` in a config file).
6. The secrets file (`secrets_file` in a config file).

Later sources override earlier values for the same key.

## State directory

Sentinel stores `state.json`, lock files, `daemon.pid`, `daemon.log` and process logs in `~/.sentinel/`. Set `SENTINEL_STATE_DIR` to isolate state in another directory.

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
