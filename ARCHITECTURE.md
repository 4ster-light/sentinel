# Sentinel Architecture

This document maps the codebase for contributors. For the product boundary, see
[docs/en/operations/scope.md](docs/en/operations/scope.md). For workflow rules,
see [CONTRIBUTING.md](CONTRIBUTING.md) and [AGENTS.md](AGENTS.md).

## Package layout

Two packages live under `src/`:

- **`sentinel_core`**: domain logic, no CLI dependency. Importable and usable
  as a library.
- **`sentinel_cli`**: Typer and Rich presentation layer over `sentinel_core`.
  It also holds the read-only Rich dashboard.

The rule of thumb: anything that decides *what happens* belongs in
`sentinel_core`; anything that decides *how it looks or is phrased* belongs in
`sentinel_cli`.

### sentinel_core layers

The core is a set of layers. An import points down this list only:

1. `errors`, `humanize`, `models`
2. `state`, `dependencies`
3. `process`
4. `config`, `orchestration`, `systemd`

`tests/core/test_layers.py` reads the imports and fails when a module imports
a higher layer.

| Package | Responsibility |
| --- | --- |
| `errors.py` | Shared error types: `DependencyError`, `ConfigError`, `ProcessIdentityError` |
| `humanize.py` | Human-readable uptime and memory formatting |
| `models/` | Dataclasses persisted in `state.json`: process, group and port records, plus cluster naming and scale ranges |
| `state/` | The `state.json` file: store, one registry per section, and the `State` facade |
| `process/` | Lifecycle, identity, signals, status, batch operations, environment and logs |
| `config/` | Validated start options, configuration parsing and the `up` reconciliation |
| `orchestration/` | Local restart monitor and cluster resize |
| `systemd.py` | Render systemd user units from recorded processes and groups |
| `dependencies.py` | Dependency ordering for batch start and stop |

### sentinel_cli modules

`app.py` builds the Typer root and registers every command group. `main.py`
registers the process commands. `commands/` holds one module per command
group: `run`, `control`, `inspect`, `clean`, `group`, `cluster`, `port`,
`daemon`, `dashboard`, `unit`, `up` and `version`. `common.py` holds shared helpers such
as `load_state()`.

### Tests

`tests/` mirrors the package tree. `tests/core/<package>/` holds the unit
tests for one core package. `tests/cli/commands/` holds the CLI tests.
`tests/integration/` holds the tests that need a daemon process.
`tests/support/` holds helpers and the legacy state fixture.

## State storage

Everything persists in `~/.sentinel/` (override with the `SENTINEL_STATE_DIR`
environment variable):

- `state.json` - processes, ports, groups and `next_id`. Written atomically
  (temp file and rename).
- `state.json.lock` - advisory `flock` held by every read-modify-write
  mutation, so the daemon and CLI commands cannot lose each other's changes.
- `logs/` - per-process stdout and stderr logs with size-based rotation
  (10MB, 3 backups).
- `daemon.pid` / `daemon.log` - restart monitor PID file and rotating log.
- `state.json.corrupt-<timestamp>` - backup of an unparseable state file;
  Sentinel warns and starts from empty state rather than failing.

Old state files load without a migration. The store ignores removed process
fields and drops the removed `remotes` bucket on the next save.

## Restart model

`sentinel daemon start` spawns a detached process that runs the restart
monitor in `orchestration/restart.py`. It scans every 5 seconds, rotates logs,
restarts processes that have the restart flag and cleans up dead records for
other processes. It does not run health checks or autoscaling. `list` and
`status` are read-only and do not run a scan.

The restart flag is best-effort local supervision. Boot, readiness and restart
policy for long-lived services belong to systemd. `systemd.py` and
`sentinel unit systemd` generate the user unit for that handoff without
installing it.

## Process lifecycle

Processes are spawned with `shell=True` and `start_new_session=True`, which
makes each managed process the leader of its own process group. `stop`
signals the entire group so children of compound commands (`cmd1 && cmd2`,
background jobs) die with the leader. Sentinel keeps process-group signalling
and PID-reuse checks. It does not wrap containers, write cgroups, change
process priority or switch users.

Exit codes: `0` success, `1` handled failure.

## Adding a command

1. Implement the behavior in the matching `sentinel_core` package (with unit
   tests).
2. Add a thin Typer command in `sentinel_cli/commands/` that validates input,
   calls the core function, and prints the result.
3. Register the command in `app.py` or in `main.py`.
4. Add CLI tests under `tests/cli/commands/` and core tests under
   `tests/core/<package>/`.
5. Document it in the README and run `nix develop -c just c`.
