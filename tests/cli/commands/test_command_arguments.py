import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from sentinel_cli import app
from sentinel_core.state import State

runner = CliRunner()


def _run_option_flags() -> set[str]:
	from typer.main import get_command

	commands = getattr(get_command(app), "commands", {})
	run_command = commands.get("run")
	assert run_command is not None
	return {opt for parameter in run_command.params for opt in parameter.opts}


def test_regression_run_preserves_argument_boundaries(state: State, spawn_process, tmp_path: Path, wait_for) -> None:
	result = runner.invoke(app, ["run", "--name", "quoted", "--", sys.executable, "-c", "print('a b')"])
	assert result.exit_code == 0, result.output
	info = State().find_process_by_name("quoted")
	assert info is not None
	wait_for(lambda: Path(info.stdout_log).read_text() == "a b\n")
	assert Path(info.stderr_log).read_text() == ""


@pytest.mark.parametrize("filename", ["server with spaces", "server$literal"])
def test_run_single_executable_is_literal(state: State, spawn_process, tmp_path: Path, wait_for, filename: str) -> None:
	executable = tmp_path / filename
	executable.write_text("#!/bin/sh\nprintf 'ready\\n'\nsleep 60\n")
	executable.chmod(0o755)
	result = runner.invoke(app, ["run", "--literal", "--", str(executable)])
	assert result.exit_code == 0, result.output
	info = State().find_process_by_name(filename)
	assert info is not None
	assert {"--shell", "--literal"} <= _run_option_flags()
	wait_for(lambda: Path(info.stdout_log).read_text() == "ready\n")
	assert Path(info.stderr_log).read_text() == ""


def test_run_shell_requires_an_explicit_flag(state: State, spawn_process, wait_for) -> None:
	result = runner.invoke(app, ["run", "--shell", "--", "printf 'ready\\n' && sleep 60"])
	assert result.exit_code == 0, result.output
	info = State().find_process_by_name("printf")
	assert info is not None
	wait_for(lambda: Path(info.stdout_log).read_text() == "ready\n")


def test_run_shell_rejects_multiple_arguments(state: State) -> None:
	result = runner.invoke(app, ["run", "--shell", "echo", "hello"])
	assert result.exit_code == 1
	assert result.stdout == ""
	assert "--shell requires one command string" in result.stderr
	assert state.list_processes() == []


def test_shell_cluster_names_use_the_executable(state: State, spawn_process, wait_for) -> None:
	result = runner.invoke(
		app,
		["run", "--shell", "--instances", "2", "--", "printf 'ready\\n' && sleep 60"],
	)
	assert result.exit_code == 0, result.output
	assert [info.name for info in State().list_processes()] == ["printf-1", "printf-2"]


@pytest.mark.parametrize(
	"arguments",
	[
		["stop", "missing"],
		["port", "free", "65535"],
	],
)
def test_command_errors_go_to_stderr(state: State, arguments: list[str]) -> None:
	result = runner.invoke(app, arguments)
	assert result.exit_code == 1
	assert result.stdout == ""
	assert "✗" in result.stderr
