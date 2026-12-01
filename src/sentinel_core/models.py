"""State data models

Timestamps are naive local-time ISO 8601 strings. ``create_time`` is the
process creation time reported by psutil and guards against PID reuse.
``env`` holds the variables explicitly requested for a process; ``base_env``
holds the environment captured at first start so restarts do not inherit the
daemon's environment.
"""

from dataclasses import dataclass, field
from typing import Any, Self


@dataclass
class HealthCheckConfig:
	kind: str
	target: str
	interval_seconds: float = 30.0
	timeout_seconds: float = 3.0
	failure_threshold: int = 3

	def to_dict(self) -> dict[str, Any]:
		return {
			"kind": self.kind,
			"target": self.target,
			"interval_seconds": self.interval_seconds,
			"timeout_seconds": self.timeout_seconds,
			"failure_threshold": self.failure_threshold,
		}

	@classmethod
	def from_dict(cls, data: dict[str, Any]) -> Self:
		return cls(
			kind=data["kind"],
			target=data["target"],
			interval_seconds=float(data.get("interval_seconds", 30.0)),
			timeout_seconds=float(data.get("timeout_seconds", 3.0)),
			failure_threshold=int(data.get("failure_threshold", 3)),
		)


def _format_threshold(value: float) -> str:
	return f"{value:g}"


@dataclass
class AutoscaleConfig:
	"""CPU, memory and file thresholds that grow or shrink a cluster within its range."""

	cpu_high: float | None = None
	cpu_low: float | None = None
	mem_high_mb: float | None = None
	mem_low_mb: float | None = None
	cooldown_seconds: float = 30.0
	step: int = 1
	metric_path: str | None = None
	metric_high: float | None = None
	metric_low: float | None = None

	def to_dict(self) -> dict[str, Any]:
		return {
			"cpu_high": self.cpu_high,
			"cpu_low": self.cpu_low,
			"mem_high_mb": self.mem_high_mb,
			"mem_low_mb": self.mem_low_mb,
			"cooldown_seconds": self.cooldown_seconds,
			"step": self.step,
			"metric_path": self.metric_path,
			"metric_high": self.metric_high,
			"metric_low": self.metric_low,
		}

	@classmethod
	def from_dict(cls, data: dict[str, Any]) -> Self:
		return cls(
			cpu_high=None if data.get("cpu_high") is None else float(data["cpu_high"]),
			cpu_low=None if data.get("cpu_low") is None else float(data["cpu_low"]),
			mem_high_mb=None if data.get("mem_high_mb") is None else float(data["mem_high_mb"]),
			mem_low_mb=None if data.get("mem_low_mb") is None else float(data["mem_low_mb"]),
			cooldown_seconds=float(data.get("cooldown_seconds", 30.0)),
			step=int(data.get("step", 1)),
			metric_path=data.get("metric_path"),
			metric_high=None if data.get("metric_high") is None else float(data["metric_high"]),
			metric_low=None if data.get("metric_low") is None else float(data["metric_low"]),
		)

	def describe(self) -> str:
		"""Policy as flag-style text, for example cpu:80:40 mem:800:300 metric:/run/app:80:40."""
		parts: list[str] = []
		if self.cpu_high is not None and self.cpu_low is not None:
			parts.append(f"cpu:{_format_threshold(self.cpu_high)}:{_format_threshold(self.cpu_low)}")
		if self.mem_high_mb is not None and self.mem_low_mb is not None:
			parts.append(f"mem:{_format_threshold(self.mem_high_mb)}:{_format_threshold(self.mem_low_mb)}")
		if self.metric_path is not None and self.metric_high is not None and self.metric_low is not None:
			parts.append(
				f"metric:{self.metric_path}:{_format_threshold(self.metric_high)}:{_format_threshold(self.metric_low)}"
			)
		if self.cooldown_seconds != 30.0:
			parts.append(f"cooldown:{_format_threshold(self.cooldown_seconds)}")
		if self.step != 1:
			parts.append(f"step:{self.step}")
		return " ".join(parts)


@dataclass
class DockerConfig:
	"""Container backing for a process: image, published ports, bind volumes and the engine."""

	image: str
	ports: list[str] = field(default_factory=list)
	volumes: list[str] = field(default_factory=list)
	engine: str | None = None

	def to_dict(self) -> dict[str, Any]:
		return {
			"image": self.image,
			"ports": list(self.ports),
			"volumes": list(self.volumes),
			"engine": self.engine,
		}

	@classmethod
	def from_dict(cls, data: dict[str, Any]) -> Self:
		return cls(
			image=data["image"],
			ports=list(data.get("ports") or []),
			volumes=list(data.get("volumes") or []),
			engine=data.get("engine"),
		)


@dataclass
class CgroupConfig:
	"""cgroups v2 resource limits applied to a native process."""

	cpus: float | None = None
	memory_bytes: int | None = None
	pids_limit: int | None = None

	def to_dict(self) -> dict[str, Any]:
		return {
			"cpus": self.cpus,
			"memory_bytes": self.memory_bytes,
			"pids_limit": self.pids_limit,
		}

	@classmethod
	def from_dict(cls, data: dict[str, Any]) -> Self:
		return cls(
			cpus=None if data.get("cpus") is None else float(data["cpus"]),
			memory_bytes=None if data.get("memory_bytes") is None else int(data["memory_bytes"]),
			pids_limit=None if data.get("pids_limit") is None else int(data["pids_limit"]),
		)


