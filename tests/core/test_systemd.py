"""Tests for the systemd unit renderer"""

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
		with pytest.raises(ValueError, match=r"^Process or group name cannot be empty$"):
			unit_name("   ")


class TestSingleUnit:
	def test_renders_exact_unit_with_escaping_and_env_files(self) -> None:
		info = _process(
			name="apiX",
			cmd='python "app\\X.py" --value $HOME && date +%s',
			cwd="/srv/appX",
			restart=True,
			env_file="/srv/app.env",
			secrets_file="/srv/secrets.env",
		)

		unit = render_systemd_service(info)

		expected = (
			"# sentinel-apiX.service\n"
			"# Stop the Sentinel-managed instance first:\n"
			"#   sentinel stop apiX\n"
			"# Then load and enable the unit:\n"
			"#   systemctl --user daemon-reload\n"
			"#   systemctl --user enable --now sentinel-apiX.service\n"
			"\n"
			"[Unit]\n"
			"Description=Sentinel process: apiX\n"
			"After=network.target\n"
			"\n"
			"[Service]\n"
			"Type=simple\n"
			'WorkingDirectory="/srv/appX"\n'
			'ExecStart=/bin/sh -c "python \\"app\\\\X.py\\" --value $$HOME && date +%%s"\n'
			"EnvironmentFile=/srv/app.env\n"
			"EnvironmentFile=/srv/secrets.env\n"
			"KillMode=control-group\n"
			"KillSignal=SIGTERM\n"
			"TimeoutStopSec=10\n"
			"StandardOutput=journal\n"
			"StandardError=journal\n"
			"Restart=on-failure\n"
			"\n"
			"[Install]\n"
			"WantedBy=default.target\n"
		)
		assert unit == expected

	def test_without_restart_or_env_files(self) -> None:
		unit = render_systemd_service(_process())

		assert "\nRestart=no\n" in unit
		assert "EnvironmentFile=" not in unit

	@pytest.mark.parametrize("bad_char", ["\n", "\r", "\0"])
	def test_rejects_control_characters_in_fields(self, bad_char: str) -> None:
		with pytest.raises(ValueError, match=r"^Unit fields cannot contain newlines or NUL bytes$"):
			render_systemd_service(_process(cmd=f"value{bad_char}ExecStart=/bin/false"))

	def test_rejects_newlines_in_working_directory_and_env_files(self) -> None:
		with pytest.raises(ValueError, match=r"^Unit fields cannot contain newlines or NUL bytes$"):
			render_systemd_service(_process(cwd="value\nExecStart=/bin/false"))
		with pytest.raises(ValueError, match=r"^Unit fields cannot contain newlines or NUL bytes$"):
			render_systemd_service(_process(env_file="value\nExecStart=/bin/false"))
		with pytest.raises(ValueError, match=r"^Unit fields cannot contain newlines or NUL bytes$"):
			render_systemd_service(_process(secrets_file="value\nExecStart=/bin/false"))

	def test_quotes_names_with_spaces_in_handoff_commands(self) -> None:
		unit = render_systemd_service(_process(name="web app"))
		assert "#   sentinel stop 'web app'\n" in unit


class TestGroupUnit:
	def test_renders_exact_template_unit_and_target(self) -> None:
		members = [
			_process(name="web-1", id=1),
			_process(name="web-2", id=2),
		]

		output = render_systemd_group("web", members)

		expected = (
			"# sentinel-web@.service\n"
			"# Stop the Sentinel-managed instances first:\n"
			"#   sentinel group stop web\n"
			"# Then load and enable the target:\n"
			"#   systemctl --user daemon-reload\n"
			"#   systemctl --user enable --now sentinel-web.target\n"
			"\n"
			"[Unit]\n"
			"Description=Sentinel process group web: %i\n"
			"After=network.target\n"
			"\n"
			"[Service]\n"
			"Type=simple\n"
			'WorkingDirectory="/srv/app"\n'
			'ExecStart=/bin/sh -c "python app.py"\n'
			"KillMode=control-group\n"
			"KillSignal=SIGTERM\n"
			"TimeoutStopSec=10\n"
			"StandardOutput=journal\n"
			"StandardError=journal\n"
			"Restart=no\n"
			"\n"
			"[Install]\n"
			"WantedBy=default.target\n"
			"\n"
			"# sentinel-web.target\n"
			"[Unit]\n"
			"Description=Sentinel process group: web\n"
			"Wants=sentinel-web@web-1.service sentinel-web@web-2.service\n"
			"\n"
			"[Install]\n"
			"WantedBy=default.target\n"
		)
		assert output == expected

	def test_rejects_an_empty_group(self) -> None:
		with pytest.raises(ValueError, match=r"^Group 'web' has no processes$"):
			render_systemd_group("web", [])

	def test_rejects_mixed_commands_or_settings(self) -> None:
		members = [_process(name="web-1"), _process(name="web-2", cmd="python other.py")]

		with pytest.raises(
			ValueError,
			match=r"^Group 'web' mixes commands or launch settings that need separate units; run 'sentinel unit systemd <name>' for each process$",
		):
			render_systemd_group("web", members)

	def test_rejects_duplicate_sanitised_instance_names(self) -> None:
		members = [_process(name="web 1"), _process(name="web_1")]

		with pytest.raises(ValueError, match=r"^Group 'web' has duplicate unit instance names after sanitising$"):
			render_systemd_group("web", members)

	def test_group_cli_reads_recorded_members(self, state: State) -> None:
		state.create_group("web")
		for ident, name in ((1, "web-1"), (2, "web-2")):
			info = _process(name=name, id=ident)
			state.add_process(info)
			state.add_process_to_group("web", ident)

		output = render_systemd_group("web", state.get_processes_in_group("web"))

		assert "sentinel-web@web-1.service" in output
