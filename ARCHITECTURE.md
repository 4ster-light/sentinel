# Sentinel Architecture

This document maps the codebase for contributors. For usage, see the
[README](README.md); for workflow and tooling, see
[CONTRIBUTING.md](CONTRIBUTING.md) and [AGENTS.md](AGENTS.md).

## Package layout

Three packages live under `src/`:

- **`sentinel_core`**: domain logic, no CLI dependencies. Importable and
  usable as a library.
- **`sentinel_cli`**: Typer/Rich presentation layer over `sentinel_core`.
- **`sentinel_web`**: the dashboard web layer over `sentinel_core`. It holds
  the FastAPI app, the live event stream, the control endpoints, the page
  template, the assets and the process data.

The rule of thumb: anything that decides *what happens* belongs in
`sentinel_core`; anything that decides *how it looks or how it is phrased*
belongs in `sentinel_cli`; the browser-facing dashboard belongs in
`sentinel_web`.

### sentinel_core layers

The core is a set of layers. An import points down this list only:

1. `errors`, `humanize`, `models`
2. `state`, `isolation`, `dependencies`
3. `process`
4. `config`, `metrics`, `orchestration`, `remote`

`tests/core/test_layers.py` reads the imports and fails when a module imports
a higher layer.

| Package | Responsibility |
| ------- | -------------- |
| `errors.py` | Shared error types: `DependencyError`, `ConfigError`, `ProcessIdentityError` |
| `humanize.py` | Human-readable uptime and memory formatting |
| `models/` | Dataclasses persisted in `state.json`: process, group, port, remote and policy records, plus cluster naming and scale ranges |
| `state/` | The `state.json` file: store, one registry per section, and the `State` facade |
| `isolation/` | cgroups v2 limits and the container engine backends |
| `process/` | Lifecycle, identity, priority, signals, container stop, status, batch operations, environment and logs |
| `config/` | Validated start options, configuration parsing and the `up` reconciliation |
| `orchestration/` | Restart engine, autoscale policy, cluster resize and health checks |
| `metrics/` | Metrics collection, table, JSON and Prometheus export, and the metrics server |
| `dependencies.py` | Dependency ordering for batch start and stop |
| `remote.py` | SSH transport for remote management |

### sentinel_cli modules

`app.py` builds the Typer root and registers every command group. `main.py`
registers the process commands. `commands/` holds one module per command
group: `run`, `control`, `inspect`, `clean`, `group`, `cluster`, `port`,
`daemon`, `metrics`, `remote`, `startup`, `dashboard` and `up`. `lazy.py`
runs the shared restart check. `common.py` holds shared helpers such as
`load_state()`.

### Tests

`tests/` mirrors the package tree. `tests/core/<package>/` holds the unit
tests for one core package. `tests/cli/commands/` holds the CLI tests.
`tests/web/` holds the dashboard tests. `tests/integration/` holds the tests
that need a live engine, a daemon process or a real SSH session.
`tests/support/` holds helpers and the golden files.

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
`orchestration/restart.py`):

- **Daemon mode**: `sentinel daemon start` spawns a detached process that
  scans every 5 seconds, runs health checks, restarts crash-flagged
  processes, and cleans up dead ones.
- **Lazy mode**: read-oriented CLI commands (`list`, `status`) run one scan
  pass inline, so restarts still happen without the daemon.

The daemon loop also applies cluster scaling policies after the restart pass
(`apply_autoscaling` in `orchestration/autoscale.py`): each cluster with a policy grows or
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

1. Implement the behavior in the matching `sentinel_core` package (with unit
   tests).
2. Add a thin Typer command in `sentinel_cli/commands/` that validates input,
   calls the core function, and prints the result.
3. Register the command in `app.py` or in `main.py`.
4. Add CLI tests under `tests/cli/commands/` and core tests under
   `tests/core/<package>/`.
5. Document it in the README and run `nix develop -c just c`.
