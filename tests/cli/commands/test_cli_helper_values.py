"""Value tests for the cluster helpers"""

import pytest

import sentinel_cli.commands.cluster as cluster
from sentinel_core.models import ProcessInfo


def info(name: str = "api", ident: int = 1) -> ProcessInfo:
	return ProcessInfo(
		id=ident,
		pid=4242,
		name=name,
		cmd="true",
		cwd="/",
		restart=True,
		started_at="",
		stdout_log="",
		stderr_log="",
	)


class TestClusterRunning:
	def test_running_when_managed(self, monkeypatch: pytest.MonkeyPatch) -> None:
		monkeypatch.setattr(cluster, "managed_process", lambda target: object())

		assert cluster._running(info()) is True

	def test_not_running_when_missing(self, monkeypatch: pytest.MonkeyPatch) -> None:
		monkeypatch.setattr(cluster, "managed_process", lambda target: None)

		assert cluster._running(info()) is False

	def test_not_running_on_an_identity_error(self, monkeypatch: pytest.MonkeyPatch) -> None:
		def stale(target: ProcessInfo) -> object:
			raise cluster.ProcessIdentityError("stale")

		monkeypatch.setattr(cluster, "managed_process", stale)

		assert cluster._running(info()) is False
