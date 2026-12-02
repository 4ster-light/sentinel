"""Sentinel error types."""


class DependencyError(ValueError):
	"""Raised when a dependency graph cannot be satisfied."""


class ConfigError(ValueError):
	"""Raised for an invalid configuration file; the message cites the file and key."""


class ProcessIdentityError(ValueError):
	pass
