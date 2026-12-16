"""Process start and stop"""

import contextlib
import os
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Protocol

import psutil

from sentinel_core.errors import ProcessIdentityError
from sentinel_core.process.env import build_process_environment, missing_references
from sentinel_core.process.identity import managed_process
from sentinel_core.process.logs import rotate_process_logs
from sentinel_core.process.signals import _terminate_pid_if_alive
from sentinel_core.state import (
	ProcessInfo,
	State,
	get_log_paths,
	serialized,
)


class _SpawnedChild(Protocol):
	pid: int

	def poll(self) -> int | None: ...


_START_SETTLE_TIMEOUT_SECONDS = 2.0

_START_SETTLE_POLL_SECONDS = 0.02


def _wait_startup_or_fail(proc: _SpawnedChild, startup_timeout_seconds: float) -> None:
	deadline = time.monotonic() + startup_timeout_seconds
	while True:
		code = proc.poll()
		if code is not None:
			raise ValueError(f"Process exited during startup timeout (exit code: {code})")
		if time.monotonic() >= deadline:
			return
		time.sleep(0.05)


def _confirm_started(info: ProcessInfo, timeout_seconds: float = _START_SETTLE_TIMEOUT_SECONDS) -> None:
	"""Confirm a freshly started process settled into its program.

	A child shows an empty command line between fork and exec, so batch
	operations wait for argv to appear before starting the next process: a
	dependent starts only after its dependency is running. Raise ValueError when
	the process exits first or never settles within the timeout.
	"""
	if info.create_time is None:
		raise ValueError(f"Process '{info.name}' exited during startup")
	deadline = time.monotonic() + timeout_seconds
	while True:
		proc = managed_process(info)
		if proc is None:
			raise ValueError(f"Process '{info.name}' exited during startup")
		try:
			arguments = proc.cmdline()
		except psutil.NoSuchProcess:
			raise ValueError(f"Process '{info.name}' exited during startup") from None
		if arguments:
			return
		if time.monotonic() >= deadline:
			raise ValueError(f"Process '{info.name}' did not start within {timeout_seconds:g} seconds")
		time.sleep(_START_SETTLE_POLL_SECONDS)


def _running_process_names(state: State) -> set[str]:
	names: set[str] = set()
	for candidate in state.processes.values():
		if candidate.stopped:
			continue
		try:
			if managed_process(candidate) is not None:
				names.add(candidate.name)
		except ProcessIdentityError:
			continue
	return names


def running_dependency_problems(state: State, depends_on: list[str]) -> list[str]:
	"""Describe each dependency that is unknown or not running."""
	problems: list[str] = []
	for dependency in depends_on:
		info = state.find_process_by_name(dependency)
		if info is None:
			problems.append(f"Unknown dependency '{dependency}'")
			continue
		try:
			if managed_process(info) is None:
				problems.append(f"Dependency '{dependency}' is not running")
		except ProcessIdentityError:
			problems.append(f"Dependency '{dependency}' cannot be verified as running")
	return problems


def _normalized_dependencies(name: str, depends_on: list[str] | None) -> list[str]:
	dependencies = list(dict.fromkeys(dependency.strip() for dependency in depends_on or [] if dependency.strip()))
	if name in dependencies:
		raise ValueError(f"Process {name!r} cannot depend on itself")
	return dependencies


