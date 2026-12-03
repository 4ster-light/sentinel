# Install

| Your situation | Recommended | What you get |
| --- | --- | --- |
| Fedora 44, 45 or rawhide | Fedora (COPR) | Native package, updated by `dnf`, dependencies from the distribution |
| NixOS or Nix | Nix | Flake package and dev shell, no system Python needed |
| Linux or macOS with Python 3.14+ | PyPI | Isolated tool install |
| Tracking `main` | From source | Latest unreleased changes |

## Fedora (COPR)

```bash
sudo dnf copr enable 4ster-light/sentinel-pm
sudo dnf install sentinel-pm
```

## Nix

```bash
nix profile add github:4ster-light/sentinel
```

On NixOS add the flake to your system configuration.

## PyPI

```bash
uv tool install sentinel-pm
```

With pip instead:

```bash
pip install sentinel-pm
```

Upgrade with `uv tool upgrade sentinel-pm`.

## From source

```bash
uv tool install git+https://github.com/4ster-light/sentinel
```

With pip instead:

```bash
pip install git+https://github.com/4ster-light/sentinel
```

## After install

```bash
sentinel --help
sentinel run --help
```

Continue with the [Quick start](quickstart.md).
