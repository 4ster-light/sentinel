"""Persisted process records"""

from dataclasses import dataclass, field
from typing import Any, Self

from sentinel_core.models.policies import AutoscaleConfig, CgroupConfig, DockerConfig, HealthCheckConfig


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
class ProcessStatus:
	running: bool
	status: str
	cpu_percent: float
	memory_mb: float
