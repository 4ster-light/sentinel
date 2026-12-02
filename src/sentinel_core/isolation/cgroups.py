"""cgroups v2 resource limits for native processes"""

import contextlib
from pathlib import Path

from sentinel_core.models import CgroupConfig

CGROUP_ROOT = Path("/sys/fs/cgroup")
PARENT_GROUP = "sentinel"
_CPU_PERIOD_MICROSECONDS = 100_000


def own_cgroup_dir(root: Path, cgroup_file: str | Path = "/proc/self/cgroup") -> Path:
	"""Directory of the caller's own cgroup under *root*."""
	try:
		lines = (
			Path(cgroup_file).read_text(encoding="utf-8").splitlines()
		)  # pragma: no mutate (same codec, same behavior)
	except OSError as e:
		raise ValueError(f"cannot read /proc/self/cgroup: {e}") from e
	for line in lines:
		parts = line.split(":", 2)
		if len(parts) == 3 and parts[0] == "0" and parts[2]:
			return root / parts[2].strip("/")
	raise ValueError("cannot find the caller's cgroup in /proc/self/cgroup")


def group_dir(name: str, root: Path | None = None) -> Path:
	"""Directory of the leaf group that limits the process *name*."""
	base = CGROUP_ROOT if root is None else Path(root)
	if not (base / "cgroup.controllers").is_file():
		raise ValueError(f"{base} is not a cgroups v2 unified hierarchy; resource limits need cgroups v2")
	return own_cgroup_dir(base) / PARENT_GROUP / name


def limits_files(config: CgroupConfig) -> dict[str, str]:
	"""Control files and the values this config writes into its leaf group."""
	files: dict[str, str] = {}
	if config.cpus is not None:
		files["cpu.max"] = f"{round(config.cpus * _CPU_PERIOD_MICROSECONDS)} {_CPU_PERIOD_MICROSECONDS}"
	if config.memory_bytes is not None:
		files["memory.max"] = str(config.memory_bytes)
	if config.pids_limit is not None:
		files["pids.max"] = str(config.pids_limit)
	return files


def apply_limits(name: str, pid: int, config: CgroupConfig, root: Path | None = None) -> Path:
	"""Create the leaf group of *name*, write the limits and move *pid* into it.

	Raises ValueError when the unified hierarchy is missing or the tree is not
	delegated to the caller.
	"""
	leaf = group_dir(name, root=root)
	try:
		leaf.mkdir(parents=True, exist_ok=True)
		for file, value in limits_files(config).items():
			(leaf / file).write_text(value, encoding="utf-8")  # pragma: no mutate (same codec, same behavior)
		(leaf / "cgroup.procs").write_text(
			f"{pid}\n", encoding="utf-8"
		)  # pragma: no mutate (same codec, same behavior)
	except OSError as e:
		raise ValueError(
			f"cannot apply cgroup limits in {leaf}: {e}. The cgroup tree is not delegated to this user."
		) from e
	return leaf


def remove_group(name: str, root: Path | None = None) -> None:
	"""Remove the leaf group of *name*. A missing, busy or unusable tree stays as it is."""
	base = CGROUP_ROOT if root is None else Path(root)
	if not (base / "cgroup.controllers").is_file():
		return
	try:
		leaf = own_cgroup_dir(base) / PARENT_GROUP / name
	except ValueError:
		return
	# The kernel control files cannot be unlinked and rmdir ignores them. A plain
	# directory tree needs the written files gone before rmdir succeeds.
	for file in ("cgroup.procs", "cpu.max", "memory.max", "pids.max"):
		with contextlib.suppress(OSError):
			leaf.joinpath(file).unlink(missing_ok=True)  # pragma: no mutate (a missing file is suppressed as OSError)
	with contextlib.suppress(OSError):
		leaf.rmdir()
