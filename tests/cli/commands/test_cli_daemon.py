"""Tests for daemon CLI commands"""

import os
import sys
import time
from pathlib import Path

import pytest
from typer.testing import CliRunner

import sentinel_cli.commands.daemon as daemon
from sentinel_cli import app

runner = CliRunner()


class TestDaemonMain:
	def test_main_dispatches_monitor_arg(self, temp_state_dir: Path, monkeypatch) -> None:
		"""Module entry point runs the background loop when given the monitor arg"""
		monitor_called: list[bool] = []
		app_called: list[bool] = []
		monkeypatch.setattr(daemon, "_daemon_main_loop", lambda: monitor_called.append(True))
		monkeypatch.setattr(daemon, "daemon_app", lambda: app_called.append(True))
		monkeypatch.setattr(sys, "argv", ["sentinel_cli.commands.daemon", "monitor"])

		daemon.main()

		assert monitor_called == [True]
		assert app_called == []

	def test_main_runs_cli_app_without_monitor_arg(self, temp_state_dir: Path, monkeypatch) -> None:
		"""Module entry point falls back to the CLI app for other invocations"""
		monitor_called: list[bool] = []
		app_called: list[bool] = []
		monkeypatch.setattr(daemon, "_daemon_main_loop", lambda: monitor_called.append(True))
		monkeypatch.setattr(daemon, "daemon_app", lambda: app_called.append(True))
		monkeypatch.setattr(sys, "argv", ["sentinel_cli.commands.daemon"])

		daemon.main()

		assert app_called == [True]
		assert monitor_called == []


