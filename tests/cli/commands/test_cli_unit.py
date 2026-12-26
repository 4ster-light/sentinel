"""Tests for the unit command"""

from typer.testing import CliRunner

from sentinel_cli import app
from sentinel_core.models import ProcessInfo
from sentinel_core.state import State

runner = CliRunner()


def _add(state: State, ident: int, name: str, cmd: str = "sleep 60") -> None:
	state.add_process(
		ProcessInfo(
			id=ident,
			pid=0,
			name=name,
			cmd=cmd,
			cwd="/srv/app",
			restart=False,
			started_at="",
			stdout_log="",
			stderr_log="",
		)
	)


def test_unit_requires_a_process_or_group(state: State) -> None:
	result = runner.invoke(app, ["unit", "systemd"])
	assert result.exit_code == 1
	assert "Provide a process name or --group NAME" in result.stderr

	result = runner.invoke(app, ["unit", "systemd", "api", "--group", "web"])
	assert result.exit_code == 1
	assert "Provide a process name or --group NAME" in result.stderr


def test_unit_reports_an_unknown_process(state: State) -> None:
	result = runner.invoke(app, ["unit", "systemd", "missing"])
	assert result.exit_code == 1
	assert "Process not found: missing" in result.stderr


def test_unit_reports_an_unknown_group(state: State) -> None:
	result = runner.invoke(app, ["unit", "systemd", "--group", "missing"])
	assert result.exit_code == 1
	assert "Group 'missing' not found" in result.stderr


def test_unit_renders_a_group(state: State) -> None:
	state.create_group("web")
	_add(state, 1, "web-1")
	_add(state, 2, "web-2")
	state.add_process_to_group("web", 1)
	state.add_process_to_group("web", 2)

	result = runner.invoke(app, ["unit", "systemd", "--group", "web"])

	assert result.exit_code == 0, result.output
	assert "sentinel-web@.service" in result.stdout
	assert "Wants=sentinel-web@web-1.service sentinel-web@web-2.service" in result.stdout


def test_unit_reports_a_mixed_group(state: State) -> None:
	state.create_group("web")
	_add(state, 1, "web-1")
	_add(state, 2, "web-2", cmd="python other.py")
	state.add_process_to_group("web", 1)
	state.add_process_to_group("web", 2)

	result = runner.invoke(app, ["unit", "systemd", "--group", "web"])

	assert result.exit_code == 1
	assert "mixes commands or launch settings" in result.stderr
