"""Pytest configuration and shared fixtures"""

import contextlib
import os
import tempfile
import warnings
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest

import sentinel_core.isolation.cgroups as cgroups
from sentinel_core.models import ProcessInfo
from sentinel_core.state import State


@pytest.fixture
def temp_state_dir(monkeypatch: pytest.MonkeyPatch):
	"""Create a temporary state directory for testing"""
	with tempfile.TemporaryDirectory() as tmpdir:
		temp_path = Path(tmpdir)
		state_dir = temp_path / ".sentinel"
		logs_dir = state_dir / "logs"
		state_dir.mkdir(parents=True, exist_ok=True)
		logs_dir.mkdir(parents=True, exist_ok=True)

		# Patch the state module constants
		monkeypatch.setattr("sentinel_core.state.facade.STATE_DIR", state_dir)
		monkeypatch.setattr("sentinel_core.state.facade.STATE_FILE", state_dir / "state.json")
		monkeypatch.setattr("sentinel_core.state.facade.LOGS_DIR", logs_dir)
		monkeypatch.setattr("sentinel_cli.commands.daemon.STATE_DIR", state_dir)
		monkeypatch.setattr("sentinel_cli.commands.daemon.DAEMON_PID_FILE", state_dir / "daemon.pid")

		yield temp_path


@pytest.fixture
def state(temp_state_dir: Path) -> State:
	"""Create a clean State instance for testing"""
	return State()


@pytest.fixture
def temp_logs_dir(tmp_path: Path) -> Path:
	"""Create a temporary logs directory for testing"""
	logs = tmp_path / "logs"
	logs.mkdir()
	return logs


@pytest.fixture(autouse=True)
def isolated_runtime(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, temp_state_dir: Path) -> None:
	# Keep implicit .env files and terminal styling independent of the caller.
	monkeypatch.delenv("FORCE_COLOR", raising=False)
	home = tmp_path / "isolated-home"
	home.mkdir()
	monkeypatch.setenv("HOME", str(home))
	monkeypatch.setenv("SENTINEL_STATE_DIR", str(temp_state_dir / ".sentinel"))
	monkeypatch.chdir(tmp_path)


def _can_create_sockets() -> bool:
	import socket

	try:
		with socket.socket(socket.AF_INET, socket.SOCK_STREAM):
			return True
	except OSError:
		return False


@pytest.fixture
def require_sockets() -> None:
	"""Skip tests that need real sockets where the sandbox forbids creating them."""
	if not _can_create_sockets():
		pytest.skip("socket creation is not permitted in this environment")


@pytest.fixture
def spawn_process(state: State) -> Iterator[Callable[..., ProcessInfo]]:
	import signal

	import psutil

	from sentinel_core.process import start_process

	started: list[ProcessInfo] = []

	def spawn(command: str = "sleep 60", **kwargs: Any) -> ProcessInfo:
		info = start_process(state, command, **kwargs)
		started.append(info)
		return info

	yield spawn

	for info in [*started, *State(state_dir=state.store.state_dir).list_processes()]:
		try:
			os.killpg(info.pid, signal.SIGKILL)
		except ProcessLookupError:
			pass
		except PermissionError as e:
			warnings.warn(
				f"Could not clean up process group {info.pid}: {e}",
				RuntimeWarning,
				stacklevel=1,
			)
		with contextlib.suppress(psutil.NoSuchProcess, psutil.TimeoutExpired):
			psutil.Process(info.pid).wait(timeout=1)


@pytest.fixture
def wait_for() -> Callable[[Callable[[], object]], None]:
	import time

	def wait(condition: Callable[[], object]) -> None:
		deadline = time.monotonic() + 5
		while not condition():
			if time.monotonic() >= deadline:
				raise AssertionError("Condition did not become true within five seconds")
			time.sleep(0.02)

	return wait


@pytest.fixture
def pid_is_gone() -> Callable[[int], bool]:
	"""A pid counts as gone once the kernel has no entry for it or it only waits to be reaped as a zombie."""

	import psutil

	def gone(pid: int) -> bool:
		if not psutil.pid_exists(pid):
			return True
		try:
			return psutil.Process(pid).status() == psutil.STATUS_ZOMBIE
		except psutil.NoSuchProcess:
			return True

	return gone


FAKE_ENGINE_SCRIPT = """#!/bin/sh
last=""
for arg in "$@"; do last="$arg"; done
case "$1" in
	run)
		name=""
		shift
		while [ $# -gt 0 ]; do
			case "$1" in
				--name) name="$2" ;;
			esac
			shift
		done
		mkdir -p "$FAKE_ENGINE_STATE"
		echo $$ > "$FAKE_ENGINE_STATE/$name.pid"
		exec sh -c "$last"
		;;
	stop|kill)
		pid_file="$FAKE_ENGINE_STATE/$last.pid"
		if [ -f "$pid_file" ]; then
			kill "$(cat "$pid_file")" 2>/dev/null
			rm -f "$pid_file"
		fi
		;;
esac
"""


@pytest.fixture
def fake_engine(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
	"""A hermetic container engine: run execs the wrapped command, stop and kill end it."""
	engine_bin = tmp_path / "engine-bin"
	engine_bin.mkdir()
	script = engine_bin / "docker"
	script.write_text(FAKE_ENGINE_SCRIPT)
	script.chmod(0o700)
	state_dir = tmp_path / "engine-state"
	monkeypatch.setenv("FAKE_ENGINE_STATE", str(state_dir))
	monkeypatch.setenv("PATH", f"{engine_bin}{os.pathsep}{os.environ.get('PATH', '')}")
	return state_dir


@pytest.fixture
def cgroup_root(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
	"""A fake cgroups v2 unified hierarchy the tests write their control files into."""
	root = tmp_path / "cgroup"
	root.mkdir()
	(root / "cgroup.controllers").write_text("cpuset cpu io memory pids\n")
	monkeypatch.setattr(cgroups, "CGROUP_ROOT", root)
	return root


def pytest_configure() -> None:
	# Rich caches color support when the CLI modules are imported during collection.
	os.environ.pop("FORCE_COLOR", None)
	# mutmut resolves its configuration from the current directory on first use.
	# Load it before a test changes the directory.
	if os.environ.get("MUTANT_UNDER_TEST"):
		from mutmut.configuration import config

		config()


@pytest.fixture(autouse=True)
def short_container_stop_wait(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Bound the container stop poll so a wrong stop command fails fast."""
	from sentinel_core.process import containers

	monkeypatch.setattr(containers, "_CONTAINER_STOP_WAIT_SECONDS", 0.3)
