"""Container-backed process stop"""

import contextlib
import subprocess
import time

from sentinel_core.isolation.docker import STOP_GRACE_SECONDS, build_stop_command, resolve_engine
from sentinel_core.process.identity import managed_process
from sentinel_core.process.signals import _terminate_pid_if_alive
from sentinel_core.state import (
	ProcessInfo,
)

_CONTAINER_STOP_WAIT_SECONDS = 10.0

_CONTAINER_STOP_POLL_SECONDS = 0.05


def _stop_container(info: ProcessInfo, force: bool = False) -> None:
	"""Stop the container behind *info*, then wait for the run wrapper to exit.

	The engine stop command blocks until the container stops, so the wrapper
	normally exits right after it returns. The signal path stays the fallback
	when the engine command fails or the wrapper survives it.
	"""
	assert info.docker is not None
	try:
		engine = info.docker.engine if info.docker.engine is not None else resolve_engine(None)
	except ValueError:
		engine = None
	if engine is not None:
		with contextlib.suppress(OSError, subprocess.SubprocessError):
			subprocess.run(
				build_stop_command(engine, info.name, force=force),
				capture_output=True,
				check=False,
				timeout=STOP_GRACE_SECONDS + 5,
			)
	deadline = time.monotonic() + _CONTAINER_STOP_WAIT_SECONDS
	while time.monotonic() < deadline:
		if managed_process(info) is None:
			return
		time.sleep(_CONTAINER_STOP_POLL_SECONDS)
	_terminate_pid_if_alive(info.pid, force=True)
