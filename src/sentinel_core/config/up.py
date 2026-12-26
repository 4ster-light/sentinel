"""The up reconciliation"""

from dataclasses import dataclass
from pathlib import Path

from sentinel_core.config.options import StartOptions
from sentinel_core.dependencies import DependencyError
from sentinel_core.errors import ConfigError
from sentinel_core.orchestration.cluster import ScaleSpec, instance_name
from sentinel_core.process import batch_start_processes, managed_process
from sentinel_core.state import ProcessInfo, State


@dataclass
class UpReport:
	"""The reconciliation result of one up run."""

	started: list[ProcessInfo]
	failed: list[tuple[str, str]]
	skipped_running: list[str]
	conflicts: list[tuple[str, str]]
	groups_created: list[str]
	expected: list[str]


def run_up(state: State, path: Path, specs: dict[str, StartOptions]) -> UpReport:
	"""Start the file's processes: the missing ones, the stopped ones, nothing else."""
	for name, options in specs.items():
		for dependency in options.depends_on:
			target = specs.get(dependency)
			if target is not None:
				if target.scale is not None or target.instances > 1:
					raise ConfigError(f"{path}: process '{name}' cannot depend on the clustered process '{dependency}'")
			elif state.find_process_by_name(dependency) is None:
				raise ConfigError(
					f"{path}: process '{name}' depends on '{dependency}', which is neither in the file nor recorded"
				)

	starts: list[ProcessInfo] = []
	skipped_running: list[str] = []
	conflicts: list[tuple[str, str]] = []
	expected: list[str] = []
	for name, options in specs.items():
		scale_spec = options.scale_spec
		if scale_spec is None and options.instances > 1:
			scale_spec = ScaleSpec(options.instances, options.instances)
		instance_count = scale_spec.min_instances if scale_spec is not None else 1
		for index in range(1, instance_count + 1):
			label = instance_name(name, index) if scale_spec is not None else name
			expected.append(label)
			existing = state.find_process_by_name(label)
			if existing is None:
				starts.append(_template(state.get_next_id(), label, name, index, options, scale_spec))
				continue
			if existing.cmd != options.cmd:
				conflicts.append((label, existing.cmd))
			elif existing.stopped or managed_process(existing) is None:
				starts.append(existing)
			else:
				skipped_running.append(label)

	seen: set[str] = set()
	for label in expected:
		if label in seen:
			raise ConfigError(f"{path}: process '{label}' is defined twice")
		seen.add(label)

	groups_created: list[str] = []
	for options in specs.values():
		if options.group and state.get_group(options.group) is None:
			state.create_group(options.group)
			groups_created.append(options.group)

	try:
		started, failed = batch_start_processes(state, starts)
	except DependencyError as e:
		raise ConfigError(f"{path}: {e}") from e

	return UpReport(
		started=started,
		failed=[(info.name, error) for info, error in failed],
		skipped_running=skipped_running,
		conflicts=conflicts,
		groups_created=groups_created,
		expected=expected,
	)


def _template(
	process_id: int,
	label: str,
	name: str,
	index: int,
	options: StartOptions,
	scale_spec: ScaleSpec | None,
) -> ProcessInfo:
	cluster_mode = scale_spec is not None
	return ProcessInfo(
		id=process_id,
		pid=0,
		name=label,
		cmd=options.cmd,
		cwd=str(Path(options.cwd or Path.cwd()).resolve()),
		restart=options.restart,
		started_at="",
		stdout_log="",
		stderr_log="",
		group=options.group,
		depends_on=list(options.depends_on),
		cluster=name if cluster_mode else None,
		cluster_index=index if cluster_mode else None,
		cluster_min=scale_spec.min_instances if scale_spec is not None else None,
		cluster_max=scale_spec.max_instances if scale_spec is not None else None,
		env_file=options.env_file,
		secrets_file=options.secrets_file,
		startup_timeout_seconds=options.startup_timeout_seconds,
	)
