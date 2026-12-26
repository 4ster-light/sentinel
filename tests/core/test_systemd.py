"""Tests for the systemd unit renderer"""

from pathlib import Path

import pytest

from sentinel_core.models import ProcessInfo
from sentinel_core.state import State
from sentinel_core.systemd import render_systemd_group, render_systemd_service, unit_name


def _process(
	name: str = "api",
	*,
	id: int = 1,
	cmd: str = "python app.py",
	cwd: str = "/srv/app",
	restart: bool = False,
	env_file: str | None = None,
	secrets_file: str | None = None,
) -> ProcessInfo:
	return ProcessInfo(
		id=id,
		pid=0,
		name=name,
		cmd=cmd,
		cwd=cwd,
		restart=restart,
		started_at="",
		stdout_log="",
		stderr_log="",
		env_file=env_file,
		secrets_file=secrets_file,
	)


class TestUnitName:
	def test_prefixes_and_sanitises(self) -> None:
		assert unit_name("web app/one") == "sentinel-web_app_one.service"

	def test_rejects_an_empty_name(self) -> None:
		with pytest.raises(ValueError, match="cannot be empty"):
			unit_name("   ")


class TestSingleUnit:
	def test_includes_handoff_and_service_settings(self) -> None:
		info = _process(
			name="api",
			cmd="python app.py --value $HOME && date +%s",
			cwd="/srv/app",
			restart=True,
			env_file="/srv/app.env",
			secrets_file="/srv/secrets.env",
		)

		unit = render_systemd_service(info)

		assert "# sentinel-api.service" in unit
		assert "#   sentinel stop api" in unit
		assert "#   systemctl --user enable --now sentinel-api.service" in unit
		assert 'WorkingDirectory="/srv/app"' in unit
		assert 'ExecStart=/bin/sh -c "python app.py --value $$HOME && date +%%s"' in unit
		assert "EnvironmentFile=/srv/app.env" in unit
		assert "EnvironmentFile=/srv/secrets.env" in unit
		assert "KillMode=control-group" in unit
		assert "KillSignal=SIGTERM" in unit
		assert "TimeoutStopSec=10" in unit
		assert "StandardOutput=journal" in unit
		assert "StandardError=journal" in unit
		assert "Restart=on-failure" in unit
		assert "WantedBy=default.target" in unit

	def test_without_restart_or_env_files(self) -> None:
		unit = render_systemd_service(_process())

		assert "Restart=no" in unit
		assert "EnvironmentFile=" not in unit

	def test_rejects_newlines_in_the_command(self) -> None:
		with pytest.raises(ValueError, match="newlines"):
			render_systemd_service(_process(cmd="value\nExecStart=/bin/false"))

	def test_rejects_newlines_in_the_working_directory(self) -> None:
		with pytest.raises(ValueError, match="newlines"):
			render_systemd_service(_process(cwd="value\nExecStart=/bin/false"))

	def test_rejects_newlines_in_the_env_file(self) -> None:
		with pytest.raises(ValueError, match="newlines"):
			render_systemd_service(_process(env_file="value\nExecStart=/bin/false"))


class TestGroupUnit:
	def test_renders_a_template_unit_and_target(self) -> None:
		members = [
			_process(name="web-1", id=1),
			_process(name="web-2", id=2),
		]

		output = render_systemd_group("web", members)

		assert "# sentinel-web@.service" in output
		assert "# sentinel-web.target" in output
		assert "#   sentinel group stop web" in output
		assert "Description=Sentinel process group web: %i" in output
		assert "Wants=sentinel-web@web-1.service sentinel-web@web-2.service" in output
		target_section = output.split("# sentinel-web.target", 1)[1]
		assert "[Install]\nWantedBy=default.target" in target_section

	def test_quotes_names_with_spaces_in_handoff_commands(self) -> None:
		unit = render_systemd_service(_process(name="web app"))
		assert "#   sentinel stop 'web app'" in unit

	def test_rejects_an_empty_group(self) -> None:
		with pytest.raises(ValueError, match="has no processes"):
			render_systemd_group("web", [])

	def test_rejects_mixed_commands_or_settings(self) -> None:
		members = [_process(name="web-1"), _process(name="web-2", cmd="python other.py")]

		with pytest.raises(ValueError, match="mixes commands or launch settings"):
			render_systemd_group("web", members)

	def test_rejects_duplicate_sanitised_instance_names(self) -> None:
		members = [_process(name="web 1"), _process(name="web_1")]

		with pytest.raises(ValueError, match="duplicate unit instance names"):
			render_systemd_group("web", members)

	def test_group_cli_reads_recorded_members(self, state: State) -> None:
		state.create_group("web")
		for ident, name in ((1, "web-1"), (2, "web-2")):
			info = _process(name=name, id=ident)
			state.add_process(info)
			state.add_process_to_group("web", ident)

		output = render_systemd_group("web", state.get_processes_in_group("web"))

		assert "sentinel-web@web-1.service" in output
		assert Path("/srv/app") is not None
