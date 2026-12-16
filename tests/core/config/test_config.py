"""Tests for the configuration file loader and the up reconciliation"""

import contextlib
import os
import signal
from pathlib import Path

import pytest

from sentinel_core.config import ConfigError, discover_config, load_config, run_up
from sentinel_core.process import managed_process, start_process, stop_process
from sentinel_core.state import State

TOML_STACK = """\
[processes.host]
cmd = "python app.py"
restart = true
env_file = ".env"
cwd = "/srv/app"
startup_timeout = 30

[processes.farm]
cmd = "python worker.py"
scale = "2-4"

[processes.pair]
cmd = "sleep 60"
instances = 2

[processes.late]
cmd = "sleep 60"
depends_on = ["host"]
"""

YAML_STACK = """\
processes:
  host:
    cmd: python app.py
    restart: true
    env_file: .env
    cwd: /srv/app
    startup_timeout: 30
  farm:
    cmd: python worker.py
    scale: 2-4
  pair:
    cmd: sleep 60
    instances: 2
  late:
    cmd: sleep 60
    depends_on:
      - host
"""

FRESH_STACK = """\
[processes.db]
cmd = "sleep 300"

[processes.web]
cmd = "sleep 300"
depends_on = ["db"]
"""


def write_stack(tmp_path: Path, filename: str, content: str) -> Path:
	path = tmp_path / filename
	path.write_text(content)
	return path


class TestLoadConfig:
	def test_toml_and_yaml_stacks_parse_identically(self, tmp_path):
		toml_stack = write_stack(tmp_path, "stack.toml", TOML_STACK)
		yaml_stack = write_stack(tmp_path, "stack.yaml", YAML_STACK)

		assert load_config(toml_stack) == load_config(yaml_stack)

	def test_the_table_key_names_the_process(self, tmp_path):
		path = write_stack(tmp_path, "stack.toml", '[processes.web]\ncmd = "sleep 60"\n')

		specs = load_config(path)

		assert list(specs) == ["web"]
		assert specs["web"].cmd == "sleep 60"
		assert specs["web"].name == "web"

	def test_discovery_prefers_toml_over_yaml(self, tmp_path):
		write_stack(tmp_path, "sentinel.toml", '[processes.web]\ncmd = "sleep 60"\n')
		write_stack(tmp_path, "sentinel.yaml", "processes:\n  web:\n    cmd: sleep 61\n")
		write_stack(tmp_path, "sentinel.yml", "processes:\n  web:\n    cmd: sleep 62\n")

		assert discover_config() == tmp_path / "sentinel.toml"

	def test_discovery_falls_back_to_yaml_then_yml(self, tmp_path):
		write_stack(tmp_path, "sentinel.yaml", "processes:\n  web:\n    cmd: sleep 61\n")
		write_stack(tmp_path, "sentinel.yml", "processes:\n  web:\n    cmd: sleep 62\n")

		assert discover_config() == tmp_path / "sentinel.yaml"
		(tmp_path / "sentinel.yaml").unlink()

		assert discover_config() == tmp_path / "sentinel.yml"
		(tmp_path / "sentinel.yml").unlink()

		assert discover_config() is None

	def test_invalid_toml_is_rejected(self, tmp_path):
		path = write_stack(tmp_path, "stack.toml", "processes = [\n")

		with pytest.raises(ConfigError, match="Invalid TOML"):
			load_config(path)

	def test_invalid_yaml_is_rejected(self, tmp_path):
		path = write_stack(tmp_path, "stack.yaml", "processes:\n  web:\n   cmd: [unclosed\n")

		with pytest.raises(ConfigError, match="Invalid YAML"):
			load_config(path)

	def test_missing_processes_table_is_rejected(self, tmp_path):
		path = write_stack(tmp_path, "stack.toml", 'title = "stack"\n')

		with pytest.raises(ConfigError, match="must define a 'processes' table"):
			load_config(path)

	def test_restart_must_be_a_boolean(self, tmp_path):
		path = write_stack(tmp_path, "stack.toml", '[processes.web]\ncmd = "sleep 60"\nrestart = "yes"\n')

		with pytest.raises(ConfigError, match="'restart' must be a boolean"):
			load_config(path)

	def test_instances_rejects_a_boolean(self, tmp_path):
		path = write_stack(tmp_path, "stack.toml", '[processes.web]\ncmd = "sleep 60"\ninstances = true\n')

		with pytest.raises(ConfigError, match="'instances' must be an integer"):
			load_config(path)

	def test_depends_on_must_be_a_list_of_strings(self, tmp_path):
		path = write_stack(tmp_path, "stack.toml", '[processes.web]\ncmd = "sleep 60"\ndepends_on = "db"\n')

		with pytest.raises(ConfigError, match="'depends_on' must be a list of strings"):
			load_config(path)

	def test_scale_must_be_a_string(self, tmp_path):
		path = write_stack(tmp_path, "stack.toml", '[processes.web]\ncmd = "sleep 60"\nscale = 3\n')

		with pytest.raises(ConfigError, match="'scale' must be a string"):
			load_config(path)


@pytest.fixture(autouse=True)
def kill_leftover_processes(state: State):
	yield
	for info in State(state_dir=state.store.state_dir).list_processes():
		if info.pid > 0 and not info.stopped:
			with contextlib.suppress(ProcessLookupError, PermissionError):
				os.killpg(info.pid, signal.SIGKILL)


