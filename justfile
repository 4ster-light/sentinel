alias b := build
alias t := test-all
alias s := serve
alias c := check

# Enter the Nix dev shell (recommended)
shell:
    nix develop

# Build the Nix default package
build:
    nix build

# Run all checks
check: test-all lint fmt-check
    nix flake check

# Run pytest
test-all:
    uv run pytest

# Run focused pytest targets or expressions (for example: just test -k restart)
[positional-arguments]
test *ARGS:
    uv run pytest --no-cov "$@"

# Run mutation testing; pass a mutant name pattern to restrict the run
[positional-arguments]
mutants *ARGS:
    uv run mutmut run "$@"

# Preview the documentation at http://127.0.0.1:8000/sentinel/
docs:
    uv run --group docs mkdocs serve

# Build the documentation and fail on warnings
docs-check:
    uv run --group docs mkdocs build --strict

# Lint code with ruff and type check with ty
lint:
    uv run ruff check
    uv run ty check

# Format code with ruff
fmt:
    uv run ruff format

# Verify formatting without modifying files
fmt-check:
    uv run ruff format --check

# Check runtime dependency floors against the Fedora COPR chroots
fedora-floors:
    uv run python packaging/fedora/check_floors.py

# Check that the tag, project version and RPM spec agree before a release
release-check:
    uv run python packaging/check_release.py

# Serve the coverage report
serve:
    python -m http.server 8000 --directory htmlcov
