"""Process group signals and group termination"""

import contextlib
import os
import signal
import time

import psutil


def _signal_process_group(pid: int, sig: int) -> None:
	if pid == os.getpgrp():
		raise ValueError("Refusing to signal Sentinel's own process group")
	with contextlib.suppress(ProcessLookupError):
		os.killpg(pid, sig)


def _terminate_pid_if_alive(pid: int, force: bool = False) -> None:
	_signal_process_group(pid, signal.SIGKILL if force else signal.SIGTERM)
	deadline = time.monotonic() + (2 if force else 10)
	empty_scan = False

	while True:
		try:
			os.killpg(pid, 0)
		except ProcessLookupError:
			return
		alive = False
		# A signal handler can fork after SIGTERM, so rescan the whole group.
		for proc in psutil.process_iter():
			try:
				if os.getpgid(proc.pid) != pid:
					continue
				if proc.status() == psutil.STATUS_ZOMBIE:
					proc.wait(timeout=0)
				else:
					alive = True
			except ProcessLookupError, psutil.NoSuchProcess, psutil.TimeoutExpired:
				continue

		# Confirm an empty scan: a parent may have exited after the PID snapshot.
		if not alive and empty_scan:
			return
		empty_scan = not alive
		if alive and time.monotonic() >= deadline:
			if force:
				raise ValueError(f"Process group {pid} did not stop")
			_signal_process_group(pid, signal.SIGKILL)
			force = True
			deadline = time.monotonic() + 2
		time.sleep(0.1)
