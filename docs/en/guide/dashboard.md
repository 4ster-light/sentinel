# Dashboard

`sentinel dashboard` and its short alias `sentinel dash` show a read-only live table of processes and groups.

```bash
sentinel dashboard
sentinel dash
sentinel dashboard --refresh 5
sentinel dash --once
```

- The table shows ID, name, PID, status, CPU, memory, uptime, restart flag, group and command.
- A second table lists groups with process and environment counts.
- `--refresh` sets the seconds between refreshes. The default is 2.
- `--once` prints one snapshot and exits.
- When stdout is not a terminal, Sentinel prints one snapshot and exits.
- The view is read-only. Use `sentinel stop`, `sentinel restart` and the other CLI commands to change state.

The command uses only the Rich dependency. It does not start a web server or open a network port.
