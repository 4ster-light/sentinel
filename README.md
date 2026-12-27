# Sentinel

[![Release](https://img.shields.io/github/v/release/4ster-light/sentinel?sort=semver&label=release&color=2f6f4e&style=flat-square&logo=github)](https://github.com/4ster-light/sentinel/releases/latest)
[![PyPI](https://img.shields.io/pypi/v/sentinel-pm?label=pypi&style=flat-square&logo=pypi&logoColor=white)](https://pypi.org/project/sentinel-pm/)
[![Nix flake](https://img.shields.io/badge/Nix-flake-5277C3?logo=nixos&logoColor=white&style=flat-square)](flake.nix)
[![COPR](https://img.shields.io/badge/Fedora-COPR-3c6eb4?logo=fedora&logoColor=white&style=flat-square)](https://copr.fedorainfracloud.org/coprs/4ster-light/sentinel-pm)
[![Linux](https://img.shields.io/badge/platform-Linux-teal?style=flat-square&logo=linux&logoColor=white)](#installation)
[![macOS](https://img.shields.io/badge/platform-macOS-teal?style=flat-square&logo=apple&logoColor=white)](#installation)

[![CI](https://img.shields.io/github/actions/workflow/status/4ster-light/sentinel/ci.yml?label=CI&style=flat-square&logo=githubactions&logoColor=white)](https://github.com/4ster-light/sentinel/actions/workflows/ci.yml)
[![COPR build](https://img.shields.io/copr/build/4ster-light/sentinel-pm/sentinel-pm?label=COPR&style=flat-square&logo=fedora&logoColor=white)](https://copr.fedorainfracloud.org/coprs/4ster-light/sentinel-pm/builds/)
[![Python 3.14+](https://img.shields.io/badge/python-3.14%2B-3776AB?logo=python&logoColor=white&style=flat-square)](https://www.python.org/downloads/)

[![Sponsor](https://img.shields.io/badge/Sponsor-GitHub%20Sponsors-EA4AAA?logo=githubsponsors&logoColor=white&style=flat-square)](https://github.com/sponsors/4ster-light)
[![License: GPLv3](https://img.shields.io/badge/license-GPLv3-red?style=flat-square&logo=gnu&logoColor=white)](LICENSE)

A lightweight, language-agnostic, local process runner for developers and DevOps. Start background commands on your host, read rotated stdout and stderr logs, organize processes into groups and clusters, and print a systemd user unit when a process needs to persist.

## Table of Contents

- [Features](#features)
- [Boundaries](#boundaries)
- [Installation](#installation)
  - [Fedora (COPR)](#fedora-copr)
  - [Nix](#nix)
  - [PyPI](#pypi)
  - [From source](#from-source)
- [Commands](#commands)
- [Quick start](#quick-start)
  - [Run options](#run-options)
- [Restart on exit](#restart-on-exit)
- [Logs](#logs)
- [Groups](#groups)
- [Clusters](#clusters)
- [Ports](#ports)
- [Stacks with `sentinel up`](#stacks-with-sentinel-up)
  - [Configuration keys](#configuration-keys)
- [Dashboard](#dashboard)
- [systemd handoff](#systemd-handoff)
- [Isolation boundaries](#isolation-boundaries)
- [State](#state)
- [Development](#development)
- [Documentation](#documentation)
- [License](#license)
- [Sponsor](#sponsor)

## Features

- Start, stop, restart and inspect background processes by name or ID with process-group termination
- Size-based log rotation for separate stdout and stderr streams
- Read-only `list`, `status` and live Rich terminal dashboard (`dashboard` / `dash`)
- Process groups with shared environment variables and env files
- Explicit process clusters with manual scaling (`--scale MIN-MAX`, `cluster scale`)
- Multi-service stacks from TOML or YAML (`sentinel up`) with `depends_on` ordering and `secrets_file` references
- Local port allocation and tracking (`sentinel port`)
- Best-effort local restart-on-exit monitor (`sentinel daemon`)
- One-step systemd user unit and group target generation (`sentinel unit systemd`)
- Persistent atomic state in `~/.sentinel/` without service files or root privileges

## Boundaries

| Job | Tool | Sentinel role |
| --- | --- | --- |
| Define project environments | Nix, devenv, direnv | Read one explicit env file when asked. |
| Boot and keep services alive | systemd, launchd | Generate a user unit with `sentinel unit systemd`. |
| Restart policy and readiness | systemd | Keep a best-effort local restart monitor while the daemon runs. |
| Isolate processes and set limits | containers, `systemd-run` | Run the command as the calling user on the host. |
| Observe history | Prometheus and exporters | Show one-shot CPU, memory and uptime in `status`. |
| Manage other hosts | SSH, Ansible, Nix deploy | None. |

Sentinel does not write service files, start a web server, export Prometheus metrics, manage remote hosts or run as root. When a process must leave Sentinel, `sentinel unit systemd` prints a systemd user unit and the `systemctl` steps in one command.

## Installation

| Your situation | Recommended | What you get |
| --- | --- | --- |
| Fedora 44, 45 or rawhide | Fedora (COPR) | Native package, updated by `dnf`, dependencies from the distribution |
| NixOS or Nix | Nix | Flake package and dev shell, no system Python needed |
| Linux or macOS with Python 3.14+ | PyPI | Isolated tool install |
| Tracking `main` | From source | Latest unreleased changes |

### Fedora (COPR)

```bash
sudo dnf copr enable 4ster-light/sentinel-pm
sudo dnf install sentinel-pm
```

Packaging for the official Fedora repositories is planned for a future release.

### Nix

```bash
nix profile add github:4ster-light/sentinel
```

On NixOS, add the flake to your system configuration. Packaging in `nixpkgs`, along with NixOS, Home Manager and overlay modules, is planned for a future release.

### PyPI

```bash
uv tool install sentinel-pm
```

Or with `pip`:

```bash
pip install sentinel-pm
```

### From source

With `uv`:

```bash
uv tool install git+https://github.com/4ster-light/sentinel
```

Or with `pip`:

```bash
pip install git+https://github.com/4ster-light/sentinel
```

## Commands

| Command | Purpose |
| --- | --- |
| `sentinel run` | Start a background process |
| `sentinel list` | List managed processes |
| `sentinel status` | Show one process |
| `sentinel stop` | Stop a process or its process group |
| `sentinel restart` | Restart a process with its recorded settings |
| `sentinel logs` | Show, follow or clear logs |
| `sentinel clean` | Remove dead records |
| `sentinel stopall` | Stop all managed processes |
| `sentinel startall` | Start all recorded processes |
| `sentinel restartall` | Restart all recorded processes |
| `sentinel up` | Start a stack from YAML or TOML |
| `sentinel daemon` | Start, stop or inspect the local restart monitor |
| `sentinel group` | Create and control groups |
| `sentinel cluster` | List and scale explicit clusters |
| `sentinel port` | Allocate, list and free ports |
| `sentinel dashboard`, `sentinel dash` | Show the read-only live process table |
| `sentinel unit` | Generate a systemd user unit |
| `sentinel version` | Show the installed Sentinel version (`--version`, `-V`) |

Run `sentinel <command> --help` for every option.

## Quick start

```bash
sentinel run "python worker.py" --name worker
sentinel list
sentinel status worker
sentinel logs worker --follow
sentinel stop worker
```

`--name` gives the process a stable name. Without it, Sentinel derives the name from the command. `stop` sends `SIGTERM` to the process group. Use `--force` for `SIGKILL`.

### Run options

| Option | Meaning |
| --- | --- |
| `--name`, `-n` | Process name |
| `--restart`, `-r` | Ask the local monitor to restart the process after exit |
| `--group`, `-g` | Existing process group |
| `--env-file`, `-e` | Explicit environment file |
| `--cwd` | Working directory |
| `--startup-timeout`, `-S` | Fail if the process exits during the initial wait |
| `--instances`, `-c` | Start N instances |
| `--scale` | Start a cluster in a range, for example `2-4` |
| `--depends-on`, `-d` | Start after another process is running |
| `--shell` | Read one argument as a shell command line |
| `--literal` | Read one argument as an executable path |

`list` and `status` are read-only. They do not restart a process or change the state file.

## Restart on exit

`--restart` is best-effort local supervision while the monitor runs:

```bash
sentinel daemon start
sentinel daemon status
sentinel daemon stop
```

The daemon scans every 5 seconds, restarts processes that have the restart flag and cleans up dead records for other processes. It does not start on boot. It does not run health checks or autoscaling. Use `sentinel unit systemd` when systemd must own restart policy.

## Logs

Sentinel writes stdout and stderr to separate files under `~/.sentinel/logs/`.

```bash
sentinel logs worker
sentinel logs worker --lines 100
sentinel logs worker --follow
sentinel logs worker --stream stdout
sentinel logs worker --stream stderr
sentinel logs worker --clear
```

Logs rotate at 10 MB with three backups per stream. A restart appends to the same file.

## Groups

```bash
sentinel group create workers
sentinel group add workers 1
sentinel group list
sentinel group start workers
sentinel group stop workers
sentinel group restart workers
sentinel group delete workers --with-processes
```

A group carries environment variables and an env file. See `sentinel group --help`.

## Clusters

```bash
sentinel run "python worker.py" --name web --scale 2-5
sentinel cluster list
sentinel cluster scale web 4
sentinel cluster scale web 2
```

`--scale` takes `N` or `MIN-MAX`. The maximum is 64. Manual `cluster scale` grows or shrinks the cluster within the recorded range. Sentinel does not scale clusters automatically. Use an external orchestrator for autoscaling.

## Ports

```bash
sentinel port allocate
sentinel port allocate --port 8000
sentinel port allocate --name myapp
sentinel port list
sentinel port free 8000
```

## Stacks with `sentinel up`

`sentinel up` reads `sentinel.toml`, `sentinel.yaml` or `sentinel.yml` in the current directory, or a file from `--config`.

```toml
secrets_file = "secrets.env"

[processes.db]
cmd = "postgres -D /srv/db"
restart = true

[processes.web]
cmd = "python app.py"
env_file = ".env"
cwd = "/srv/app"
depends_on = ["db"]
group = "api"
```

### Configuration keys

| Key | Type | Meaning |
| --- | --- | --- |
| `cmd` | string | Command to run. Required. |
| `restart` | bool | Restart after exit while the local monitor runs. |
| `group` | string | Process group. |
| `env_file` | string | Explicit environment file. |
| `cwd` | string | Working directory. |
| `startup_timeout` | number | Startup timeout in seconds. |
| `instances` | int | Fixed instance count. |
| `scale` | string | Cluster range, `N` or `MIN-MAX`. |
| `depends_on` | list | Process names that must run first. |

A top-level `secrets_file` names an env file. Its values join the environment of every process in the file. The state file keeps the reference, not the value.

Removed keys fail with a message that names the replacement tool. See [Upgrade to 1.0](https://4ster-light.github.io/sentinel/latest/operations/upgrade/).

## Dashboard

```bash
sentinel dashboard
sentinel dash
sentinel dashboard --refresh 5
sentinel dashboard --once
```

The view is a read-only Rich table of processes and groups. It does not open a network port. Use `--once` or a pipe to print one snapshot.

## systemd handoff

```bash
sentinel unit systemd api
sentinel unit systemd --group web
```

The command reads a recorded process and prints a systemd user unit with `ExecStart`, `WorkingDirectory`, `EnvironmentFile`, process-group stop settings and journal output. It also prints the `systemctl --user` steps and warns you to stop the Sentinel-managed instance first.

The command generates text only. It does not install the unit or write to systemd directories. A group handoff prints one template unit and a target. It fails with a clear message when group members use different commands or launch settings.

## Isolation boundaries

Sentinel runs commands as the calling user on the host. For containers use `docker` or `podman`. For CPU, memory, process count, alternate users and priority use `systemd-run` or a systemd unit.

## State

State lives in `~/.sentinel/` (override with `SENTINEL_STATE_DIR`):

- `state.json` - processes, ports, groups and `next_id`.
- `state.json.lock` - advisory lock for state changes.
- `logs/` - per-process stdout and stderr logs.
- `daemon.pid` / `daemon.log` - restart monitor PID file and rotating log.

Old state files load without a migration. Removed fields are ignored and the removed `remotes` bucket is dropped on the next save.

## Development

The Nix flake is the source of truth for development, tests and CI.

```bash
nix develop
just test
just check
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for workflow rules and [ARCHITECTURE.md](ARCHITECTURE.md) for the code map.

## Documentation

Full documentation is hosted at [4ster-light.github.io/sentinel](https://4ster-light.github.io/sentinel/):

- [Quick start](https://4ster-light.github.io/sentinel/latest/quickstart/)
- [Tutorial: Run a local stack](https://4ster-light.github.io/sentinel/latest/tutorials/local-stack/)
- [Tutorial: Move a service to systemd](https://4ster-light.github.io/sentinel/latest/tutorials/systemd-handoff/)
- [Scope](https://4ster-light.github.io/sentinel/latest/operations/scope/)
- [Upgrade to 1.0](https://4ster-light.github.io/sentinel/latest/operations/upgrade/)
- [Processes](https://4ster-light.github.io/sentinel/latest/guide/processes/)
- [Dashboard](https://4ster-light.github.io/sentinel/latest/guide/dashboard/)
- [systemd handoff](https://4ster-light.github.io/sentinel/latest/guide/systemd/)
- [Isolation boundaries](https://4ster-light.github.io/sentinel/latest/guide/isolation/)
- [Configuration](https://4ster-light.github.io/sentinel/latest/reference/config/)
- [CLI reference](https://4ster-light.github.io/sentinel/latest/reference/cli/)

## License

[![License: GPLv3](https://img.shields.io/badge/license-GPLv3-red?style=flat-square&logo=gnu&logoColor=white)](LICENSE)

GPL-3.0-or-later. See [LICENSE](LICENSE).

## Sponsor

Consider sponsoring if you like this project:

[![Sponsor](https://img.shields.io/badge/Sponsor-GitHub%20Sponsors-EA4AAA?logo=githubsponsors&logoColor=white&style=flat-square)](https://github.com/sponsors/4ster-light)
