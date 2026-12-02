"""Remote hosts"""

from dataclasses import dataclass
from typing import Any, Self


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
