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
| `sentinel daemon` | Manage the restart monitor daemon |
| `sentinel group` | Manage process groups |
| `sentinel cluster` | Manage process clusters |
| `sentinel port` | Manage port allocations |
| `sentinel startup` | Generate startup scripts |
| `sentinel metrics` | Export process metrics |
| `sentinel dashboard` | Serve a web monitoring dashboard |
| `sentinel remote` | Manage remote hosts via SSH |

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

## Startup scripts

```bash
sentinel startup systemd --name web --cwd /srv/web --restart python app.py
sentinel startup initd --name web --cwd /srv/web --user deploy -- python app.py
sentinel startup windows --name web --cwd C:\srv\web --restart python app.py
```

This page is a draft. The command reference will be generated from Typer with `mkdocs-click` before 1.0.
