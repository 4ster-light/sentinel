# systemd handoff

Sentinel does not write service files on its own. When a process must survive logout or reboot, delegate it to systemd with one command.

```bash
sentinel unit systemd api
sentinel unit systemd --group web
```

The command reads a recorded process and prints a systemd user unit. It does not install the unit or write to systemd directories.

## Single process

`sentinel unit systemd api` prints:

- `ExecStart` with the recorded command through `/bin/sh -c`.
- `WorkingDirectory` with the recorded working directory.
- `EnvironmentFile` lines for a recorded `env_file` or `secrets_file`.
- `KillMode=control-group` and `KillSignal=SIGTERM` for process-group stop.
- `StandardOutput=journal` and `StandardError=journal`.
- `Restart=on-failure` when the process has the restart flag, otherwise `Restart=no`.
- The `systemctl --user` commands and a warning to stop the Sentinel-managed instance first.

Review the output, then run the printed steps:

```bash
sentinel stop api
systemctl --user daemon-reload
systemctl --user enable --now sentinel-api.service
```

After the handoff, systemd owns restart policy, readiness and boot. Do not keep both managers on the same process.

## Group

`sentinel unit systemd --group web` prints one template unit `sentinel-web@.service` and a target `sentinel-web.target`. The target lists one instance for each group member.

The group must use the same command, working directory, environment files and restart flag. When a group mixes those settings, Sentinel stops with an error and asks you to generate one unit for each process.
