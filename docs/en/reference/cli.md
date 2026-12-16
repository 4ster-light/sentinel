# CLI reference

| Command | Description |
| --- | --- |
| `sentinel run` | Start a background process |
| `sentinel list` | List all managed processes |
| `sentinel status` | Show detailed status of a process |
| `sentinel stop` | Stop a running process |
| `sentinel restart` | Restart a process |
| `sentinel logs` | View process logs |
| `sentinel clean` | Remove dead processes from state |
| `sentinel stopall` | Stop all managed processes |
| `sentinel startall` | Start all stopped processes |
| `sentinel restartall` | Restart all managed processes |
| `sentinel up` | Start a stack from a config file |
| `sentinel daemon` | Manage the local restart monitor |
| `sentinel group` | Manage process groups |
| `sentinel cluster` | Manage process clusters |
| `sentinel port` | Manage port allocations |
| `sentinel dashboard` / `sentinel dash` | Show the read-only live process table |
| `sentinel unit` | Generate delegation units from recorded processes |

Run `sentinel <command> --help` for the options of one command.

## Ports

```bash
sentinel port allocate
sentinel port allocate --port 8000
sentinel port allocate --name myapp
sentinel port list
sentinel port free 8000
```

## Daemon

```bash
sentinel daemon start
sentinel daemon status
sentinel daemon stop
```

The daemon restarts processes with the restart flag and cleans up dead records. It does not start on boot.

## Dashboard

```bash
sentinel dashboard
sentinel dash
sentinel dashboard --refresh 5
sentinel dashboard --once
```

The view is read-only.

## systemd handoff

```bash
sentinel unit systemd api
sentinel unit systemd --group web
```

The command prints a unit and the `systemctl --user` steps. It does not install the unit.

This page is a draft. The full command reference is generated from Typer in [CLI (generated)](cli-generated.md).
