import threading
from pathlib import Path

import pytest
from typer.testing import CliRunner

from sentinel_core.state import State

runner = CliRunner()


def test_regression_stale_save_cannot_overwrite_another_writer(tmp_path: Path) -> None:
	first = State(state_dir=tmp_path / "state")
	stale = State(state_dir=first.store.state_dir)
	first.create_group("keep-me")
	with pytest.raises(ValueError, match="changed on disk"):
		stale.save()
	assert State(state_dir=first.store.state_dir).get_group("keep-me") is not None


def test_regression_concurrent_start_has_one_owner(state: State, spawn_process, monkeypatch) -> None:
	from concurrent.futures import ThreadPoolExecutor

	import sentinel_core.process.lifecycle as process
	from sentinel_core.process import start_process

	entered = threading.Event()
	release = threading.Event()
	original = process.subprocess.Popen

	class Gated(original):
		def __init__(self, *args, **kwargs) -> None:
			entered.set()
			assert release.wait(5)
			super().__init__(*args, **kwargs)

	monkeypatch.setattr(process.subprocess, "Popen", Gated)

	def launch(current: State) -> bool:
		try:
			start_process(current, "sleep 60", name="same")
			return True
		except ValueError:
			return False

	states = [State(state_dir=state.store.state_dir) for _ in range(2)]
	with ThreadPoolExecutor(max_workers=2) as pool:
		first = pool.submit(launch, states[0])
		assert entered.wait(5)
		second = pool.submit(launch, states[1])
		release.set()
		assert sorted([first.result(timeout=5), second.result(timeout=5)]) == [False, True]
	assert len(State(state_dir=state.store.state_dir).list_processes()) == 1
