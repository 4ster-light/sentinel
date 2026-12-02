"""Batch start, stop and restart with dependency ordering"""

from sentinel_core.dependencies import start_order, stop_order
from sentinel_core.process.identity import managed_process
from sentinel_core.process.lifecycle import (
	_confirm_started,
	_running_process_names,
	running_dependency_problems,
	stop_process,
)
from sentinel_core.process.status import restart_from_info, restart_process
from sentinel_core.state import (
	ProcessInfo,
	State,
	serialized,
)


@serialized
def batch_start_processes(
	state: State,
	processes: list[ProcessInfo],
) -> tuple[list[ProcessInfo], list[tuple[ProcessInfo, str]]]:
	successful: list[ProcessInfo] = []
	failed: list[tuple[ProcessInfo, str]] = []

	ordered = start_order(processes, available=_running_process_names(state))
	# A dependency is confirmed running before its dependents start.
	dependencies = {dependency for info in ordered for dependency in info.depends_on}
	for info in ordered:
		# Failures are recorded against the process rather than aborting the batch.
		try:
			tracked = state.get_process(info.id)
			if tracked is not None:
				info = tracked
				if managed_process(info) is not None:
					continue
				stop_process(state, info.id)
			problems = running_dependency_problems(state, info.depends_on)
			if problems:
				failed.append((info, "; ".join(problems)))
				continue
			new_info = restart_from_info(state, info)
			if new_info.name in dependencies:
				_confirm_started(new_info)
			successful.append(new_info)
		except Exception as e:  # noqa: BLE001
			failed.append((info, str(e)))

	return successful, failed


def batch_stop_processes(
	state: State,
	processes: list[ProcessInfo],
	force: bool = False,
) -> tuple[list[ProcessInfo], list[tuple[ProcessInfo, str]]]:
	successful: list[ProcessInfo] = []
	failed: list[tuple[ProcessInfo, str]] = []

	for info in stop_order(processes):
		# Failures are recorded against the process rather than aborting the batch.
		try:
			stopped_info = stop_process(state, info.id, force=force)
			successful.append(stopped_info)
		except Exception as e:  # noqa: BLE001
			failed.append((info, str(e)))

	return successful, failed


def batch_restart_processes(
	state: State,
	processes: list[ProcessInfo],
) -> tuple[list[ProcessInfo], list[tuple[ProcessInfo, str]]]:
	successful: list[ProcessInfo] = []
	failed: list[tuple[ProcessInfo, str]] = []

	ordered = start_order(processes, strict=False)
	# A dependency is confirmed running before its dependents restart.
	dependencies = {dependency for info in ordered for dependency in info.depends_on}
	for info in ordered:
		# Failures are recorded against the process rather than aborting the batch.
		try:
			problems = running_dependency_problems(state, info.depends_on)
			if problems:
				failed.append((info, "; ".join(problems)))
				continue
			restarted_info = restart_process(state, info.id)
			if restarted_info.name in dependencies:
				_confirm_started(restarted_info)
			successful.append(restarted_info)
		except Exception as e:  # noqa: BLE001
			failed.append((info, str(e)))

	return successful, failed
