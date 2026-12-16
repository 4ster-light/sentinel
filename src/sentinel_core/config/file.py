"""Configuration file discovery and strict parsing"""

import tomllib
from pathlib import Path
from typing import Any

import yaml

from sentinel_core.config.options import StartOptions
from sentinel_core.errors import ConfigError

DISCOVERY_CANDIDATES = ("sentinel.toml", "sentinel.yaml", "sentinel.yml")

PROCESS_KEYS = frozenset(
	{
		"cmd",
		"restart",
		"group",
		"env_file",
		"cwd",
		"startup_timeout",
		"instances",
		"scale",
		"depends_on",
	}
)

REMOVED_PROCESS_KEYS = {
	"user": "run the process as another user with systemd-run or a systemd unit",
	"health_http": "use the systemd unit and its readiness checks",
	"health_tcp": "use the systemd unit and its readiness checks",
	"health_interval": "use the systemd unit and its readiness checks",
	"health_timeout": "use the systemd unit and its readiness checks",
	"health_failures": "use the systemd unit and its readiness checks",
	"autoscale": "use an orchestrator for autoscaling",
	"nice": "use systemd-run or systemd scheduling settings",
	"ionice": "use systemd-run or systemd scheduling settings",
	"cpus": "use systemd-run, cgroups or a container for resource limits",
	"memory": "use systemd-run, cgroups or a container for resource limits",
	"pids_limit": "use systemd-run, cgroups or a container for resource limits",
	"docker": "run the command in a container directly",
}


def discover_config(directory: Path | None = None) -> Path | None:
	"""Return the first known configuration file in *directory*, or None."""
	base = Path(directory) if directory is not None else Path.cwd()
	for candidate in DISCOVERY_CANDIDATES:
		path = base / candidate
		if path.is_file():
			return path
	return None


def load_config(path: Path) -> dict[str, StartOptions]:
	"""Parse and validate a configuration file into per-process start options."""
	path = Path(path)
	if not path.is_file():
		raise ConfigError(f"Configuration file '{path}' does not exist")
	data = _parse(path)
	if not isinstance(data, dict) or not isinstance(data.get("processes"), dict):
		raise ConfigError(f"{path}: must define a 'processes' table")
	for root_key in data:
		if root_key not in ("processes", "secrets_file"):
			raise ConfigError(f"{path}: unknown root key '{root_key}'")
	secrets_file = data.get("secrets_file")
	if secrets_file is not None and not isinstance(secrets_file, str):
		raise ConfigError(f"{path}: 'secrets_file' must be a string")
	processes: dict[str, Any] = data["processes"]
	if not processes:
		raise ConfigError(f"{path}: 'processes' must define at least one process")

	specs: dict[str, StartOptions] = {}
	for name, table in processes.items():
		if not isinstance(table, dict):
			raise ConfigError(f"{path}: process '{name}' must be a table")
		options = _process_options(path, name, table, secrets_file)
		try:
			options.validate()
		except ValueError as e:
			raise ConfigError(f"{path}: process '{name}': {e}") from e
		specs[name] = options
	return specs


def _parse(path: Path) -> Any:
	suffix = path.suffix.lower()
	if suffix == ".toml":
		try:
			return tomllib.loads(path.read_text(encoding="utf-8"))
		except tomllib.TOMLDecodeError as e:
			raise ConfigError(f"Invalid TOML in '{path}': {e}") from e
	if suffix in (".yaml", ".yml"):
		try:
			return yaml.safe_load(path.read_text(encoding="utf-8"))
		except yaml.YAMLError as e:
			raise ConfigError(f"Invalid YAML in '{path}': {e}") from e
	raise ConfigError(f"Unsupported configuration format '{suffix}'; use .toml, .yaml or .yml")


def _process_options(path: Path, name: str, table: dict[str, Any], secrets_file: str | None) -> StartOptions:
	if "name" in table:
		raise _cited(path, name, "'name' is not allowed; the table key already names the process")
	for key in table:
		if key in REMOVED_PROCESS_KEYS:
			raise _cited(path, name, f"'{key}' was removed in 1.0; {REMOVED_PROCESS_KEYS[key]}")
		if key not in PROCESS_KEYS:
			raise _cited(path, name, f"unknown key '{key}'")
	if "cmd" not in table:
		raise _cited(path, name, "'cmd' is required")

	return StartOptions(
		cmd=_command(path, name, table),
		name=name,
		restart=_boolean(path, name, table, "restart"),
		group=_optional_string(path, name, table, "group"),
		env_file=_optional_string(path, name, table, "env_file"),
		secrets_file=secrets_file,
		cwd=_optional_string(path, name, table, "cwd"),
		startup_timeout_seconds=_optional_number(path, name, table, "startup_timeout"),
		instances=_integer(path, name, table, "instances", default=1),
		scale=_optional_string(path, name, table, "scale"),
		depends_on=_string_list(path, name, table, "depends_on"),
	)


def _command(path: Path, name: str, table: dict[str, Any]) -> str:
	value = table["cmd"]
	if not isinstance(value, str):
		raise _cited(path, name, "'cmd' must be a string")
	if not value.strip():
		raise _cited(path, name, "'cmd' cannot be empty")
	return value


def _optional_string(path: Path, name: str, table: dict[str, Any], key: str) -> str | None:
	value = table.get(key)
	if value is None:
		return None
	if not isinstance(value, str):
		raise _cited(path, name, f"'{key}' must be a string")
	return value


def _boolean(path: Path, name: str, table: dict[str, Any], key: str) -> bool:
	value = table.get(key)
	if value is None:
		return False
	if not isinstance(value, bool):
		raise _cited(path, name, f"'{key}' must be a boolean")
	return value


def _integer(path: Path, name: str, table: dict[str, Any], key: str, default: int) -> int:
	value = _optional_integer(path, name, table, key)
	return default if value is None else value


def _optional_integer(path: Path, name: str, table: dict[str, Any], key: str) -> int | None:
	value = table.get(key)
	if value is None:
		return None
	if isinstance(value, bool) or not isinstance(value, int):
		raise _cited(path, name, f"'{key}' must be an integer")
	return value


def _optional_number(path: Path, name: str, table: dict[str, Any], key: str) -> float | None:
	value = table.get(key)
	if value is None:
		return None
	if isinstance(value, bool) or not isinstance(value, (int, float)):
		raise _cited(path, name, f"'{key}' must be a number")
	return value


def _string_list(path: Path, name: str, table: dict[str, Any], key: str) -> list[str]:
	value = table.get(key)
	if value is None:
		return []
	if not _is_string_list(value):
		raise _cited(path, name, f"'{key}' must be a list of strings")
	return list(value)


def _is_string_list(value: Any) -> bool:
	return isinstance(value, list) and all(isinstance(item, str) and item.strip() for item in value)


def _cited(path: Path, name: str, detail: str) -> ConfigError:
	return ConfigError(f"{path}: process '{name}': {detail}")
