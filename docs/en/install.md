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

Packaging for the official Fedora repositories is planned for a future release.

## Nix

```bash
nix profile add github:4ster-light/sentinel
```

On NixOS, add the flake to your system configuration. Packaging in `nixpkgs`, along with NixOS, Home Manager and overlay modules, is planned for a future release.

## PyPI

```bash
uv tool install sentinel-pm
```

Or with `pip`:

```bash
pip install sentinel-pm
```

Upgrade with `uv tool upgrade sentinel-pm`.

## From source

With `uv`:

```bash
uv tool install git+https://github.com/4ster-light/sentinel
```

Or with `pip`:

```bash
pip install git+https://github.com/4ster-light/sentinel
```

## After install

```bash
sentinel --help
sentinel run --help
```

Continue with the [Quick start](quickstart.md).
