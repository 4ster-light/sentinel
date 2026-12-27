"""Tests for the read-only Rich dashboard command"""

from datetime import datetime
from types import SimpleNamespace

import pytest
from rich import box
from rich.console import Console, Group
from rich.table import Table
from typer.testing import CliRunner

import sentinel_cli.commands.dashboard as dashboard_module
from sentinel_cli import app
from sentinel_core.models import ProcessInfo, ProcessStatus
from sentinel_core.process import start_process
from sentinel_core.state import State

runner = CliRunner()


class TestDashboardCommand:
	def test_build_dashboard_structure_columns_and_rows(self, state: State, monkeypatch: pytest.MonkeyPatch) -> None:
		state.create_group("web", env={"A": "1", "B": "2"})
		running_proc = ProcessInfo(
			id=1,
			pid=101,
			name="[api]",
			cmd="python [app].py",
			cwd="/srv",
			restart=True,
			group="web",
			started_at="2026-01-01T00:00:00",
			stdout_log="",
			stderr_log="",
		)
		stopped_proc = ProcessInfo(
			id=2,
			pid=102,
			name="worker",
			cmd="sleep 10",
			cwd="/srv",
			restart=False,
			group=None,
			started_at="2026-01-01T00:00:00",
			stdout_log="",
			stderr_log="",
		)
		state.add_process(running_proc)
		state.add_process(stopped_proc)

		monkeypatch.setattr(
			dashboard_module,
			"get_process_status",
			lambda info: (
				ProcessStatus(running=True, cpu_percent=12.34, memory_mb=64.0, status="running")
				if info.id == 1
				else ProcessStatus(running=False, cpu_percent=0.0, memory_mb=0.0, status="stopped")
			),
		)
		monkeypatch.setattr(dashboard_module, "uptime_from_started_at", lambda _: 65.0)

		built = dashboard_module.build_dashboard(state)
		assert isinstance(built, Group)
		header, processes, groups = built.renderables
		assert isinstance(header, str)
		assert header.startswith("Sentinel dashboard - ")
		datetime.fromisoformat(header.removeprefix("Sentinel dashboard - "))

		assert isinstance(processes, Table)
		assert processes.title == "Processes"
		assert processes.show_header is True
		assert processes.header_style == "bold"
		assert processes.box == box.SIMPLE_HEAD
		assert [(c.header, c.style, c.justify, c.min_width, c.max_width, c.overflow) for c in processes.columns] == [
			("ID", "cyan", "right", None, None, "ellipsis"),
			("NAME", "bold", "left", 8, 24, "ellipsis"),
			("PID", "", "right", None, None, "ellipsis"),
			("STATUS", "", "left", None, None, "ellipsis"),
			("CPU", "", "right", None, None, "ellipsis"),
			("MEM", "", "right", None, None, "ellipsis"),
			("UPTIME", "", "right", None, None, "ellipsis"),
			("RESTART", "", "left", None, None, "ellipsis"),
			("GROUP", "magenta", "left", None, 16, "ellipsis"),
			("COMMAND", "", "left", 8, 40, "ellipsis"),
		]
		assert [col._cells for col in processes.columns] == [
			["1", "2"],
			[r"\[api]", "worker"],
			["101", "102"],
			["[green]running[/]", "[red]stopped[/]"],
			["12.3%", "0.0%"],
			["64.0MB", "0KB"],
			["1m 5s", "1m 5s"],
			["[green]✓[/]", "[dim]-[/]"],
			["web", "[dim]-[/]"],
			[r"python \[app].py", "sleep 10"],
		]

		assert isinstance(groups, Table)
		assert groups.title == "Groups"
		assert groups.show_header is True
		assert groups.header_style == "bold"
		assert groups.box == box.SIMPLE_HEAD
		assert [(c.header, c.style, c.justify) for c in groups.columns] == [
			("GROUP", "bold", "left"),
			("PROCESSES", "", "right"),
			("ENV VARS", "", "right"),
			("CREATED", "", "left"),
		]
		group_info = state.get_group("web")
		assert group_info is not None
		assert [col._cells for col in groups.columns] == [
			["web"],
			["1"],
			["2"],
			[group_info.created_at],
		]

		console = Console(record=True, width=140, height=60)
		console.print(built)
		rendered = console.export_text()
		assert "[api]" in rendered
		assert "worker" in rendered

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

	@pytest.mark.parametrize("bad_refresh", ["0", "-1"])
	def test_dashboard_rejects_a_non_positive_refresh(self, state: State, bad_refresh: str) -> None:
		result = runner.invoke(app, ["dashboard", "--refresh", bad_refresh])

		assert result.exit_code == 1
		assert result.stdout.strip() == "✗ --refresh must be greater than 0"

	def test_dashboard_no_longer_accepts_web_options(self, state: State) -> None:
		result = runner.invoke(app, ["dashboard", "--port", "7331"])

		assert result.exit_code != 0
		assert "No such option" in result.output or "Usage" in result.output


def test_dashboard_live_loop_refreshes_until_interrupted(state: State, monkeypatch: pytest.MonkeyPatch) -> None:
	updates: list[object] = []
	live_init: dict[str, object] = {}
	slept: list[float] = []
	printed: list[object] = []

	class FakeLive:
		def __init__(self, renderable: object, console: object, refresh_per_second: float) -> None:
			live_init["renderable"] = renderable
			live_init["console"] = console
			live_init["refresh_per_second"] = refresh_per_second

		def __enter__(self) -> FakeLive:
			return self

		def __exit__(self, *args: object) -> bool:
			return False

		def update(self, renderable: object) -> None:
			updates.append(renderable)

	calls: int = 0

	def interrupt(seconds: float) -> None:
		nonlocal calls
		slept.append(seconds)
		calls += 1
		if calls >= 2:
			raise KeyboardInterrupt

	fake_console = SimpleNamespace(print=printed.append)
	monkeypatch.setattr(dashboard_module, "console", fake_console)
	monkeypatch.setattr(dashboard_module, "Live", FakeLive)
	monkeypatch.setattr(dashboard_module.time, "sleep", interrupt)
	monkeypatch.setattr(dashboard_module, "sys", SimpleNamespace(stdout=SimpleNamespace(isatty=lambda: True)))

	dashboard_module.dashboard()

	assert live_init["console"] is fake_console
	assert live_init["refresh_per_second"] == pytest.approx(0.5)
	assert isinstance(live_init["renderable"], Group)
	assert slept == [2.0, 2.0]
	assert len(updates) == 1
	assert isinstance(updates[0], Group)
	assert printed == ["[dim]Stopped dashboard[/]"]


def test_dashboard_non_tty_prints_single_snapshot(state: State, monkeypatch: pytest.MonkeyPatch) -> None:
	printed: list[object] = []
	monkeypatch.setattr(dashboard_module, "console", SimpleNamespace(print=printed.append))
	monkeypatch.setattr(dashboard_module, "sys", SimpleNamespace(stdout=SimpleNamespace(isatty=lambda: False)))

	dashboard_module.dashboard(refresh=2.0, once=False)

	assert len(printed) == 1
	assert isinstance(printed[0], Group)
