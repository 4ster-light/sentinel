# Configuration

`sentinel up` starts every process from one file. Sentinel looks for `sentinel.toml`, then `sentinel.yaml`, then `sentinel.yml` in the current directory. Pass `--config FILE` to name a file.

Every process lives under `[processes.<name>]` in TOML or under `processes.<name>` in YAML. The table key names the process. A `name` key is rejected.

## Keys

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

Removed keys such as `user`, `health_http`, `autoscale`, `nice`, `cpus` or `docker` fail the command with a message that names the replacement tool. See [Upgrade to 1.0](../operations/upgrade.md).

## Secrets

A top-level `secrets_file` names a file in env-file format. Its values join the environment of every process in the file. A command reads a value with `${NAME}`. The state file keeps the reference, not the value.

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
