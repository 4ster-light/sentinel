# Configuration

`sentinel up` starts every process from one file. Sentinel looks for `sentinel.toml`, then `sentinel.yaml`, then `sentinel.yml` in the current directory. Pass `--config FILE` to name a file.

Every process lives under `[processes.<name>]` in TOML or under `processes.<name>` in YAML. The table key names the process. A `name` key is rejected.

## Keys

| Key | Type | Meaning |
| --- | --- | --- |
| `cmd` | string | Command to run. Required. |
| `restart` | bool | Restart after exit. |
| `user` | string | System user, by name or UID. |
| `group` | string | Process group. |
| `env_file` | string | Environment file. |
| `cwd` | string | Working directory. |
| `health_http` | string | HTTP health check URL. |
| `health_tcp` | string | TCP health check target. |
| `health_interval` | number | Seconds between checks. |
| `health_timeout` | number | Check timeout in seconds. |
| `health_failures` | int | Failures before restart. |
| `startup_timeout` | number | Startup timeout in seconds. |
| `instances` | int | Fixed instance count. |
| `scale` | string | Cluster range, `N` or `MIN-MAX`. |
| `autoscale` | list | Autoscale specs. |
| `depends_on` | list | Process names that must run first. |
| `nice` | int | CPU priority. |
| `ionice` | string | I/O priority class and value. |
| `cpus` | number | cgroups CPU limit. |
| `memory` | string | cgroups memory limit. |
| `pids_limit` | int | cgroups process limit. |
| `docker` | table | Container settings. |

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
health_http = "http://localhost:8000/health"
depends_on = ["db"]
group = "api"

[processes.box]
cmd = "nginx -g 'daemon off;'"
docker = { image = "nginx:alpine", ports = ["8080:80"] }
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
    health_http: http://localhost:8000/health
    depends_on:
      - db
    group: api
```
