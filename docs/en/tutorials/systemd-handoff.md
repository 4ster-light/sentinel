# Tutorial: Move a local service to systemd

This tutorial starts a process locally with Sentinel, verifies that it runs as expected, and then hands it off to a `systemd --user` service using `sentinel unit systemd`.

## Prerequisites

- Linux with `systemd --user` available.
- Sentinel installed (`sentinel --help` works).

## 1. Run and verify the process in Sentinel

Create a small working directory and an environment file:

```bash
mkdir -p /tmp/sentinel-handoff
cat <<'EOF' > /tmp/sentinel-handoff/api.env
PORT=8080
EOF
```

Start the process with `--cwd`, `--env-file` and `--restart`:

```bash
sentinel run "python3 -m http.server 8080" \
  --name api \
  --cwd /tmp/sentinel-handoff \
  --env-file /tmp/sentinel-handoff/api.env \
  --restart
```

Confirm that the process is running and check its logs:

```bash
sentinel status api
sentinel logs api
```

## 2. Generate the systemd user unit

Print the unit from the recorded process:

```bash
sentinel unit systemd api
```

Sentinel prints comments with the handoff commands followed by the unit file:

```ini
# sentinel-api.service
# Stop the Sentinel-managed instance first:
#   sentinel stop api
# Then load and enable the unit:
#   systemctl --user daemon-reload
#   systemctl --user enable --now sentinel-api.service

[Unit]
Description=Sentinel process: api
After=network.target

[Service]
Type=simple
WorkingDirectory="/tmp/sentinel-handoff"
ExecStart=/bin/sh -c "python3 -m http.server 8080"
EnvironmentFile=/tmp/sentinel-handoff/api.env
KillMode=control-group
KillSignal=SIGTERM
TimeoutStopSec=10
StandardOutput=journal
StandardError=journal
Restart=on-failure

[Install]
WantedBy=default.target
```

Key directives in the output:

- `WorkingDirectory` and `EnvironmentFile` come directly from the recorded process.
- `KillMode=control-group` and `KillSignal=SIGTERM` stop the process and its children together.
- `Restart=on-failure` matches `--restart`. Without `--restart`, Sentinel writes `Restart=no`.
- `StandardOutput=journal` and `StandardError=journal` route logs to `journalctl`.

## 3. Save the unit and hand off control

Write the unit into your user systemd directory, stop the Sentinel-managed instance and enable the systemd service:

```bash
mkdir -p ~/.config/systemd/user
sentinel unit systemd api > ~/.config/systemd/user/sentinel-api.service
sentinel stop api
systemctl --user daemon-reload
systemctl --user enable --now sentinel-api.service
```

Stopping the Sentinel process before starting the systemd unit avoids port conflicts and duplicate instances.

## 4. Verify under systemd

Check the service state and logs with `systemctl` and `journalctl`:

```bash
systemctl --user status sentinel-api.service
journalctl --user -u sentinel-api.service -n 20
```

Clean the stopped record out of Sentinel state:

```bash
sentinel clean
```

## 5. Hand off a uniform group

When a group contains uniform members (such as a worker cluster), generate a template unit and a target unit together:

```bash
sentinel unit systemd --group workers
```

The output contains two sections separated by a blank line:

1. `# sentinel-workers@.service`: save this section to `~/.config/systemd/user/sentinel-workers@.service`.
2. `# sentinel-workers.target`: save this section to `~/.config/systemd/user/sentinel-workers.target`. The target includes `Wants=` for every member and `[Install]` with `WantedBy=default.target`.

Then stop the Sentinel group and enable the target:

```bash
sentinel group stop workers
systemctl --user daemon-reload
systemctl --user enable --now sentinel-workers.target
```

If a group contains processes with different commands, working directories, environment files or restart flags, `sentinel unit systemd --group` exits with an error. Run `sentinel unit systemd <name>` for each process individually in that case.

## Next steps

- Read [systemd handoff](../guide/systemd.md) for the reference summary.
- Read [Isolation boundaries](../guide/isolation.md) to add `MemoryMax=`, `CPUQuota=`, `Nice=` or `User=` directly in your systemd unit.
