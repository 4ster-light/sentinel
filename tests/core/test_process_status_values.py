"""Value tests for process status helpers"""

from types import SimpleNamespace
from typing import NoReturn

import psutil
import pytest

import sentinel_core.process.status as status_ops
from sentinel_core.errors import ProcessIdentityError
from sentinel_core.models import ProcessInfo, ProcessStatus


def info() -> ProcessInfo:
	return ProcessInfo(
		id=1,
		pid=4242,
		name="api",
		cmd="python app.py",
		cwd="/",
		restart=False,
		started_at="",
		stdout_log="",
		stderr_log="",
	)


class StatusProc:
	def __init__(
		self,
		*,
		status: str = "sleeping",
		children: list[StatusProc] | None = None,
		cpu: tuple[float, ...] = (1.0, 2.0),
		rss: tuple[int, ...] = (1024,),
	) -> None:
		self._status = status
		self._children = children or []
		self._cpu = list(cpu)
		self._rss = list(rss)

	def status(self) -> str:
		return self._status

	def children(self, recursive: bool = False) -> list[StatusProc]:
		return list(self._children)

	def cpu_percent(self) -> float:
		return self._cpu.pop(0)

	def memory_info(self) -> SimpleNamespace:
		return SimpleNamespace(rss=self._rss.pop(0))


class TestProcessStatus:
	def test_stopped_process(self, monkeypatch: pytest.MonkeyPatch) -> None:
		target = info()
		target.stopped = True
		monkeypatch.setattr(status_ops, "managed_process", lambda target: None)

		assert status_ops.get_process_status(target) == ProcessStatus(
			running=False, status="stopped", cpu_percent=0, memory_mb=0
		)

	def test_exited_process(self, monkeypatch: pytest.MonkeyPatch) -> None:
		monkeypatch.setattr(status_ops, "managed_process", lambda target: None)

		assert status_ops.get_process_status(info()) == ProcessStatus(
			running=False, status="exited", cpu_percent=0, memory_mb=0
		)

	def test_running_process_sums_the_tree(self, monkeypatch: pytest.MonkeyPatch) -> None:
		child = StatusProc(cpu=(2.0, 3.0), rss=(2048,))
		main = StatusProc(children=[child], cpu=(1.0, 2.0), rss=(1024,))
		monkeypatch.setattr(status_ops, "managed_process", lambda target: main)
		monkeypatch.setattr(status_ops.time, "sleep", lambda seconds: None)

		status = status_ops.get_process_status(info())

		assert status == ProcessStatus(
			running=True,
			status="sleeping",
			cpu_percent=5.0,
			memory_mb=(1024 + 2048) / (1024 * 1024),
		)

	def test_a_gone_process_reports_exited(self, monkeypatch: pytest.MonkeyPatch) -> None:
		def gone(target: ProcessInfo) -> NoReturn:
			raise psutil.NoSuchProcess(1)

		monkeypatch.setattr(status_ops, "managed_process", gone)

		assert status_ops.get_process_status(info()) == ProcessStatus(
			running=False, status="exited", cpu_percent=0, memory_mb=0
		)

	def test_denied_access_reports_unknown(self, monkeypatch: pytest.MonkeyPatch) -> None:
		def denied(target: ProcessInfo) -> NoReturn:
			raise psutil.AccessDenied(1)

		monkeypatch.setattr(status_ops, "managed_process", denied)

		assert status_ops.get_process_status(info()) == ProcessStatus(
			running=False, status="unknown", cpu_percent=0, memory_mb=0
		)

	def test_an_identity_error_reports_unknown(self, monkeypatch: pytest.MonkeyPatch) -> None:
		def stale(target: ProcessInfo) -> NoReturn:
			raise ProcessIdentityError("stale")

		monkeypatch.setattr(status_ops, "managed_process", stale)

		assert status_ops.get_process_status(info()) == ProcessStatus(
			running=False, status="unknown", cpu_percent=0, memory_mb=0
		)

	def test_a_child_that_disappears_is_skipped(self, monkeypatch: pytest.MonkeyPatch) -> None:
		child = StatusProc(cpu=(1.0,), rss=())

		def gone() -> float:
			raise psutil.NoSuchProcess(2)

		child.cpu_percent = gone  # type: ignore[method-assign]
		main = StatusProc(children=[child], cpu=(1.0, 2.0), rss=(1024,))
		monkeypatch.setattr(status_ops, "managed_process", lambda target: main)
		monkeypatch.setattr(status_ops.time, "sleep", lambda seconds: None)

		status = status_ops.get_process_status(info())

		assert status.cpu_percent == 2.0
		assert status.memory_mb == 1024 / (1024 * 1024)
