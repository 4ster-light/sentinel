"""Cluster membership and resize operations"""

from dataclasses import dataclass

from sentinel_core.models import ProcessInfo
from sentinel_core.models.naming import ScaleSpec, instance_name
from sentinel_core.process import start_process, stop_process
from sentinel_core.state import State


@dataclass
class ScaleResult:
	started: list[ProcessInfo]
	stopped: list[ProcessInfo]


def cluster_members(state: State, cluster: str) -> list[ProcessInfo]:
	"""Instances recorded for *cluster*, ordered by instance index."""
	return sorted(
		(process for process in state.list_processes() if process.cluster == cluster),
		key=lambda process: process.cluster_index or 0,
	)


def cluster_spec(members: list[ProcessInfo]) -> ScaleSpec:
	"""Range recorded on the cluster's instances."""
	first = members[0]
	return ScaleSpec(
		min_instances=first.cluster_min if first.cluster_min is not None else len(members),
		max_instances=first.cluster_max if first.cluster_max is not None else len(members),
	)


def scale_cluster(state: State, cluster: str, desired: int, *, force: bool = False) -> ScaleResult:
	"""Grow or shrink *cluster* to *desired* instances within its recorded range."""
	members = cluster_members(state, cluster)
	if not members:
		raise ValueError(f"Unknown cluster '{cluster}'")
	spec = cluster_spec(members)
	if not spec.allows(desired):
		raise ValueError(f"Cluster '{cluster}' allows {spec.describe()} instances, not {desired}")

	template = members[0]
	surviving = {member.cluster_index for member in members}
	started: list[ProcessInfo] = []
	stopped: list[ProcessInfo] = []

	for member in members[desired:]:
		stopped.append(stop_process(state, member.id, force=force))
		state.remove_process(member.id)
		surviving.discard(member.cluster_index)

	for index in range(1, desired + 1):
		if index in surviving:
			continue
		started.append(_start_instance(state, template, instance_name(cluster, index), index))

	return ScaleResult(started=started, stopped=stopped)


def _start_instance(state: State, template: ProcessInfo, name: str, index: int) -> ProcessInfo:
	return start_process(
		state,
		template.cmd,
		name=name,
		base_env=template.base_env,
		group=template.group,
		restart=template.restart,
		user=template.user,
		env=template.env,
		env_file=template.env_file,
		secrets_file=template.secrets_file,
		cwd=template.cwd,
		health_check=template.health_check,
		startup_timeout_seconds=template.startup_timeout_seconds,
		nice=template.nice,
		ionice_ioclass=template.ionice_ioclass,
		ionice_value=template.ionice_value,
		depends_on=template.depends_on,
		cluster=template.cluster,
		cluster_index=index,
		cluster_min=template.cluster_min,
		cluster_max=template.cluster_max,
		autoscale=template.autoscale,
		docker=template.docker,
		cgroup=template.cgroup,
	)
