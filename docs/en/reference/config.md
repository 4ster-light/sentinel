# Configuration

`sentinel up` starts every process defined in one file. Sentinel looks for `sentinel.toml`, then `sentinel.yaml`, then `sentinel.yml` in the current directory. Pass `--config FILE` (or `-c FILE`) to load a specific file.

Every process lives under `[processes.<name>]` in TOML or under `processes.<name>` in YAML. The table key names the process. A `name` key inside a process table is rejected.

## Top-level keys

| Key | Type | Meaning |
| --- | --- | --- |
| `processes` | table | Required mapping of process names to process tables. Must define at least one process. |
| `secrets_file` | string | Optional path to an env-format secrets file shared by all processes in the config. |

## Process keys

| Key | Type | Meaning |
| --- | --- | --- |
| `cmd` | string | Command to run. Required. |
| `restart` | bool | Restart after exit while the local monitor runs. |
| `group` | string | Process group. Sentinel creates the group automatically if it does not exist. |
| `env_file` | string | Explicit environment file. |
| `cwd` | string | Working directory. |
| `startup_timeout` | number | Startup timeout in seconds. Must be greater than 0. |
| `instances` | int | Fixed instance count (1 to 64). |
| `scale` | string | Cluster range, `N` or `MIN-MAX` (1 to 64). Cannot be combined with `instances`. |
| `depends_on` | list | Process names that must be running before this process starts. |

Removed keys such as `user`, `health_http`, `autoscale`, `nice`, `cpus` or `docker` fail validation with a message that names the replacement tool. See [Upgrade to 1.0](../operations/upgrade.md).

## How `sentinel up` behaves

- **Dependency ordering:** Sentinel sorts processes topologically using `depends_on`. Circular dependencies and missing dependencies fail before any process starts.
- **Idempotency:** If a process in the file is already recorded with the same command and is running, Sentinel skips it and reports it as already running. If it is recorded and stopped, Sentinel starts it again.
- **Command conflicts:** If a process name is already recorded with a different command, Sentinel prints a warning and does not overwrite the running process.
- **Groups:** Any `group` named in the file is created automatically when missing.

## Secrets

A top-level `secrets_file` names a file in `KEY=VALUE` format. Its values join the environment of every process in the file. A command can reference a secret with `${NAME}`. Sentinel validates that every `${NAME}` referenced in `cmd` exists in the resolved environment before starting the process. The state file stores the `${NAME}` reference and the path to `secrets_file`, never the secret value itself.

## TOML example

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

## YAML example

```yaml
secrets_file: secrets.env
processes:
  db:
    cmd: postgres -D /srv/db
    restart: true
  web:
    cmd: python app.py
    env_file: .env
    cwd: /srv/app
    depends_on:
      - db
    group: api
```
