"""Render systemd user units from recorded Sentinel processes"""

import re
import shlex
from collections.abc import Sequence

from sentinel_core.state import ProcessInfo

_SAFE_NAME = re.compile(r"[^A-Za-z0-9._:@-]")
_MAX_UNIT_NAME = 200


def _safe_name(name: str) -> str:
	cleaned = _SAFE_NAME.sub("_", name.strip())
	if not cleaned:
		raise ValueError("Process or group name cannot be empty")
	return cleaned


def unit_name(name: str) -> str:
	"""Service unit name for one recorded process."""
	return f"sentinel-{_safe_name(name)[:_MAX_UNIT_NAME]}.service"


def _escape(value: str) -> str:
	"""Escape systemd specifiers and variables in a literal value."""
	return value.replace("%", "%%").replace("$", "$$")


def _quote(value: str) -> str:
	escaped = _escape(value).replace("\\", "\\\\").replace('"', '\\"')
	return f'"{escaped}"'


def _check_fields(values: Sequence[str]) -> None:
	for value in values:
		if any(char in value for char in "\n\r\0"):
			raise ValueError("Unit fields cannot contain newlines or NUL bytes")


def _launch_key(info: ProcessInfo) -> tuple[str, str, str | None, str | None, bool]:
	return (info.cmd, info.cwd, info.env_file, info.secrets_file, info.restart)


def _service_lines(
	description: str,
	info: ProcessInfo,
	*,
	kill_mode: str = "control-group",
) -> list[str]:
	_check_fields(
		[value for value in (description, info.cmd, info.cwd, info.env_file, info.secrets_file) if value is not None]
	)
	lines = [
		"[Unit]",
		f"Description={description}",
		"After=network.target",
		"",
		"[Service]",
		"Type=simple",
		f"WorkingDirectory={_escape(info.cwd)}",
		f"ExecStart=/bin/sh -c {_quote(info.cmd)}",
	]
	if info.env_file is not None:
		lines.append(f"EnvironmentFile={_escape(info.env_file)}")
	if info.secrets_file is not None:
		lines.append(f"EnvironmentFile={_escape(info.secrets_file)}")
	lines.extend(
		[
			f"KillMode={kill_mode}",
			"KillSignal=SIGTERM",
			"TimeoutStopSec=10",
			"StandardOutput=journal",
			"StandardError=journal",
			f"Restart={'on-failure' if info.restart else 'no'}",
			"",
			"[Install]",
			"WantedBy=default.target",
		]
	)
	return lines


def render_systemd_service(info: ProcessInfo) -> str:
	"""Render one user service unit and the handoff steps for a recorded process."""
	unit = unit_name(info.name)
	lines = [
		f"# {unit}",
		"# Stop the Sentinel-managed instance first:",
		f"#   sentinel stop {shlex.quote(info.name)}",
		"# Then load and enable the unit:",
		"#   systemctl --user daemon-reload",
		f"#   systemctl --user enable --now {unit}",
		"",
		*_service_lines(f"Sentinel process: {_escape(info.name)}", info),
	]
	return "\n".join(lines) + "\n"


def render_systemd_group(group_name: str, members: Sequence[ProcessInfo]) -> str:
	"""Render one template unit plus a target for a uniform group.

	Groups whose members need different commands or launch settings are rejected
	so the operator can generate one unit per process instead.
	"""
	if not members:
		raise ValueError(f"Group '{group_name}' has no processes")
	first = members[0]
	for member in members[1:]:
		if _launch_key(member) != _launch_key(first):
			raise ValueError(
				f"Group '{group_name}' mixes commands or launch settings that need separate units; "
				"run 'sentinel unit systemd <name>' for each process"
			)

	group_component = _safe_name(group_name)
	template_name = f"sentinel-{group_component}@.service"
	target_name = f"sentinel-{group_component}.target"
	instances: list[str] = []
	seen: set[str] = set()
	for member in members:
		instance = _safe_name(member.name)
		if instance in seen:
			raise ValueError(f"Group '{group_name}' has duplicate unit instance names after sanitising")
		seen.add(instance)
		instances.append(instance)

	template_lines = [
		f"# {template_name}",
		"# Stop the Sentinel-managed instances first:",
		f"#   sentinel group stop {shlex.quote(group_name)}",
		"# Then load and enable the target:",
		"#   systemctl --user daemon-reload",
		f"#   systemctl --user enable --now {target_name}",
		"",
		*_service_lines(f"Sentinel process group {_escape(group_name)}: %i", first),
	]
	target_lines = [
		f"# {target_name}",
		"[Unit]",
		f"Description={_escape(f'Sentinel process group: {group_name}')}",
		"Wants=" + " ".join(f"sentinel-{group_component}@{instance}.service" for instance in instances),
		"",
		"[Install]",
		"WantedBy=default.target",
	]
	return "\n".join(template_lines) + "\n\n" + "\n".join(target_lines) + "\n"