class TestDaemonCommands:
	def test_daemon_status_not_running(self, temp_state_dir: Path) -> None:
		"""Test daemon status when not running"""
		result = runner.invoke(app, ["daemon", "status"])
		assert result.exit_code == 0
		assert "not running" in result.stdout

	def test_daemon_stop_not_running(self, temp_state_dir: Path) -> None:
		"""Test daemon stop when not running"""
		result = runner.invoke(app, ["daemon", "stop"])
		assert result.exit_code == 0
		assert "not running" in result.stdout

	def test_get_daemon_pid_no_file(self, temp_state_dir: Path) -> None:
		"""Test _get_daemon_pid when pid file doesn't exist"""
		daemon.DAEMON_PID_FILE.unlink(missing_ok=True)
		assert daemon._get_daemon_pid() is None

	def test_get_daemon_pid_invalid_content(self, temp_state_dir: Path) -> None:
		"""An unreadable pid file belongs to a daemon that is still starting."""
		daemon.DAEMON_PID_FILE.parent.mkdir(parents=True, exist_ok=True)
		daemon.DAEMON_PID_FILE.write_text("not_a_number")
		assert daemon._get_daemon_pid() is None
		assert daemon.DAEMON_PID_FILE.read_text() == "not_a_number"

	def test_get_daemon_pid_dead_process(self, temp_state_dir: Path) -> None:
		"""Test _get_daemon_pid when pid file refers to dead process"""
		daemon.DAEMON_PID_FILE.parent.mkdir(parents=True, exist_ok=True)
		daemon.DAEMON_PID_FILE.write_text("999999")
		assert daemon._get_daemon_pid() is None
		assert not daemon.DAEMON_PID_FILE.exists()

	def test_get_daemon_pid_reused_by_other_process(self, temp_state_dir: Path) -> None:
		"""PID reuse guard: a live pid that is not the daemon is treated as stale"""
		import subprocess

		child = subprocess.Popen(["sleep", "30"])
		try:
			daemon.DAEMON_PID_FILE.parent.mkdir(parents=True, exist_ok=True)
			daemon.DAEMON_PID_FILE.write_text(str(child.pid))

			assert daemon._get_daemon_pid() is None
			assert not daemon.DAEMON_PID_FILE.exists()
			with pytest.raises(subprocess.TimeoutExpired):
				child.wait(timeout=0.2)
		finally:
			child.kill()
			child.wait()

	def test_is_daemon_running_not_running(self, temp_state_dir: Path) -> None:
		"""Test is_daemon_running when daemon is not running"""
		daemon.DAEMON_PID_FILE.unlink(missing_ok=True)
		assert daemon.is_daemon_running() is False

	def test_daemon_start_and_stop(self, temp_state_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
		"""Test daemon start and stop lifecycle"""
		# The daemon child inherits the cwd. Use the tree root, where the tool
		# configuration lives, so a mutation-testing child can load its config.
		monkeypatch.chdir(Path(daemon.__file__).resolve().parents[2])
		daemon.DAEMON_PID_FILE.unlink(missing_ok=True)

		result = runner.invoke(app, ["daemon", "start"])
		assert result.exit_code == 0
		assert "Started daemon" in result.stdout

		time.sleep(1.0)

		if daemon.DAEMON_PID_FILE.exists():
			pid = int(daemon.DAEMON_PID_FILE.read_text().strip())
			assert pid > 0

			daemon_log = temp_state_dir / ".sentinel" / "daemon.log"
			assert daemon_log.exists()
			assert "Daemon started" in daemon_log.read_text()

			result = runner.invoke(app, ["daemon", "status"])
			assert result.exit_code == 0
			assert "running" in result.stdout
			assert str(pid) in result.stdout

			result = runner.invoke(app, ["daemon", "start"])
			assert result.exit_code == 0
			assert "already running" in result.stdout

			result = runner.invoke(app, ["daemon", "stop"])
			assert result.exit_code == 0
			assert "Stopped daemon" in result.stdout

			for _ in range(20):
				time.sleep(0.2)
				try:
					os.kill(pid, 0)
				except OSError:
					break
			else:
				os.kill(pid, 9)

			result = runner.invoke(app, ["daemon", "status"])
			assert result.exit_code == 0
			assert "not running" in result.stdout

	def test_daemon_start_timeout_kills_unresponsive_child(
		self, temp_state_dir: Path, monkeypatch: pytest.MonkeyPatch
	) -> None:
		killed: list[bool] = []

		class FakeProc:
			pid = 424242

			def poll(self) -> int | None:
				return None

			def kill(self) -> None:
				killed.append(True)

			def wait(self) -> int:
				return -9

		ticks = iter([0.0, 20.0])
		monkeypatch.setattr(daemon, "_get_daemon_pid", lambda: None)
		monkeypatch.setattr(daemon.subprocess, "Popen", lambda *a, **kw: FakeProc())
		monkeypatch.setattr(daemon.time, "monotonic", lambda: next(ticks, 20.0))

		result = runner.invoke(app, ["daemon", "start"])
		assert result.exit_code == 1
		assert "Daemon failed to start" in result.stdout
		assert killed == [True]

	def test_daemon_stop_handles_timeout_nosuchprocess_and_error(
		self, temp_state_dir: Path, monkeypatch: pytest.MonkeyPatch
	) -> None:
		import psutil

		killed: list[bool] = []

		class HangingProc:
			def __init__(self, pid: int) -> None:
				self.pid = pid

			def terminate(self) -> None:
				pass

			def wait(self, timeout: float | None = None) -> int:
				if not killed:
					raise psutil.TimeoutExpired(timeout or 0)
				return -9

			def kill(self) -> None:
				killed.append(True)

		monkeypatch.setattr(daemon, "_get_daemon_pid", lambda: 12345)
		monkeypatch.setattr(daemon.psutil, "Process", HangingProc)
		res = runner.invoke(app, ["daemon", "stop"])
		assert res.exit_code == 0
		assert killed == [True]

		class VanishedProc:
			def __init__(self, pid: int) -> None:
				raise psutil.NoSuchProcess(pid)

		monkeypatch.setattr(daemon.psutil, "Process", VanishedProc)
		assert runner.invoke(app, ["daemon", "stop"]).exit_code == 0

		class FailingProc:
			def __init__(self, pid: int) -> None:
				raise psutil.AccessDenied(pid)

		monkeypatch.setattr(daemon.psutil, "Process", FailingProc)
		err_res = runner.invoke(app, ["daemon", "stop"])
		assert err_res.exit_code == 1
		assert "Failed to stop daemon" in err_res.stdout
