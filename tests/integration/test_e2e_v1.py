"""End-to-end verification of the Sentinel v1 CLI surface."""

import json
import shutil
import sys
import time
from pathlib import Path

import pytest
from typer.testing import CliRunner

from sentinel_cli import app
from sentinel_core.state import State

runner = CliRunner()
FIXTURE_V034 = Path(__file__).resolve().parents[1] / "support" / "fixtures" / "state-v0.3.4.json"


def _wait_for_log_text(name: str, expected: str, timeout: float = 5.0) -> str:
	deadline = time.monotonic() + timeout
	last = ""
	while time.monotonic() < deadline:
		res = runner.invoke(app, ["logs", name])
		last = res.stdout
		if expected in last:
			return last
		time.sleep(0.1)
	return last


class TestE2EV1Surface:
	def test_full_process_lifecycle_and_env_file(self, tmp_path: Path) -> None:
		env_file = tmp_path / "app.env"
		env_file.write_text("GREETING=hello-v1\n")
		work_dir = tmp_path / "work"
		work_dir.mkdir()

		script = f"{sys.executable} -c \"import os, time; print(os.environ['GREETING'], os.getcwd(), flush=True); time.sleep(30)\""
		start = runner.invoke(
			app,
			[
				"run",
				"--shell",
				script,
				"--name",
				"app",
				"--cwd",
				str(work_dir),
				"--env-file",
				str(env_file),
				"--restart",
			],
		)
		assert start.exit_code == 0, start.output
		assert "Started" in start.stdout

		try:
			log_output = _wait_for_log_text("app", "hello-v1")
			assert "hello-v1" in log_output
			assert str(work_dir) in "".join(log_output.splitlines())

			listed = runner.invoke(app, ["list"])
			assert listed.exit_code == 0
			assert "app" in listed.stdout

			status = runner.invoke(app, ["status", "app"])
			assert status.exit_code == 0
			assert "app" in status.stdout
			assert "running" in status.stdout

			dash = runner.invoke(app, ["dash", "--once"], env={"COLUMNS": "200"})
			dashboard = runner.invoke(app, ["dashboard", "--once"], env={"COLUMNS": "200"})
			assert dash.exit_code == 0
			assert dashboard.exit_code == 0
			assert "app" in dash.stdout
			assert "app" in dashboard.stdout

			unit = runner.invoke(app, ["unit", "systemd", "app"])
			assert unit.exit_code == 0, unit.output
			assert f'WorkingDirectory="{work_dir}"' in unit.stdout
			assert f"EnvironmentFile={env_file}" in unit.stdout
			assert "KillMode=control-group" in unit.stdout
			assert "Restart=on-failure" in unit.stdout
			assert "systemctl --user enable --now sentinel-app.service" in unit.stdout

			restarted = runner.invoke(app, ["restart", "app"])
			assert restarted.exit_code == 0
			assert "Restarted" in restarted.stdout

			stopped = runner.invoke(app, ["stop", "app"])
			assert stopped.exit_code == 0
			assert "Stopped" in stopped.stdout
		finally:
			runner.invoke(app, ["stopall", "--force"])

	def test_list_and_status_are_strictly_read_only(self) -> None:
		start = runner.invoke(
			app,
			["run", "--name", "oneshot", "--restart", "--", sys.executable, "-c", "import time; time.sleep(0.1)"],
		)
		assert start.exit_code == 0, start.output

		state = State()
		original = state.find_process_by_name("oneshot")
		assert original is not None
		original_pid = original.pid

		deadline = time.monotonic() + 5.0
		while time.monotonic() < deadline:
			status_res = runner.invoke(app, ["status", "oneshot"])
			if "running" not in status_res.stdout.lower():
				break
			time.sleep(0.1)

		list_res = runner.invoke(app, ["list"])
		assert list_res.exit_code == 0
		status_res = runner.invoke(app, ["status", "oneshot"])
		assert status_res.exit_code == 0

		reloaded = State().find_process_by_name("oneshot")
		assert reloaded is not None
		assert reloaded.pid == original_pid

		cleaned = runner.invoke(app, ["clean"])
		assert cleaned.exit_code == 0
		assert "oneshot" in cleaned.stdout
		assert State().find_process_by_name("oneshot") is None

	def test_up_workflow_with_dependencies_secrets_groups_and_clusters(self, tmp_path: Path) -> None:
		secrets = tmp_path / "secrets.env"
		secrets.write_text("API_TOKEN=super-secret-value\n")

		config = tmp_path / "sentinel.toml"
		config.write_text(
			f'secrets_file = "{secrets}"\n\n'
			"[processes.db]\n"
			f"cmd = \"{sys.executable} -c 'import time; time.sleep(30)'\"\n"
			'group = "backend"\n\n'
			"[processes.api]\n"
			f'cmd = "{sys.executable} -c \'import os, time; print(os.environ[\\"API_TOKEN\\"], flush=True); time.sleep(30)\'"\n'
			'depends_on = ["db"]\n'
			'group = "backend"\n\n'
			"[processes.worker]\n"
			f"cmd = \"{sys.executable} -c 'import time; time.sleep(30)'\"\n"
			'scale = "2-4"\n'
			'group = "workers"\n'
		)

		try:
			first_up = runner.invoke(app, ["up", "--config", str(config)])
			assert first_up.exit_code == 0, first_up.output
			assert "db" in first_up.stdout
			assert "api" in first_up.stdout
			assert "worker-1" in first_up.stdout
			assert "worker-2" in first_up.stdout

			assert "super-secret-value" in _wait_for_log_text("api", "super-secret-value")

			second_up = runner.invoke(app, ["up", "--config", str(config)])
			assert second_up.exit_code == 0, second_up.output
			assert "already running" in second_up.stdout.lower()

			group_unit = runner.invoke(app, ["unit", "systemd", "--group", "workers"])
			assert group_unit.exit_code == 0, group_unit.output
			assert "sentinel-workers@.service" in group_unit.stdout
			assert "Wants=sentinel-workers@worker-1.service sentinel-workers@worker-2.service" in group_unit.stdout

			scaled = runner.invoke(app, ["cluster", "scale", "worker", "3"])
			assert scaled.exit_code == 0, scaled.output
			assert State().find_process_by_name("worker-3") is not None

			# Conflicting command in config warns the user
			conflict_config = tmp_path / "conflict.toml"
			conflict_config.write_text('[processes.db]\ncmd = "sleep 999"\n')
			conflict_res = runner.invoke(app, ["up", "--config", str(conflict_config)])
			assert conflict_res.exit_code == 0
			assert "different command" in conflict_res.stdout
		finally:
			runner.invoke(app, ["stopall", "--force"])

	def test_upgrade_from_v034_state_and_removed_commands(self, temp_state_dir: Path) -> None:
		state_file = temp_state_dir / ".sentinel" / "state.json"
		state_file.parent.mkdir(parents=True, exist_ok=True)
		shutil.copyfile(FIXTURE_V034, state_file)

		listed = runner.invoke(app, ["list"])
		assert listed.exit_code == 0, listed.output
		assert "api" in listed.stdout

		cleaned = runner.invoke(app, ["clean"])
		assert cleaned.exit_code == 0, cleaned.output

		saved = json.loads(state_file.read_text())
		assert "remotes" not in saved

		for removed in ("remote", "startup", "metrics"):
			res = runner.invoke(app, [removed])
			assert res.exit_code != 0

	@pytest.mark.usefixtures("require_sockets")
	def test_port_and_group_cli_roundtrip(self) -> None:
		alloc = runner.invoke(app, ["port", "allocate", "--name", "e2e-http"])
		assert alloc.exit_code == 0, alloc.output

		listed = runner.invoke(app, ["port", "list", "--name", "e2e-http"])
		assert listed.exit_code == 0
		assert "e2e-http" in listed.stdout

		port_num = State().list_ports("e2e-http")[0].port
		freed = runner.invoke(app, ["port", "free", str(port_num)])
		assert freed.exit_code == 0
		assert State().list_ports("e2e-http") == []
