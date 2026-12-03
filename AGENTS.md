# AGENTS.md — Sentinel

Guidance for AI coding agents working on Sentinel. See
[ARCHITECTURE.md](ARCHITECTURE.md) for the codebase map and
[CONTRIBUTING.md](CONTRIBUTING.md) for the human-facing workflow.

## Nix-first workflow

The Nix flake is the single source of truth for development, testing and CI.
It pins Python 3.14, `uv`, `ruff`, `ty`, `just`, `pytest` and the runtime
dependencies, so every command is reproducible and isolated.

- Run everything inside the flake: `nix develop -c <command>`.
- Prefer `nix` + `just` recipes over ad-hoc commands.
- `nix flake check` builds the package, runs a smoke test and executes the
  pytest check phase with a fresh `HOME` and `TMPDIR`.
- Only fall back to system tooling if Nix is genuinely unavailable and it is
  blocking progress. A non-Nix result is treated as unvalidated.

Entering the shell creates `.venv` automatically and points `UV_PROJECT_ENVIRONMENT`
at it:

```bash
nix develop
```

## Commands

`justfile`, `flake.nix` and `pyproject.toml` are authoritative. List recipes
with `nix develop -c just -l`.

| Command                    | Purpose                                                      |
| -------------------------- | ------------------------------------------------------------ |
| `just c` / `just check`    | Full gate: tests, lint, format check, `nix flake check`      |
| `just t` / `just test-all` | Full pytest run with coverage (85% floor)                    |
| `just test <TARGET>`       | Focused pytest without coverage: file, class, method or `-k` |
| `just lint`                | `ruff check` + `ty check`                                    |
| `just fmt`                 | `ruff format` (write)                                        |
| `just b` / `just build`    | `nix build`                                                  |
| `just s` / `just serve`    | Serve the HTML coverage report at :8000                      |
| `just docs`                | Preview the docs at `/sentinel/`                             |
| `just docs-check`          | Build the docs with `--strict`                               |

## Issue pre-stage

Feature and release work starts with GitHub issues:

- One issue per feature, plus a tracking issue for the release.
- Each issue records scope, design decisions and acceptance criteria.
- The pull request description carries `Closes #N` for its issue.
- Each issue carries one work branch, created and linked at issue creation
  (`gh issue develop <n> --base main --name <branch>`), and one branch hands
  off one pull request. Sub-branches may merge into the issue branch during
  development; the hand-off stays one pull request per issue.
- The release tracking issue's branch carries the release pull request, which
  must not close the tracking issue: it closes by hand once every release
  channel is verified.

## Branching

- Never commit directly to `main` except for minor, inconsequential changes;
  a pull request is the default for everything else, including small fixes.
- Name branches `<label>/<title>` with a conventional-commit label and a short
  kebab-case title, for example `feat/port-allocation`, `fix/restart-loop` or
  `docs/branch-workflow`.
- Open pull requests against `main` only from branches carrying complete,
  locally validated work: a pull request is the hand-off from the automated
  stage to the human stage. Humans review, request changes and merge; automated
  work never merges pull requests. CI runs on `pull_request` and `merge_group`
  (plus manual dispatch), not on every push to `main`, so merging a validated
  PR does not duplicate the gate.

## Before submitting

> [!IMPORTANT]
> Submissions that fail any of these are rejected:
>
> - Always run `nix develop -c just c` before opening a PR.
> - Use focused targets while iterating: `nix develop -c just test <TEST_STRING>`,
>   where `<TEST_STRING>` is a file, class, method or `-k` expression.
> - Follow [conventional commits](https://gist.github.com/qoomon/5dfcdf8eec66a051ecd85625518cfd13)
>   (`feat(scope): ...`, `fix(core): ...`, `docs: ...`).
> - New behavior and bug fixes require tests. Coverage is measured on
>   `sentinel_core`, `sentinel_cli` and `sentinel_web` and must stay at or above 85%.
> - Follow TDD: write the failing test first, then the implementation.

## Project shape

- `src/sentinel_core` — domain logic with no CLI dependencies, usable as a library.
- `src/sentinel_cli` — Typer/Rich presentation layer over the core.
- `src/sentinel_web` — FastAPI dashboard web layer over the core.
- CLI entry point: `sentinel_cli:app` (installed as `sentinel`).
- Tests mirror the source layout under `tests/` (`tests/core`, `tests/cli`, `tests/web`).
- State lives in `~/.sentinel/`; override with `SENTINEL_STATE_DIR`. Tests set
  this and other globals via the autouse `isolated_runtime` fixture in
  `tests/conftest.py`.
- Rule of thumb: *what happens* belongs in `sentinel_core`; *how it looks or is
  phrased* belongs in `sentinel_cli`; the dashboard web layer belongs in
  `sentinel_web`.

## Style constraints

- Python 3.14+ only: use `str | None`, `list[str]`, and full type hints.
- Ruff formatting is authoritative: tabs, double quotes, 120-character lines.
  Never hand-format; run `just fmt` and let Ruff decide.
- Avoid unnecessary docstrings and trailing comments; prefer self-documenting
  code with concise explanations only where the intent is non-obvious.
- Catch specific exceptions; never use a bare `except`.
- Write documentation, issues and release notes in Simplified Technical English
  (STE): short plain sentences, no em dashes, adversative comparisons or other
  AI-typical markers.
