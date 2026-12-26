"""Tests for the read-only Rich dashboard command"""

from types import SimpleNamespace

import pytest
from rich.console import Console
from typer.testing import CliRunner

import sentinel_cli.commands.dashboard as dashboard_module
from sentinel_cli import app
from sentinel_core.process import start_process
from sentinel_core.state import State

runner = CliRunner()


class TestDashboardCommand:
	def test_dashboard_shows_processes_and_groups(self, state: State) -> None:
		start_process(state, "sleep 60", name="api")
		state.create_group("web")
		console = Console(record=True, width=140, height=60)
		console.print(dashboard_module.build_dashboard(State()))
		rendered = console.export_text()
		assert "api" in rendered
		assert "web" in rendered
		assert "Processes" in rendered
		assert "Groups" in rendered

	def test_dashboard_once_prints_a_snapshot(self, state: State) -> None:
		start_process(state, "sleep 60", name="api")

		result = runner.invoke(app, ["dashboard", "--once"])

		assert result.exit_code == 0, result.output
		assert "api" in result.stdout
		assert "Processes" in result.stdout

	def test_dash_alias_runs_the_same_command(self, state: State) -> None:
		start_process(state, "sleep 60", name="dash")

		result = runner.invoke(app, ["dash", "--once"])

		assert result.exit_code == 0, result.output
		assert "dash" in result.stdout

	def test_dashboard_rejects_a_non_positive_refresh(self, state: State) -> None:
		result = runner.invoke(app, ["dashboard", "--refresh", "0"])

		assert result.exit_code == 1
		assert "--refresh must be greater than 0" in result.stdout

	def test_dashboard_no_longer_accepts_web_options(self, state: State) -> None:
		result = runner.invoke(app, ["dashboard", "--port", "7331"])

		assert result.exit_code != 0
		assert "No such option" in result.output or "Usage" in result.output


def test_dashboard_live_loop_refreshes_until_interrupted(state: State, monkeypatch: pytest.MonkeyPatch) -> None:
	import sentinel_cli.commands.dashboard as module

	updates: list[object] = []

	class FakeLive:
		def __init__(self, renderable, console, refresh_per_second) -> None:
			self.renderable = renderable

		def __enter__(self) -> FakeLive:
			return self

		def __exit__(self, *args: object) -> bool:
			return False

		def update(self, renderable: object) -> None:
			updates.append(renderable)

	calls: int = 0

	def interrupt(_: float) -> None:
		nonlocal calls
		calls += 1
		if calls >= 2:
			raise KeyboardInterrupt

	monkeypatch.setattr(module, "Live", FakeLive)
	monkeypatch.setattr(module.time, "sleep", interrupt)
	monkeypatch.setattr(module, "sys", SimpleNamespace(stdout=SimpleNamespace(isatty=lambda: True)))

	module.dashboard(refresh=0.5, once=False)

	assert len(updates) == 1
