"""Value tests for the restart helper"""

from types import SimpleNamespace
from typing import cast

import pytest

import sentinel_core.process.status as status
from sentinel_core.models import ProcessInfo
from sentinel_core.state import State


def record() -> ProcessInfo:
	return ProcessInfo(
		id=7,
		pid=4242,
		name="api",
		cmd="python app.py",
		cwd="/srv/app",
		restart=True,
		started_at="",
		stdout_log="",
		stderr_log="",
		base_env={"A": "1"},
		group="staff",
		depends_on=["db"],
		cluster="web",
		cluster_index=2,
		cluster_min=2,
		cluster_max=4,
		env={"B": "2"},
		env_file=".env",
		startup_timeout_seconds=30.0,
		secrets_file="/srv/secrets.env",
	)


class TestRestartFromInfo:
	def test_passes_every_recorded_field(self, monkeypatch: pytest.MonkeyPatch) -> None:
		calls: list[tuple[tuple[object, ...], dict[str, object]]] = []
		sentinel = record()
		monkeypatch.setattr(
			status,
			"start_process",
			lambda *args, **kwargs: calls.append((args, kwargs)) or sentinel,
		)
		state = cast(State, SimpleNamespace())

		assert status.restart_from_info(state, record()) is sentinel

		args, kwargs = calls[0]
		assert args == (state, "python app.py")
		assert kwargs == {
			"name": "api",
			"process_id": 7,
			"base_env": {"A": "1"},
			"group": "staff",
			"depends_on": ["db"],
			"cluster": "web",
			"cluster_index": 2,
			"cluster_min": 2,
			"cluster_max": 4,
			"restart": True,
			"env": {"B": "2"},
			"env_file": ".env",
			"cwd": "/srv/app",
			"startup_timeout_seconds": 30.0,
			"secrets_file": "/srv/secrets.env",
		}
