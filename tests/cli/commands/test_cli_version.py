"""Tests for the version command and --version / -V options"""

from importlib.metadata import PackageNotFoundError

import pytest
from typer.testing import CliRunner

import sentinel_cli.commands.version as version_module
from sentinel_cli import app

runner = CliRunner()


class TestVersionCommand:
	@pytest.mark.parametrize("args", [["version"], ["--version"], ["-V"]])
	def test_prints_installed_version(self, args: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
		monkeypatch.setattr(version_module, "package_version", lambda: "1.0.0")

		result = runner.invoke(app, args)

		assert result.exit_code == 0, result.output
		assert result.stdout == "sentinel 1.0.0\n"

	def test_package_version_reads_metadata(self, monkeypatch: pytest.MonkeyPatch) -> None:
		monkeypatch.setattr(version_module, "metadata_version", lambda name: "9.8.7" if name == "sentinel-pm" else "")

		assert version_module.package_version() == "9.8.7"

	def test_package_version_falls_back_when_uninstalled(self, monkeypatch: pytest.MonkeyPatch) -> None:
		def missing(_: str) -> str:
			raise PackageNotFoundError("sentinel-pm")

		monkeypatch.setattr(version_module, "metadata_version", missing)

		assert version_module.package_version() == "unknown"

	def test_no_args_still_shows_help(self) -> None:
		result = runner.invoke(app, [])

		assert result.exit_code != 0
		assert "Usage:" in result.output
