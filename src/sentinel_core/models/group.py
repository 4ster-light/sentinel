"""Process groups"""

from dataclasses import dataclass, field
from typing import Any, Self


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
