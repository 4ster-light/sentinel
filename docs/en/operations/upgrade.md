# Upgrade to 1.0

The 1.0 release freezes the command names, the configuration keys and the exit codes. This page records every removal and reduction.

## Policy

- A removal or a reduction gets an entry here before the release.
- A removed key fails the start with a clear message.
- A reduced feature keeps its command and loses options.
- The state file keeps its format. An upgrade does not need a migration.

## Changes

| Version | Change | Replacement |
| --- | --- | --- |
| 1.0 | No changes recorded yet | None |

## Check your setup

```bash
sentinel --help
sentinel run --help
sentinel up --config sentinel.toml
```

Run the commands that you use before the upgrade. Keep the output for a comparison.
