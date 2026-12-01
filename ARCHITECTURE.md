# Sentinel Architecture

This document maps the codebase for contributors. For usage, see the
[README](README.md); for workflow and tooling, see
[CONTRIBUTING.md](CONTRIBUTING.md) and [AGENTS.md](AGENTS.md).

## Package layout

Three packages live under `src/`:

- **`sentinel_core`** — domain logic, no CLI dependencies. Importable and
  usable as a library.
- **`sentinel_cli`** — Typer/Rich presentation layer over `sentinel_core`.
- **`sentinel_web`** — the dashboard web layer over `sentinel_core`: FastAPI app, live event stream, control endpoints, page template, assets and process data.

The rule of thumb: anything that decides *what happens* belongs in
`sentinel_core`; anything that decides *how it looks or how it is phrased*
belongs in `sentinel_cli`; the browser-facing dashboard belongs in
`sentinel_web`.

### sentinel_core modules

| Module | Responsibility |
| ------ | --------------- |
| `models.py` | Dataclasses persisted in `state.json` (`ProcessInfo`, `GroupInfo`, `PortInfo`, `RemoteInfo`, `HealthCheckConfig`, `AutoscaleConfig`, `DockerConfig`) |
| `state_store.py` | Owns the `state.json` file: parsing, validation, atomic writes, and advisory locking |
| `registries.py` | One registry per domain section (processes, ports, groups, remotes), each mutating the store under its lock |
| `state.py` | `State` facade over the registries (stable API) plus module constants and `get_log_paths` |
| `dependencies.py` | Dependency ordering for batch start/stop, with cycle and missing-dependency detection |
| `cluster.py` | Cluster instance naming, scale ranges and resize operations |
| `autoscale.py` | Cluster autoscaling: load thresholds, hysteresis and the daemon's resize pass |
| `docker.py` | Container engine resolution and the run-line and stop-command builders for docker-backed processes |
| `cgroups.py` | cgroups v2 leaf groups and the limit files for native processes |
| `process.py` | Spawning, stopping (whole process group), restarting, priority, and batch operations |
| `restart_monitor.py` | The restart engine: a single scan pass shared by the daemon loop and the lazy CLI check |
| `health.py` | HTTP/TCP health probes and scheduling decisions |
| `logs.py` | Log rotation, tailing, following, clearing |
| `env.py` | `.env` loading, secrets file merge, and `${NAME}` reference checking |
| `metrics.py` | Metrics collection and table/JSON/Prometheus export |
| `metrics_server.py` | HTTP endpoint serving metrics in the Prometheus text format |
| `options.py` | `StartOptions` — validated start parameters, shared by CLI and tests |
| `config.py` | Configuration file discovery, strict parsing into `StartOptions`, and the `up` reconciliation |
| `format.py` | Human-readable uptime/memory formatting shared by CLI and metrics |
| `remote.py` | SSH transport for remote management |

### sentinel_web modules

| Module | Responsibility |
| ------ | --------------- |
| `app.py` | FastAPI app factory: the page, the event stream, the control endpoints and the static mount |
| `data.py` | Process rows for one refresh: metrics plus group and cluster labels |
| `events.py` | Server-sent events: one sample pass per tick feeds every connected tab |
| `templates/`, `static/` | The dashboard page template and its owned CSS/JS assets |

### sentinel_cli modules

One module per command group (`main`, `group`, `cluster`, `port`, `daemon`,
`metrics`, `remote`, `startup`), each registering a Typer sub-app in
`__init__.py`. The single-command `dashboard` and `up` modules register
their plain commands there too. `dashboard` serves the FastAPI app from
`sentinel_web`.
`common.py` holds shared helpers such as `load_state()` (constructs the state
and surfaces corruption warnings).

## State storage

Everything persists in `~/.sentinel/` (override with the `SENTINEL_STATE_DIR`
environment variable):

- `state.json` — processes, ports, groups, remotes, and `next_id`. Written
  atomically (temp file + rename).
- `state.json.lock` — advisory `flock` held by every read-modify-write
  mutation, so the daemon and CLI commands cannot lose each other's changes.
- `logs/` — per-process stdout/stderr logs with size-based rotation
  (10MB, 3 backups).
- `daemon.pid` / `daemon.log` — restart monitor PID file and rotating log.
- `state.json.corrupt-<timestamp>` — backup of an unparseable state file;
  Sentinel warns and starts from empty state rather than failing.

## Restart model

Two code paths share one engine (`check_and_restart_processes` in
`restart_monitor.py`):

- **Daemon mode**: `sentinel daemon start` spawns a detached process that
  scans every 5 seconds, runs health checks, restarts crash-flagged
  processes, and cleans up dead ones.
- **Lazy mode**: read-oriented CLI commands (`list`, `status`) run one scan
  pass inline, so restarts still happen without the daemon.

The daemon loop also applies cluster scaling policies after the restart pass
(`apply_autoscaling` in `autoscale.py`): each cluster with a policy grows or
shrinks by one instance per scan, within its recorded range.

## Process lifecycle

Processes are spawned with `shell=True` and `start_new_session=True`, which
makes each managed process the leader of its own process group. `stop`
signals the entire group so children of compound commands
(`cmd1 && cmd2`, background jobs) die with the leader. Docker-backed processes
stop through their engine's `stop` command first; the signal path stays the
fallback. Exit codes: `0` success, `1` handled failure; `sentinel remote`
passes the remote exit code through.

## Adding a command

1. Implement the behavior in `sentinel_core` (with unit tests).
2. Add a thin Typer command in `sentinel_cli` that validates input, calls the
   core function, and prints the result.
3. Register the command (sub-apps in `__init__.py`, plain commands via
   `register_main_commands`).
4. Add CLI tests under `tests/cli/` mirroring the core tests under
   `tests/core/`.
5. Document it in the README and run `nix develop -c just c`.
