"""Process status, restart and dead process cleanup"""

import contextlib
import time

import psutil

from sentinel_core.errors import ProcessIdentityError
from sentinel_core.isolation.cgroups import remove_group
from sentinel_core.process.identity import managed_process
from sentinel_core.process.lifecycle import start_process, stop_process
from sentinel_core.state import (
	ProcessInfo,
	ProcessStatus,
	State,
	serialized,
)


def restart_from_info(state: State, info: ProcessInfo) -> ProcessInfo:
	return start_process(
		state,
		info.cmd,
		name=info.name,
		process_id=info.id,
		base_env=info.base_env,
		group=info.group,
		depends_on=info.depends_on,
		cluster=info.cluster,
		cluster_index=info.cluster_index,
		cluster_min=info.cluster_min,
		cluster_max=info.cluster_max,
		autoscale=info.autoscale,
		restart=info.restart,
		user=info.user,
		env=info.env,
		env_file=info.env_file,
		secrets_file=info.secrets_file,
		cwd=info.cwd,
		health_check=info.health_check,
		startup_timeout_seconds=info.startup_timeout_seconds,
		nice=info.nice,
		ionice_ioclass=info.ionice_ioclass,
		ionice_value=info.ionice_value,
		docker=info.docker,
		cgroup=info.cgroup,
	)


@serialized
def restart_process(state: State, id_or_name: int | str) -> ProcessInfo:
	info = state.find_process(id_or_name)

	if not info:
		raise ValueError(f"Process not found: {id_or_name}")

	old_id = info.id
	stop_process(state, old_id)
	return restart_from_info(state, info)


def get_process_status(info: ProcessInfo) -> ProcessStatus:
	try:
		proc = managed_process(info)
		if proc is None:
			return ProcessStatus(False, "stopped" if info.stopped else "exited", 0, 0)
		status = proc.status()
		processes = [proc, *proc.children(recursive=True)]
		for member in processes:
			with contextlib.suppress(psutil.NoSuchProcess):
				member.cpu_percent()
		# psutil needs two samples; sample the shell and its children together.
		time.sleep(0.1)
		cpu = 0.0
		mem = 0
		for member in processes:
			try:
				cpu += member.cpu_percent()
				mem += member.memory_info().rss
			except psutil.NoSuchProcess, psutil.AccessDenied:
				continue
		return ProcessStatus(
			running=True,
			status=status,
			cpu_percent=cpu,
			memory_mb=mem / (1024 * 1024),
		)
	except psutil.NoSuchProcess:
		return ProcessStatus(
			running=False,
			status="exited",
			cpu_percent=0,
			memory_mb=0,
		)

	except psutil.AccessDenied, ProcessIdentityError:
		return ProcessStatus(running=False, status="unknown", cpu_percent=0, memory_mb=0)


@serialized
def cleanup_dead_processes(state: State) -> list[ProcessInfo]:
	dead = []
	for info in list(state.processes.values()):
		legacy = info.create_time is None
		try:
			proc = managed_process(info)
		except ProcessIdentityError:
			continue
		if proc is None:
			state.remove_process(info.id)

			if info.cgroup is not None:
				remove_group(info.name)
			dead.append(info)
		elif legacy:
			state.add_process(info)
	return dead
