"""Tests for the generated unit command output"""

import pytest
from typer.testing import CliRunner

from sentinel_cli import app
from sentinel_core.models import ProcessInfo
from sentinel_core.process import start_process
from sentinel_core.state import State

runner = CliRunner()


def test_unit_systemd_output_is_plain_text(state: State, monkeypatch) -> None:
	monkeypatch.setenv("FORCE_COLOR", "1")
	monkeypatch.delenv("NO_COLOR", raising=False)
	info = start_process(state, "echo hello", name="service")

	result = runner.invoke(app, ["unit", "systemd", "service"])

	assert result.exit_code == 0, result.output
	assert "\x1b" not in result.stdout
	assert 'ExecStart=/bin/sh -c "echo hello"' in result.stdout
	assert f'WorkingDirectory="{info.cwd}"' in result.stdout
	assert "KillMode=control-group" in result.stdout
	assert "StandardOutput=journal" in result.stdout
	assert "systemctl --user enable --now sentinel-service.service" in result.stdout
	assert "sentinel stop service" in result.stdout


def test_unit_systemd_includes_environment_files(state: State) -> None:
	info = ProcessInfo(
		id=1,
		pid=0,
		name="api",
		cmd="python app.py",
		cwd="/srv/app",
		restart=True,
		started_at="",
		stdout_log="",
		stderr_log="",
		env_file="/srv/app.env",
		secrets_file="/srv/secrets.env",
	)
	state.add_process(info)

	result = runner.invoke(app, ["unit", "systemd", "api"])

	assert result.exit_code == 0, result.output
	assert "EnvironmentFile=/srv/app.env" in result.stdout
	assert "EnvironmentFile=/srv/secrets.env" in result.stdout
	assert "Restart=on-failure" in result.stdout


def test_unit_systemd_rejects_directive_injection() -> None:
	from sentinel_core.systemd import render_systemd_service

	info = ProcessInfo(
		id=1,
		pid=0,
		name="service",
		cmd="true",
		cwd="/tmp\nExecStart=/bin/false",
		restart=False,
		started_at="",
		stdout_log="",
		stderr_log="",
	)

	with pytest.raises(ValueError, match="newlines"):
		render_systemd_service(info)