@dataclass
class ProcessInfo:
	id: int
	pid: int
	name: str
	cmd: str
	cwd: str
	restart: bool
	started_at: str
	stdout_log: str
	stderr_log: str
	user: str | None = None
	env: dict[str, str] = field(default_factory=dict)
	group: str | None = None
	depends_on: list[str] = field(default_factory=list)
	cluster: str | None = None
	cluster_index: int | None = None
	cluster_min: int | None = None
	cluster_max: int | None = None
	autoscale: AutoscaleConfig | None = None
	env_file: str | None = None
	secrets_file: str | None = None
	docker: DockerConfig | None = None
	cgroup: CgroupConfig | None = None
	health_check: HealthCheckConfig | None = None
	health_failures: int = 0
	health_last_checked_at: str | None = None
	startup_timeout_seconds: float | None = None
	nice: int | None = None
	ionice_ioclass: str | None = None
	ionice_value: int | None = None
	stopped: bool = False
	create_time: float | None = None
	base_env: dict[str, str] | None = None

	def to_dict(self) -> dict[str, Any]:
		return {
			"id": self.id,
			"pid": self.pid,
			"name": self.name,
			"cmd": self.cmd,
			"cwd": self.cwd,
			"restart": self.restart,
			"user": self.user,
			"started_at": self.started_at,
			"stdout_log": self.stdout_log,
			"stderr_log": self.stderr_log,
			"env": dict(self.env),
			"group": self.group,
			"depends_on": self.depends_on,
			"cluster": self.cluster,
			"cluster_index": self.cluster_index,
			"cluster_min": self.cluster_min,
			"cluster_max": self.cluster_max,
			"autoscale": self.autoscale.to_dict() if self.autoscale else None,
			"env_file": self.env_file,
			"secrets_file": self.secrets_file,
			"docker": self.docker.to_dict() if self.docker else None,
			"cgroup": self.cgroup.to_dict() if self.cgroup else None,
			"health_check": self.health_check.to_dict() if self.health_check else None,
			"health_failures": self.health_failures,
			"health_last_checked_at": self.health_last_checked_at,
			"startup_timeout_seconds": self.startup_timeout_seconds,
			"nice": self.nice,
			"ionice_ioclass": self.ionice_ioclass,
			"ionice_value": self.ionice_value,
			"stopped": self.stopped,
			"create_time": self.create_time,
			"base_env": dict(self.base_env) if self.base_env is not None else None,
		}

	@classmethod
	def from_dict(cls, data: dict[str, Any]) -> Self:
		return cls(
			id=data["id"],
			pid=data["pid"],
			name=data["name"],
			cmd=data["cmd"],
			cwd=data["cwd"],
			restart=data["restart"],
			user=data.get("user"),
			started_at=data["started_at"],
			stdout_log=data["stdout_log"],
			stderr_log=data["stderr_log"],
			env=data.get("env") or {},
			group=data.get("group"),
			depends_on=data.get("depends_on") or [],
			cluster=data.get("cluster"),
			cluster_index=data.get("cluster_index"),
			cluster_min=data.get("cluster_min"),
			cluster_max=data.get("cluster_max"),
			autoscale=AutoscaleConfig.from_dict(data["autoscale"]) if data.get("autoscale") is not None else None,
			env_file=data.get("env_file"),
			secrets_file=data.get("secrets_file"),
			docker=DockerConfig.from_dict(data["docker"]) if data.get("docker") is not None else None,
			cgroup=CgroupConfig.from_dict(data["cgroup"]) if data.get("cgroup") is not None else None,
			health_check=HealthCheckConfig.from_dict(data["health_check"])
			if data.get("health_check") is not None
			else None,
			health_failures=data.get("health_failures", 0),
			health_last_checked_at=data.get("health_last_checked_at"),
			startup_timeout_seconds=data.get("startup_timeout_seconds"),
			nice=data.get("nice"),
			ionice_ioclass=data.get("ionice_ioclass"),
			ionice_value=data.get("ionice_value"),
			stopped=data.get("stopped", False),
			create_time=data.get("create_time"),
			base_env=data.get("base_env"),
		)


@dataclass
class GroupInfo:
	name: str
	created_at: str
	env: dict[str, str] = field(default_factory=dict)
	env_file: str | None = None

	def to_dict(self) -> dict[str, Any]:
		return {
			"name": self.name,
			"created_at": self.created_at,
			"env": dict(self.env),
			"env_file": self.env_file,
		}

	@classmethod
	def from_dict(cls, data: dict[str, Any]) -> Self:
		return cls(
			name=data["name"],
			created_at=data["created_at"],
			env=data.get("env") or {},
			env_file=data.get("env_file"),
		)


@dataclass
class PortInfo:
	port: int
	name: str
	allocated_at: str

	def to_dict(self) -> dict[str, Any]:
		return {
			"port": self.port,
			"name": self.name,
			"allocated_at": self.allocated_at,
		}

	@classmethod
	def from_dict(cls, data: dict[str, Any]) -> Self:
		return cls(
			port=data["port"],
			name=data["name"],
			allocated_at=data["allocated_at"],
		)


@dataclass
class ProcessStatus:
	running: bool
	status: str
	cpu_percent: float
	memory_mb: float


@dataclass
class RemoteInfo:
	host: str
	user: str | None = None
	port: int | None = None
	created_at: str = ""
	batch_mode: bool = True

	def to_dict(self) -> dict[str, Any]:
		return {
			"host": self.host,
			"user": self.user,
			"port": self.port,
			"created_at": self.created_at,
			"batch_mode": self.batch_mode,
		}

	@classmethod
	def from_dict(cls, data: dict[str, Any]) -> Self:
		return cls(
			host=data["host"],
			user=data.get("user"),
			port=data.get("port"),
			created_at=data.get("created_at", ""),
			batch_mode=data.get("batch_mode", True),
		)
