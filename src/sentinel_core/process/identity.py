"""Process identity checks: user, workdir, command line and PID reuse guards"""

import os
import shlex
import time
from datetime import datetime

import psutil

from sentinel_core.errors import ProcessIdentityError
from sentinel_core.state import (
	ProcessInfo,
)


def _resolve_process_user(user: str) -> tuple[str, int, int, list[int]]:
	if os.name == "nt":
		raise ValueError("Running a process as a specific user is not supported on Windows")

	user_spec = user.strip()
	if not user_spec:
		raise ValueError("Process user cannot be empty")

	import pwd

	if user_spec.isdigit():
		uid = int(user_spec)
		try:
			entry = pwd.getpwuid(uid)
		except KeyError as e:
			raise ValueError(f"User with UID {uid} was not found") from e
		return entry.pw_name, entry.pw_uid, entry.pw_gid, os.getgrouplist(entry.pw_name, entry.pw_gid)

	try:
		entry = pwd.getpwnam(user_spec)
	except KeyError as e:
		raise ValueError(f"User '{user_spec}' was not found") from e
	return entry.pw_name, entry.pw_uid, entry.pw_gid, os.getgrouplist(entry.pw_name, entry.pw_gid)


def _validate_user_permissions(username: str, uid: int, gid: int) -> None:
	if os.name == "nt":
		raise ValueError("Running a process as a specific user is not supported on Windows")

	current_uid = os.geteuid()
	current_gid = os.getegid()

	if current_uid == 0:
		return

	if uid != current_uid:
		raise ValueError(
			f"Cannot run as user '{username}' (uid: {uid}) without root privileges; current uid is {current_uid}"
		)

	if gid != current_gid:
		raise ValueError(
			f"Cannot switch to primary gid {gid} for user '{username}' without root privileges; current gid is {current_gid}"
		)


def _build_extra_groups(gid: int | None, group_ids: list[int] | None) -> list[int] | None:
	if os.name == "nt" or gid is None or group_ids is None:
		return None

	if os.geteuid() != 0:
		return None

	return [group_id for group_id in group_ids if group_id != gid]


def _same_directory(actual: str, expected: str) -> bool:
	"""Compare two paths by identity so symlinked or bind-mounted aliases match."""
	if actual == expected:
		return True
	try:
		return os.path.samefile(actual, expected)
	except OSError:
		return os.path.realpath(actual) == os.path.realpath(expected)


_EXEC_SETTLE_SECONDS = 1.0

_CMDLINE_RETRY_SECONDS = 0.1

_CMDLINE_POLL_SECONDS = 0.01


def _cmdline_after_exec(proc: psutil.Process) -> list[str]:
	"""Read argv, giving a just-forked child a moment to finish exec.

	A child is visible in /proc with an empty command line between fork and
	exec, so argv read in that window says nothing about its identity.
	"""
	arguments = proc.cmdline()
	deadline = time.monotonic() + _CMDLINE_RETRY_SECONDS
	while not arguments and time.monotonic() < deadline:
		time.sleep(_CMDLINE_POLL_SECONDS)
		arguments = proc.cmdline()
	return arguments


def managed_process(info: ProcessInfo, include_zombie: bool = False) -> psutil.Process | None:
	if info.stopped or info.pid <= 0:
		return None
	try:
		proc = psutil.Process(info.pid)
		created = proc.create_time()
		if info.create_time is not None:
			if created != info.create_time:
				return None
		else:
			try:
				started = datetime.fromisoformat(info.started_at).timestamp()
				arguments = shlex.split(info.cmd)
			except ValueError as e:
				raise ProcessIdentityError(
					f"Cannot verify legacy process '{info.name}': unreadable start time or command"
				) from e
			if arguments and arguments[0] == "exec":
				arguments = arguments[1:]
			try:
				actual_arguments = _cmdline_after_exec(proc)
			except psutil.ZombieProcess as e:
				raise ProcessIdentityError(f"Cannot verify legacy process '{info.name}': it is a zombie") from e
			# Old timestamps were recorded after startup; creation may be much earlier.
			clock_tick = 1 / os.sysconf("SC_CLK_TCK")
			shell_wrapped = len(actual_arguments) >= 3 and actual_arguments[-2:] == ["-c", info.cmd]
			problems: list[str] = []
			if created > started + clock_tick:
				problems.append(f"creation time {created:.2f} is after the recorded start {info.started_at}")
			# A process created at the recorded start may still be between fork
			# and exec, where an empty argv proves nothing either way.
			argv_unsettled = not actual_arguments and created >= started - _EXEC_SETTLE_SECONDS
			if actual_arguments != arguments and not shell_wrapped and not argv_unsettled:
				problems.append(f"command line {actual_arguments!r} does not match {info.cmd!r}")
			try:
				actual_cwd: str | None = proc.cwd()
			except psutil.AccessDenied, OSError:
				actual_cwd = None
			if actual_cwd is None:
				problems.append("cannot read the process working directory")
			elif not _same_directory(actual_cwd, info.cwd):
				problems.append(f"working directory {actual_cwd!r} does not match {info.cwd!r}")
			try:
				pgid: int | None = os.getpgid(info.pid)
			except OSError:
				pgid = None
			if pgid is None:
				problems.append("cannot read the process group")
			elif pgid != info.pid:
				problems.append(f"process group {pgid} is not the leader {info.pid}")
			if problems:
				raise ProcessIdentityError(
					f"Cannot verify legacy process '{info.name}'; its state was left unchanged ({'; '.join(problems)})"
				)
			info.create_time = created
		return proc if include_zombie or proc.status() != psutil.STATUS_ZOMBIE else None
	except psutil.NoSuchProcess, ProcessLookupError:
		return None