class TestRunUp:
	def test_starts_a_fresh_stack_in_dependency_order(self, state: State, tmp_path):
		path = write_stack(tmp_path, "stack.toml", FRESH_STACK)

		report = run_up(state, path, load_config(path))

		assert [info.name for info in report.started] == ["db", "web"]
		assert report.expected == ["db", "web"]
		assert report.skipped_running == []
		assert report.conflicts == []
		assert report.failed == []
		for name in ("db", "web"):
			info = state.find_process_by_name(name)
			assert info is not None
			assert managed_process(info) is not None

	def test_a_second_run_skips_running_processes(self, state: State, tmp_path):
		path = write_stack(tmp_path, "stack.toml", FRESH_STACK)
		run_up(state, path, load_config(path))
		pids = {info.name: info.pid for info in state.list_processes()}

		report = run_up(state, path, load_config(path))

		assert report.started == []
		assert report.skipped_running == ["db", "web"]
		assert {info.name: info.pid for info in state.list_processes()} == pids

	def test_restarts_a_stopped_process_with_its_recorded_settings(self, state: State, tmp_path):
		path = write_stack(tmp_path, "stack.toml", FRESH_STACK)
		run_up(state, path, load_config(path))
		stopped = stop_process(state, "web")

		report = run_up(state, path, load_config(path))

		assert [info.name for info in report.started] == ["web"]
		assert report.skipped_running == ["db"]
		restarted = state.find_process_by_name("web")
		assert restarted is not None
		assert restarted.pid != stopped.pid
		assert managed_process(restarted) is not None

	def test_reports_a_conflict_when_the_recorded_cmd_differs(self, state: State, tmp_path):
		start_process(state, "sleep 999", name="web")
		path = write_stack(tmp_path, "stack.toml", '[processes.web]\ncmd = "sleep 300"\n')

		report = run_up(state, path, load_config(path))

		assert report.conflicts == [("web", "sleep 999")]
		assert report.started == []
		existing = state.find_process_by_name("web")
		assert existing is not None
		assert existing.cmd == "sleep 999"

	def test_auto_creates_groups_idempotently(self, state: State, tmp_path):
		path = write_stack(tmp_path, "stack.toml", '[processes.web]\ncmd = "sleep 300"\ngroup = "api"\n')

		first = run_up(state, path, load_config(path))

		assert first.groups_created == ["api"]
		info = state.find_process_by_name("web")
		assert info is not None
		assert info.group == "api"

		second = run_up(state, path, load_config(path))

		assert second.groups_created == []
		assert state.get_group("api") is not None
		assert second.skipped_running == ["web"]

	def test_a_dependency_on_a_clustered_process_is_rejected(self, state: State, tmp_path):
		path = write_stack(
			tmp_path,
			"stack.toml",
			'[processes.db]\ncmd = "sleep 300"\ninstances = 2\n\n[processes.web]\ncmd = "sleep 300"\ndepends_on = ["db"]\n',
		)

		with pytest.raises(ConfigError, match="cannot depend on the clustered process 'db'"):
			run_up(state, path, load_config(path))

		assert state.list_processes() == []

	def test_an_unknown_dependency_is_rejected(self, state: State, tmp_path):
		path = write_stack(tmp_path, "stack.toml", '[processes.web]\ncmd = "sleep 300"\ndepends_on = ["ghost"]\n')

		with pytest.raises(ConfigError, match="neither in the file nor recorded"):
			run_up(state, path, load_config(path))

		assert state.list_processes() == []

	def test_a_stopped_dependency_outside_the_file_fails_cleanly(self, state: State, tmp_path):
		start_process(state, "sleep 999", name="db")
		stop_process(state, "db")
		path = write_stack(tmp_path, "stack.toml", '[processes.web]\ncmd = "sleep 300"\ndepends_on = ["db"]\n')

		with pytest.raises(ConfigError, match="neither in this batch nor running"):
			run_up(state, path, load_config(path))

		assert state.find_process_by_name("web") is None
		db_info = state.find_process_by_name("db")
		assert db_info is not None
		assert db_info.stopped

	def test_cluster_expansion_colliding_with_a_table_key_is_rejected(self, state: State, tmp_path):
		path = write_stack(
			tmp_path,
			"stack.toml",
			'[processes.farm]\ncmd = "sleep 300"\nscale = "1-2"\n\n[processes.farm-1]\ncmd = "sleep 300"\n',
		)

		with pytest.raises(ConfigError, match="'farm-1' is defined twice"):
			run_up(state, path, load_config(path))

	def test_scale_starts_the_minimum_with_cluster_fields(self, state: State, tmp_path):
		path = write_stack(tmp_path, "stack.toml", '[processes.farm]\ncmd = "sleep 300"\nscale = "1-3"\n')

		report = run_up(state, path, load_config(path))

		assert [info.name for info in report.started] == ["farm-1"]
		assert report.expected == ["farm-1"]
		info = state.find_process_by_name("farm-1")
		assert info is not None
		assert info.cluster == "farm"
		assert info.cluster_index == 1
		assert info.cluster_min == 1
		assert info.cluster_max == 3
