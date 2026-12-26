# Tutorial: Run a local multi-service stack

This tutorial starts a three-part local stack from one `sentinel.toml` file: a dependency process, an API process that reads a secret, and a scalable worker cluster. Every command uses Python 3 so you can run the tutorial directly in a temporary directory.

## Prerequisites

- Sentinel installed (`sentinel --help` works).
- Python 3 available on your `PATH`.

## 1. Create a workspace and scripts

Create a clean directory with three small scripts and two environment files.

```bash
mkdir -p /tmp/sentinel-stack
cd /tmp/sentinel-stack
```

Create `secrets.env` for sensitive values:

```bash
cat <<'EOF' > secrets.env
API_TOKEN=local-dev-token
EOF
```

Create `app.env` for non-secret settings:

```bash
cat <<'EOF' > app.env
APP_ENV=development
EOF
```

## 2. Write `sentinel.toml`

Define three entries under `[processes]`:

- `store` acts as the backing service.
- `api` depends on `store`, loads `app.env`, and reads `API_TOKEN` from `secrets.env`.
- `worker` runs as a cluster with a range of `2-4` instances in the `workers` group.

```toml
secrets_file = "secrets.env"

[processes.store]
cmd = "python3 -c 'import time; print(\"store ready\", flush=True); time.sleep(3600)'"
group = "backend"
restart = true

[processes.api]
cmd = "python3 -c 'import os, time; print(\"api\", os.environ[\"APP_ENV\"], os.environ[\"API_TOKEN\"], flush=True); time.sleep(3600)'"
env_file = "app.env"
depends_on = ["store"]
group = "backend"
restart = true

[processes.worker]
cmd = "python3 -c 'import time; print(\"worker ready\", flush=True); time.sleep(3600)'"
scale = "2-4"
group = "workers"
```

## 3. Start the stack

Run `sentinel up` from the directory that contains `sentinel.toml`:

```bash
sentinel up
```

Sentinel performs these steps in order:

1. Validates every process table and checks `depends_on` for cycles or missing names.
2. Creates the `backend` and `workers` groups automatically.
3. Starts `store` before `api`.
4. Starts two worker instances (`worker-1` and `worker-2`) because `scale = "2-4"` has a minimum of 2.

## 4. Inspect processes, logs and the dashboard

Check the table of running processes:

```bash
sentinel list
```

Inspect one process in detail:

```bash
sentinel status api
```

Confirm that `api` received both `APP_ENV` and `API_TOKEN`:

```bash
sentinel logs api
```

Open a single snapshot of the read-only dashboard (or omit `--once` for a live view):

```bash
sentinel dash --once
```

## 5. Verify idempotency

Run `sentinel up` a second time:

```bash
sentinel up
```

Because `store`, `api`, `worker-1` and `worker-2` are already running with the same commands, Sentinel skips them and prints `already running` for each entry.

## 6. Scale the worker cluster

List the recorded clusters and their bounds:

```bash
sentinel cluster list
```

Scale `worker` from 2 instances to 3:

```bash
sentinel cluster scale worker 3
sentinel cluster list
```

Sentinel creates `worker-3` using the command, group and settings of `worker-1`.

Scale back down to 2 instances:

```bash
sentinel cluster scale worker 2
```

Sentinel stops the highest-indexed instance (`worker-3`) first.

## 7. Enable local restart-on-exit

`store` and `api` have `restart = true`, so you can start the local restart monitor:

```bash
sentinel daemon start
sentinel daemon status
```

While the daemon runs, it checks managed processes every 5 seconds and restarts any process with `restart = true` that exits unexpectedly. Remember that `sentinel list` and `sentinel status` remain read-only.

## 8. Stop and clean up

Stop the monitor, stop every managed process and remove dead records from state:

```bash
sentinel daemon stop
sentinel stopall
sentinel clean
```

## Next steps

- Read [Configuration](../reference/config.md) for every TOML and YAML key.
- Read [Move a local service to systemd](systemd-handoff.md) when a process needs to run after logout or reboot.
