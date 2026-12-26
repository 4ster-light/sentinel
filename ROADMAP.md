# Sentinel Roadmap

**Goal:** A lightweight, language-agnostic, local process runner for
developers and DevOps.

## v1.0 Scope and Stability

**Focus:** Freeze a precise surface where Sentinel does not duplicate systemd,
Nix, devenv, containers or Prometheus. **Target:** Q4 2026

- [x] Positioning statement and scope page
- [x] Overlap audit issue for every command and module
- [x] Remove `remote` and its state bucket
- [x] Replace the web dashboard with a read-only Rich table and the `dash` alias
- [x] Remove `metrics` export and the Prometheus server; keep `status` inspection
- [x] Remove container wrappers, cgroups, priority and user switching
- [x] Remove health checks, lazy restart and autoscaling; keep best-effort local restart-on-exit
- [x] Replace `startup` with `sentinel unit systemd` handoff generation
- [x] Keep ports, manual clusters, groups, `up`, YAML and TOML, env files and secrets
- [x] Load old state without a migration and drop removed sections on save
- [x] Full test coverage and complete documentation
- [ ] Real-world verification
- [ ] Stable API and CLI

## Completed history

- v0.1.x: process control, groups, env files, log rotation, local restart, startup timeout.
- v0.2.x: explicit clusters, atomic state with locking, dependency ordering, `sentinel up`.
- v0.3.x: ports, secrets file, port allocations, process status and the configuration file.
- v0.3.x features removed in 1.0: startup templates, metrics and Prometheus export,
  web dashboard, remote SSH management, containers, cgroups, priority, user switching,
  health checks and autoscaling.
- v1.0: Rich dashboard, `dash` alias, read-only inspect commands, `sentinel unit systemd`.

## Tentative Timeline

| Version | Target Release |
| ------- | -------------- |
| 1.0     | Q4 2026        |

## Contributing

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## Feedback

Have ideas or suggestions? Open an issue or start a discussion.
