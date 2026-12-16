"""Guard tests for the trimmed v1 command surface"""

import psutil
import pytest
from typer.main import get_command
from typer.testing import CliRunner

from sentinel_cli import app
from sentinel_core.process import start_process
from sentinel_core.state import State

runner = CliRunner()


@pytest.mark.parametrize("command", ["startup", "metrics", "remote"])
def test_removed_commands_are_not_registered(command: str) -> None:
	commands = getattr(get_command(app), "commands", {})
	assert command not in commands
	result = runner.invoke(app, [command, "--help"])
	assert result.exit_code != 0
	assert "No such command" in result.output


def test_dashboard_web_server_options_are_removed() -> None:
	assert runner.invoke(app, ["dashboard", "--port", "7331"]).exit_code != 0
	assert runner.invoke(app, ["dash", "--host", "0.0.0.0"]).exit_code != 0


def test_cluster_autoscale_command_is_removed() -> None:
	result = runner.invoke(app, ["cluster", "autoscale", "web", "--cpu", "80:40"])
	assert result.exit_code != 0
	assert "No such command" in result.output


@pytest.mark.parametrize(
	("option", "value"),
	[
		("--health-http", "http://localhost:8000"),
		("--health-tcp", "localhost:9000"),
		("--health-interval", "10"),
		("--health-timeout", "2"),
		("--health-failures", "3"),
		("--autoscale", "cpu:80:40"),
		("--autoscale-cooldown", "15"),
		("--autoscale-step", "2"),
		("--user", "nobody"),
		("--nice", "5"),
		("--ionice", "idle"),
		("--docker-image", "alpine"),
		("--docker-ports", "8080:80"),
		("--docker-volumes", "data:/data"),
		("--docker-engine", "docker"),
		("--cpus", "1.5"),
		("--memory", "512M"),
		("--pids-limit", "10"),
	],
)
def test_removed_run_options_are_rejected(option: str, value: str) -> None:
	result = runner.invoke(app, ["run", option, value, "true"])
	assert result.exit_code != 0
	assert "No such option" in result.output


def test_list_and_status_are_read_only(state: State, wait_for) -> None:
	info = start_process(state, "sleep 0.1", name="short", restart=True)
	wait_for(lambda: not psutil.pid_exists(info.pid) or psutil.Process(info.pid).status() == psutil.STATUS_ZOMBIE)
	before = state.store.state_file.read_text()

	list_result = runner.invoke(app, ["list"])
	status_result = runner.invoke(app, ["status", "short"])

	assert list_result.exit_code == 0, list_result.output
	assert status_result.exit_code == 0, status_result.output
	assert "short" in list_result.stdout
	assert "short" in status_result.stdout
	assert state.store.state_file.read_text() == before
	current = State().find_process_by_name("short")
	assert current is not None
	assert current.pid == info.pid
	assert current.started_at == info.started_at
