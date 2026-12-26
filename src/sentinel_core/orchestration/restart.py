"""Background restart monitor for processes with restart flag enabled"""

import logging
import threading
from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass, field

import psutil

from sentinel_core.process import ProcessIdentityError, managed_process, restart_process
from sentinel_core.process.logs import rotate_process_logs
from sentinel_core.state import ProcessInfo, State, serialized

logger = logging.getLogger(__name__)


@dataclass
class _ScanOutcome:
	to_restart: list[ProcessInfo] = field(default_factory=list)
	to_cleanup: list[ProcessInfo] = field(default_factory=list)
	updated: list[ProcessInfo] = field(default_factory=list)


def _scan(state: State) -> _ScanOutcome:
	"""Single pass over all processes: rotate logs, decide restarts and cleanups."""
	outcome = _ScanOutcome()

	for info in list(state.processes.values()):
		if info.stopped:
			continue
		rotate_process_logs(info.stdout_log, info.stderr_log)

		try:
			legacy = info.create_time is None
			running = managed_process(info) is not None
			if legacy and info.create_time is not None:
				outcome.updated.append(info)
		except ProcessIdentityError as e:
			logger.warning("%s", e)
			continue
		except psutil.AccessDenied:
			logger.warning("Cannot inspect process %s (pid=%s)", info.name, info.pid)
			continue
		if not running:
			if info.restart:
				outcome.to_restart.append(info)
			else:
				outcome.to_cleanup.append(info)

	return outcome


def _apply_updates(state: State, updated: list[ProcessInfo]) -> None:
	for info in updated:
		state.add_process(info)


def _apply_cleanups(
	state: State,
	to_cleanup: list[ProcessInfo],
	on_cleanup: Callable[[ProcessInfo], None] | None = None,
) -> list[ProcessInfo]:
	cleaned_up: list[ProcessInfo] = []
	for info in to_cleanup:
		# One failing process must not abort the scan.
		try:
			state.remove_process(info.id)
			cleaned_up.append(info)
			if on_cleanup:
				on_cleanup(info)
		except Exception as e:  # noqa: BLE001
			logger.debug(f"Failed to clean up process {info.name} (id={info.id}): {e}")
	return cleaned_up


def _apply_restarts(
	state: State,
	to_restart: list[ProcessInfo],
	on_restart: Callable[[ProcessInfo, ProcessInfo], None] | None = None,
) -> list[ProcessInfo]:
	restarted: list[ProcessInfo] = []
	for info in to_restart:
		try:
			new_info = restart_process(state, info.id)
			restarted.append(new_info)
			if on_restart:
				on_restart(info, new_info)
			logger.debug(f"Restarted process {info.name} (old_pid={info.pid}, new_pid={new_info.pid})")
		except Exception as e:  # noqa: BLE001
			logger.error(f"Failed to restart process {info.name}: {e}")
			try:
				current = state.get_process(info.id)
				if current:
					current.stopped = False
					state.add_process(current)
			except Exception as add_error:  # noqa: BLE001
				logger.error(f"Failed to add dead process info for {info.name}: {add_error}")
	return restarted


class RestartMonitor:
	"""Monitors processes and automatically restarts those with restart=True when they exit."""

	def __init__(self, check_interval: float = 5.0) -> None:
		self._check_interval = check_interval
		self._thread: threading.Thread | None = None
		self._running = False
		self._stop_event = threading.Event()
		self._lock = threading.Lock()
		self._restart_callback: Callable[[ProcessInfo, ProcessInfo], None] | None = None

	def set_restart_callback(self, callback: Callable[[ProcessInfo, ProcessInfo], None]) -> None:
		self._restart_callback = callback

	def start(self) -> None:
		with self._lock:
			if self._running:
				return

			self._stop_event.clear()
			self._running = True
			self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
			self._thread.start()

	def stop(self) -> None:
		with self._lock:
			if not self._running:
				return

			self._running = False
			self._stop_event.set()

		if self._thread:
			self._thread.join(timeout=10)

	def _on_restart(self, old_info: ProcessInfo, new_info: ProcessInfo) -> None:
		if self._restart_callback:
			self._restart_callback(old_info, new_info)

	def _monitor_loop(self) -> None:
		while self._running:
			try:
				state = State()
				check_and_restart_processes(state, on_restart=self._on_restart)
			except Exception as e:
				logger.error(f"Unexpected error in restart monitor loop: {e}", exc_info=True)
			self._stop_event.wait(self._check_interval)

	def is_running(self) -> bool:
		return self._running


@contextmanager
def restart_monitor(check_interval: float = 5.0) -> Generator[RestartMonitor]:
	"""Context manager for restart monitor lifecycle."""
	monitor = RestartMonitor(check_interval)
	monitor.start()
	try:
		yield monitor
	finally:
		monitor.stop()


@serialized
def check_and_restart_processes(
	state: State,
	on_restart: Callable[[ProcessInfo, ProcessInfo], None] | None = None,
	on_cleanup: Callable[[ProcessInfo], None] | None = None,
) -> tuple[list[ProcessInfo], list[ProcessInfo]]:
	"""One pass that rotates logs, restarts crash-flagged processes and cleans up dead ones."""
	outcome = _scan(state)
	_apply_updates(state, outcome.updated)
	cleaned_up = _apply_cleanups(state, outcome.to_cleanup, on_cleanup)
	restarted = _apply_restarts(state, outcome.to_restart, on_restart)
	return restarted, cleaned_up
