"""Compatibility tests for state files written before 1.0"""

import json
import shutil
from pathlib import Path

from sentinel_core.state import State
from sentinel_core.state.facade import get_log_paths

FIXTURE = Path(__file__).resolve().parents[2] / "support" / "fixtures" / "state-v0.3.4.json"


def _copy_fixture(state_dir: Path) -> Path:
	state_dir.mkdir(parents=True, exist_ok=True)
	target = state_dir / "state.json"
	shutil.copy(FIXTURE, target)
	return target


def test_legacy_state_loads_and_drops_removed_sections(tmp_path: Path) -> None:
	state_dir = tmp_path / "state"
	state_file = _copy_fixture(state_dir)

	state = State(state_dir=state_dir)

	assert state.load_warnings == []
	assert state.next_id == 5
	info = state.find_process_by_name("api")
	assert info is not None
	assert info.cmd == "python app.py"
	assert info.env == {"PORT": "8000"}
	assert info.group == "web"
	assert info.restart is True
	assert info.env_file == "/srv/app.env"
	assert info.create_time == 1767225600.0
	assert info.stopped is False
	assert not hasattr(info, "user")
	assert not hasattr(info, "autoscale")
	assert not hasattr(info, "health_check")
	assert not hasattr(info, "docker")
	assert state.get_port(8000) is not None
	assert state.get_group("web") is not None

	state.save()

	saved = json.loads(state_file.read_text())
	assert "remotes" not in saved
	assert saved["processes"]["1"]["name"] == "api"


def test_legacy_process_ignores_removed_fields_on_update(tmp_path: Path) -> None:
	state_dir = tmp_path / "state"
	_copy_fixture(state_dir)
	state = State(state_dir=state_dir)
	info = state.find_process_by_name("api")
	assert info is not None
	info.stopped = True

	state.add_process(info)

	saved = json.loads((state_dir / "state.json").read_text())
	record = saved["processes"]["1"]
	assert record["stopped"] is True
	assert "user" not in record
	assert "autoscale" not in record
	assert "health_check" not in record
	assert "docker" not in record
	assert "cgroup" not in record
	assert "nice" not in record
	stdout, stderr = get_log_paths("api")
	assert stdout.name.endswith(".stdout.log")
	assert stderr.name.endswith(".stderr.log")
