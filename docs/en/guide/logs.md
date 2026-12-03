# Logs

Sentinel writes stdout and stderr to separate files under `~/.sentinel/logs/`.

```bash
sentinel logs worker
sentinel logs worker --lines 100
sentinel logs worker --follow
sentinel logs worker --stream stdout
sentinel logs worker --stream stderr
sentinel logs worker --clear
```

- The default is the last 50 lines.
- `--follow` streams new lines until you press `Ctrl+C`.
- `--stream` selects stdout or stderr. The default is both.
- `--clear` removes the log contents.

Sentinel rotates a log when it exceeds 10 MB. It keeps three backups per stream: `.1`, `.2` and `.3`.

The log path is recorded with the process. A restart appends to the same file.
