# Logs

Sentinel writes stdout and stderr to separate files under `~/.sentinel/logs/`. When `SENTINEL_STATE_DIR` is set, logs are written under `$SENTINEL_STATE_DIR/logs/`.

Each process gets two files named after the process:

- `<name>.stdout.log`
- `<name>.stderr.log`

## View and follow logs

```bash
sentinel logs worker
sentinel logs worker --lines 100
sentinel logs worker --lines 0
sentinel logs worker --follow
sentinel logs worker --stream stdout
sentinel logs worker --stream stderr
sentinel logs worker --clear
```

- `--lines` controls how many trailing lines to display. The default is 50. Pass `--lines 0` to print no historical lines (useful with `--follow`).
- `--follow` keeps reading new lines as the process writes them until you press `Ctrl+C`.
- `--stream` accepts `stdout`, `stderr` or `both`. The default is `both`.
- `--clear` truncates both log files for the process.

## Rotation and persistence

Sentinel rotates a log file when its size exceeds 10 MB. It keeps three backup files per stream (`.1`, `.2` and `.3`) and removes older backups.

The stdout and stderr paths are stored in the process record. When you run `sentinel restart`, the new process appends to the same log files.