@serialized
def start_process(
	state: State,
	cmd: str,
	name: str | None = None,
	restart: bool = False,
	env: dict[str, str] | None = None,
	env_file: str | None = None,
	secrets_file: str | None = None,
	cwd: str | None = None,
	startup_timeout_seconds: float | None = None,
	group: str | None = None,
	depends_on: list[str] | None = None,
	cluster: str | None = None,
	cluster_index: int | None = None,
	cluster_min: int | None = None,
	cluster_max: int | None = None,
	process_id: int | None = None,
	base_env: dict[str, str] | None = None,
) -> ProcessInfo:
	command = cmd.strip()
	if not command:
		raise ValueError("Command cannot be empty")

	process_cwd = str(Path(cwd or os.getcwd()).resolve())
	env_file = str(Path(env_file).resolve()) if env_file else None
	secrets_file = str(Path(secrets_file).resolve()) if secrets_file else None
	group_info = state.get_group(group) if group else None
	if group and group_info is None:
		raise ValueError(f"Group '{group}' does not exist")

	# Generate name from command if not provided
	if name is None:
		name = command.split()[0].split("/")[-1]

	# Check for duplicate names
	existing = state.find_process_by_name(name)
	if existing and (existing.id != process_id or not existing.stopped):
		raise ValueError(f"Process with name '{name}' already exists (id: {existing.id})")
	dependencies = _normalized_dependencies(name, depends_on)

	# Setup log files
	stdout_path, stderr_path = get_log_paths(name, logs_dir=state.logs_dir)
	rotate_process_logs(str(stdout_path), str(stderr_path))
	stdout_path.touch(mode=0o600, exist_ok=True)
	stderr_path.touch(mode=0o600, exist_ok=True)

	# Capture inherited values once; restarts must not inherit the daemon's environment.
	if base_env is None:
		base_env = build_process_environment()
	process_env = base_env | build_process_environment(
		system_env=False,
		global_env_files=False,
		group_env=group_info.env if group_info else None,
		group_env_file=group_info.env_file if group_info else None,
		process_env=env,
		process_env_file=env_file,
		secrets_env_file=secrets_file,
	)

	missing = missing_references(command, process_env)
	if missing:
		raise ValueError(
			f"process '{name}' references ${{{missing[0]}}} but the environment and the secrets file do not set it"
		)

	started_at = datetime.now().isoformat()
	create_time: float | None = None
	proc: subprocess.Popen[bytes] | None = None
	try:
		with open(stdout_path, "a") as stdout_file, open(stderr_path, "a") as stderr_file:
			try:
				proc = subprocess.Popen(
					command,
					shell=True,
					cwd=process_cwd,
					env=process_env,
					stdout=stdout_file,
					stderr=stderr_file,
					stdin=subprocess.DEVNULL,
					start_new_session=True,
				)
			except (OSError, subprocess.SubprocessError) as e:
				raise ValueError(f"Failed to start process '{name}': {e}") from e

		assert proc is not None
		pid = proc.pid
		with contextlib.suppress(psutil.NoSuchProcess):
			create_time = psutil.Process(pid).create_time()

		if startup_timeout_seconds is not None and startup_timeout_seconds > 0:
			_wait_startup_or_fail(proc, startup_timeout_seconds)
		info = ProcessInfo(
			id=process_id if process_id is not None else state.get_next_id(),
			pid=proc.pid,
			name=name,
			cmd=command,
			cwd=process_cwd,
			restart=restart,
			started_at=started_at,
			create_time=create_time,
			base_env=base_env,
			group=group,
			depends_on=dependencies,
			cluster=cluster,
			cluster_index=cluster_index,
			cluster_min=cluster_min,
			cluster_max=cluster_max,
			stdout_log=str(stdout_path),
			stderr_log=str(stderr_path),
			env=env or {},
			env_file=env_file,
			secrets_file=secrets_file,
			startup_timeout_seconds=startup_timeout_seconds,
		)

		state.add_process(info)
		return info
	except BaseException:
		if proc is not None:
			_terminate_pid_if_alive(proc.pid, force=True)
		raise


@serialized
def stop_process(state: State, id_or_name: int | str, force: bool = False) -> ProcessInfo:
	info = state.find_process(id_or_name)
	if not info:
		raise ValueError(f"Process not found: {id_or_name}")
	try:
		if (
			not info.stopped
			and info.pid > 0
			and (managed_process(info, include_zombie=True) is not None or not psutil.pid_exists(info.pid))
		):
			_terminate_pid_if_alive(info.pid, force=force)
	except (OSError, psutil.Error) as e:
		raise ValueError(f"Failed to stop process '{info.name}': {e}") from e

	info.stopped = True
	state.add_process(info)
	return info
