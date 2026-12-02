"""Health, autoscale, container and cgroup policies"""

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
