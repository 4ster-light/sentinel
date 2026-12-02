"""Cluster instance naming and scale ranges"""

from dataclasses import dataclass

MAX_INSTANCES = 64


@dataclass(frozen=True)
class ScaleSpec:
	"""Inclusive range of instances a cluster may run."""

	min_instances: int
	max_instances: int

	@classmethod
	def parse(cls, raw: str) -> ScaleSpec:
		"""Parse ``N`` or ``MIN-MAX``."""
		low, separator, high = raw.strip().partition("-")
		try:
			minimum = int(low)
			maximum = int(high) if separator else minimum
		except ValueError:
			raise ValueError(f"invalid scale {raw!r}; use N or MIN-MAX") from None
		if minimum < 1:
			raise ValueError("scale minimum must be at least 1")
		if maximum < minimum:
			raise ValueError(f"scale maximum {maximum} is below the minimum {minimum}")
		if maximum > MAX_INSTANCES:
			raise ValueError(f"scale maximum must be at most {MAX_INSTANCES}")
		return cls(minimum, maximum)

	def allows(self, count: int) -> bool:
		return self.min_instances <= count <= self.max_instances

	def describe(self) -> str:
		if self.min_instances == self.max_instances:
			return str(self.min_instances)
		return f"{self.min_instances}-{self.max_instances}"


def instance_name(cluster: str, index: int) -> str:
	return f"{cluster}-{index}"
