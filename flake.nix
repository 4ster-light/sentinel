{
  description = "Sentinel - A lightweight, language-agnostic, local process runner for developers and DevOps";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    # Shared curated systems list from nix-systems/default.
    systems.url = "github:nix-systems/default";
    flake-utils = {
      url = "github:numtide/flake-utils";
      inputs.systems.follows = "systems";
    };
  };

  outputs =
    {
      self,
      nixpkgs,
      flake-utils,
      ...
    }:
    flake-utils.lib.eachDefaultSystem (
      system:
      let
        pkgs = import nixpkgs { inherit system; };
        lib = pkgs.lib;
        python = pkgs.python314;
        py = python.pkgs;

        pyproject = fromTOML (builtins.readFile ./pyproject.toml);

        sentinel = py.buildPythonApplication {
          pname = pyproject.project.name;
          version = pyproject.project.version;
          format = "pyproject";
          src = ./.;

          nativeBuildInputs = [
            py.hatchling
          ];

          propagatedBuildInputs = [
            py.psutil
            py.pyyaml
            py.rich
            py.typer
          ];

          nativeCheckInputs = [
            py.pytestCheckHook
            py.pytest-cov
            py.pytest-xdist
            py.pytest-timeout
          ];

          pythonImportsCheck = [
            "sentinel_core"
            "sentinel_cli"
          ];

          doCheck = true;

          preCheck = ''
            export HOME=$(mktemp -d)
            export TMPDIR=$(mktemp -d)
          '';

          meta = with lib; {
            description = pyproject.project.description;
            homepage = pyproject.project.urls.Homepage;
            license = licenses.gpl3Plus;
            mainProgram = "sentinel";
          };
        };
      in
      {
        packages = {
          default = sentinel;
          sentinel = sentinel;
        };

        apps.default = {
          type = "app";
          program = "${sentinel}/bin/sentinel";
          meta.description = pyproject.project.description;
        };

        checks = {
          package = sentinel;

          smoke =
            pkgs.runCommand "${pyproject.project.name}-smoke-test"
              {
                buildInputs = [ sentinel ];
              }
              ''
                mkdir -p "$out"
                sentinel --help > "$out/help.txt"
                sentinel run --help > "$out/run-help.txt"
              '';
        };

        devShells.default = pkgs.mkShell {
          packages = [
            python
            pkgs.uv
            pkgs.just
          ];

          shellHook = ''
            if [ ! -d .venv ]; then
              echo "→ Creating project venv..."
              uv venv
            fi
            source .venv/bin/activate

            echo
            echo "${pyproject.project.name} nix dev shell"
            echo "  -> $(python --version)"
            echo "  -> See all available commands: just -l"
            echo
          '';
        };
      }
    );
}
