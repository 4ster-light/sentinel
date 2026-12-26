"""Validated process start options"""

from dataclasses import dataclass, field

from sentinel_core.orchestration.cluster import ScaleSpec


@dataclass
class StartOptions:
	"""Options for starting a process, validated independently of the CLI layer."""

	cmd: str
	name: str | None = None
	restart: bool = False
	group: str | None = None
	env_file: str | None = None
	secrets_file: str | None = None
	cwd: str | None = None
	startup_timeout_seconds: float | None = None
	instances: int = 1
	scale: str | None = None
	depends_on: list[str] = field(default_factory=list)

	def validate(self) -> None:
		"""Raise ValueError describing the first invalid option."""
		if self.startup_timeout_seconds is not None and self.startup_timeout_seconds <= 0:
			raise ValueError("--startup-timeout must be greater than 0")
		if self.instances < 1:
			raise ValueError("--instances must be at least 1")
		if self.scale is not None:
			ScaleSpec.parse(self.scale)
			if self.instances != 1:
				raise ValueError("--scale cannot be combined with --instances")
			if self.depends_on:
				raise ValueError("--scale cannot be combined with --depends-on")
		if any(not dependency.strip() for dependency in self.depends_on):
			raise ValueError("--depends-on requires a process name")
		if self.name is not None and self.name in self.depends_on:
			raise ValueError("--depends-on cannot name the process itself")
		if self.depends_on and self.instances > 1:
			raise ValueError("--depends-on cannot be combined with --instances")

	@property
	def scale_spec(self) -> ScaleSpec | None:
		"""Parsed instance range, or None when the process is not clustered."""
		return ScaleSpec.parse(self.scale) if self.scale is not None else None
