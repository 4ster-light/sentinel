# systemd handoff

Sentinel does not write service files on its own. When a process must survive logout or reboot, print a systemd user unit from its recorded state in one command.

```bash
sentinel unit systemd api
sentinel unit systemd --group web
```

The command reads the recorded process from state and prints the unit text to stdout. It does not write to systemd directories or modify running services.

## Single process

`sentinel unit systemd api` prints a unit file and handoff comments:

- `WorkingDirectory` set to the recorded working directory.
- `ExecStart` running the recorded command through `/bin/sh -c`, with `%` and `$` escaped for systemd.
- `EnvironmentFile` entries for any recorded `env_file` or `secrets_file`.
- `KillMode=control-group`, `KillSignal=SIGTERM` and `TimeoutStopSec=10` to match Sentinel process-group termination.
- `StandardOutput=journal` and `StandardError=journal`.
- `Restart=on-failure` when the process has the restart flag, or `Restart=no` otherwise.
- `[Install]` with `WantedBy=default.target`.
- Commented handoff commands to stop the Sentinel process first and enable the unit with `systemctl --user`.

Save the unit under `~/.config/systemd/user/`, stop the Sentinel instance, then enable it:

```bash
mkdir -p ~/.config/systemd/user
sentinel unit systemd api > ~/.config/systemd/user/sentinel-api.service
sentinel stop api
systemctl --user daemon-reload
systemctl --user enable --now sentinel-api.service
```

After the handoff, systemd owns restart policy, readiness and boot. Do not keep both Sentinel and systemd managing the same process.

## Uniform group

`sentinel unit systemd --group web` prints two units:

1. A template unit `sentinel-web@.service` containing the shared service settings.
2. A target unit `sentinel-web.target` with `Wants=` listing one template instance per group member and `[Install]` with `WantedBy=default.target`.

Every member of the group must share the same command, working directory, environment files and restart flag. When a group mixes different commands or settings, Sentinel exits with an error and tells you to run `sentinel unit systemd <name>` for each process.

For a full walkthrough, see [Tutorial: Move a local service to systemd](../tutorials/systemd-handoff.md).
