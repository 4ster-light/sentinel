# Sentinel Roadmap

**Goal:** A lightweight, language-agnostic, process orchestrator with advanced
features for developers and DevOps

---

## Core Polish and Usability (v0.1.x)

**Focus:** Improve core features, usability, and robustness. **Target:** Q1 2026

- [x] ~~**v0.1.1**~~ _**COMPLETED**_
  - [x] Process Groups: Batch management (start/stop/restart all)
  - [x] Environment File Support: Load `.env` files for process environment
        variables

- [x] ~~**v0.1.2**~~ _**COMPLETED**_
  - [x] Fix `--restart` Flag: Implement proper automatic process restarting on
        crash/exit. Added daemon mode for continuous monitoring and lazy restart
        checks on CLI commands.

- [x] ~~**v0.1.3**~~ _**COMPLETED**_
  - [x] Log Rotation: Rotate logs based on size limits
  - [x] Process Health Checks: Add periodic HTTP/TCP checks

- [x] ~~**v0.1.4**~~ _**COMPLETED**_
  - [x] Process Timeouts: Set timeouts for process startup
  - [x] Process Priority: Set nice/ionice values

- [x] ~~**v0.1.5**~~ _**COMPLETED**_
  - [x] Process User: Run processes as specific users
  - [x] General Bug Fixes and Documentation: Address issues and improve docs

---

## Scalability and Integration (v0.2.x)

**Focus:** Add features for production use and integration with other tools.
**Target:** Q2 2026

- [x] ~~**v0.2.1**~~ _**COMPLETED**_
  - [x] Basic Cluster Mode: Run multiple instances of the same process
  - [x] Basic Startup Scripts: Generate systemd scripts

  > [!Note] The published GitHub release was recreated as **v0.2.1+fix** after
  > an immutable-release tag collision.

- [x] ~~**v0.2.2**~~ _**COMPLETED**_
  - [x] Basic Remote Management: Manage processes via SSH
  - [x] Basic Metrics Export: Export metrics to a file or stdout

- [x] ~~**v0.2.3**~~ _**COMPLETED**_
  - [x] State Hardening: Atomic state writes, advisory locking, and
        corruption backup/warnings instead of silent resets
  - [x] Architecture Refactor: State split into store + registries behind a
        stable facade; unified restart engine; daemon observability
        (`daemon.log`) and PID-reuse guards; process-group stop
  - [x] Developer Experience: Nix-based CI, ARCHITECTURE.md, coverage floor
        raised to 85%

- [x] ~~**v0.2.4**~~ _**COMPLETED**_
  - [x] Process Dependencies: Start processes in a specific order
  - [x] Improved Cluster Mode: Dynamic scaling (e.g., `--scale 2-4`)

- [x] ~~**v0.2.5**~~ _**COMPLETED**_
  - [x] Advanced Startup Scripts: Support for `init.d` and Windows services
  - [x] Advanced Metrics Export: Prometheus integration

---

## Advanced Features (v0.3.x)

**Focus:** Advanced features for power users and DevOps. **Target:** Q3 2026

- [x] ~~**v0.3.1**~~ _**COMPLETED**_
  - [x] Basic Web Dashboard: Simple UI for monitoring
  - [x] Basic Process Scaling: Scale based on CPU/memory

- [x] ~~**v0.3.2**~~ _**COMPLETED**_
  - [x] Basic Process Isolation: Docker integration
  - [x] Basic Configuration File: YAML/TOML support

- [x] ~~**v0.3.3**~~ _**COMPLETED**_
  - [x] Advanced Web Dashboard: Real-time updates and control
  - [x] Advanced Process Scaling: Custom scaling policies

  - [x] ~~**v0.3.4**~~ _**COMPLETED**_
    - [x] Advanced Process Isolation: cgroups and resource limits
    - [x] Advanced Configuration File: Secrets management

---

## Cleanup phase

- Trim of possible dead code or minor feature simplification
- Test hardening and review of behaviour
- Polish any corner of the workflow
- Fix up and improvement of user facing documentation

---

## Stability and Production-Readiness (v1.0.0)

**Focus:** Stability, testing, and documentation. **Target:** Q4 2026

- [ ] **v1.0.0**
  - [ ] Full Test Coverage: Unit, integration, and E2E tests
  - [ ] Complete Documentation: API/CLI docs and tutorials
  - [ ] Real-World Adoption: Production verification
  - [ ] Stable API/CLI: Freeze breaking changes

---

## Tentative Timeline

| Version Range | Target Release |
| ------------- | -------------- |
| 0.1.x         | Q1 2026        |
| 0.2.x         | Q2 2026        |
| 0.3.x         | Q3 2026        |
| 1.0           | Q4 2026        |

## Contributing

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines

## Feedback

Have ideas or suggestions? Open an issue or start a discussion!
