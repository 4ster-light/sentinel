"""Removed configuration keys and config parsing edge cases"""

from pathlib import Path

import pytest

from sentinel_core.config import ConfigError, discover_config, load_config
from sentinel_core.config.file import REMOVED_PROCESS_KEYS


@pytest.mark.parametrize("key", sorted(REMOVED_PROCESS_KEYS))
def test_removed_process_key_explains_its_replacement(tmp_path: Path, key: str) -> None:
	value = "true" if key == "restart" else "1"
	if key in {"docker", "health_http", "health_tcp", "user", "ionice", "memory"}:
		value = '"x"'
	if key == "docker":
		value = '{ image = "nginx" }'
	if key == "autoscale":
		value = '["cpu:80:40"]'
	path = tmp_path / "sentinel.toml"
	path.write_text(f'[processes.api]\ncmd = "true"\n{key} = {value}\n')

	with pytest.raises(ConfigError) as exc_info:
		load_config(path)

	message = str(exc_info.value)
	assert message == f"{path}: process 'api': '{key}' was removed in 1.0; {REMOVED_PROCESS_KEYS[key]}"


def test_discover_config_in_explicit_directory_and_yml_parsing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	other_dir = tmp_path / "other"
	other_dir.mkdir()
	monkeypatch.chdir(other_dir)

	project_dir = tmp_path / "project"
	project_dir.mkdir()
	yml_file = project_dir / "sentinel.yml"
	yml_file.write_text("processes:\n  api:\n    cmd: sleep 1\n")

	assert discover_config(project_dir) == yml_file
	specs = load_config(yml_file)
	assert specs["api"].cmd == "sleep 1"


@pytest.mark.parametrize("key", ["env_file", "cwd", "scale"])
def test_invalid_optional_string_cites_path_and_process(tmp_path: Path, key: str) -> None:
	path = tmp_path / "sentinel.toml"
	path.write_text(f'[processes.api]\ncmd = "true"\n{key} = 123\n')

	with pytest.raises(ConfigError) as exc_info:
		load_config(path)

	assert str(exc_info.value) == f"{path}: process 'api': '{key}' must be a string"


def test_load_config_cites_validation_errors(tmp_path: Path) -> None:
	path = tmp_path / "sentinel.toml"
	path.write_text('[processes.api]\ncmd = "true"\ninstances = 0\n')

	with pytest.raises(ConfigError) as exc_info:
		load_config(path)

	assert str(exc_info.value) == f"{path}: process 'api': --instances must be at least 1"


def test_run_up_fixed_instances_and_crashed_restart(tmp_path: Path) -> None:
	from sentinel_core.config import run_up
	from sentinel_core.models import ProcessInfo
	from sentinel_core.state import State

	path = tmp_path / "sentinel.toml"
	path.write_text('[processes.worker]\ncmd = "sleep 30"\ninstances = 2\n\n[processes.crashed]\ncmd = "sleep 30"\n')
	state = State()
	state.add_process(
		ProcessInfo(
			id=9,
			pid=999999,
			name="crashed",
			cmd="sleep 30",
			cwd=str(tmp_path),
			restart=False,
			stopped=False,
			started_at="2026-01-01T00:00:00",
			stdout_log="",
			stderr_log="",
		)
	)

	specs = load_config(path)
	report = run_up(state, path, specs)
	try:
		names = {info.name for info in report.started}
		assert names == {"worker-1", "worker-2", "crashed"}
		reloaded = State()
		w1 = reloaded.find_process_by_name("worker-1")
		w2 = reloaded.find_process_by_name("worker-2")
		assert w1 is not None
		assert w2 is not None
		assert w1.cluster_min == 2
		assert w1.cluster_max == 2
		assert w2.cluster_min == 2
		assert w2.cluster_max == 2
		assert w1.id is not None
		assert w2.id is not None
	finally:
		from sentinel_core.process import batch_stop_processes

		reloaded = State()
		batch_stop_processes(reloaded, reloaded.list_processes(), force=True)
