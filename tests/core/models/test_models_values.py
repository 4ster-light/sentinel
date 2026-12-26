"""Round-trip tests for the state models"""

from sentinel_core.models import GroupInfo, PortInfo, ProcessInfo


class TestProcessInfo:
	def test_round_trips_every_retained_field(self) -> None:
		info = ProcessInfo(
			id=1,
			pid=2,
			name="api",
			cmd="true",
			cwd="/",
			restart=True,
			started_at="2026-01-01T00:00:00",
			stdout_log="out.log",
			stderr_log="err.log",
			env={"A": "1"},
			group="staff",
			depends_on=["db"],
			cluster="web",
			cluster_index=1,
			cluster_min=2,
			cluster_max=4,
			env_file=".env",
			secrets_file="secrets.env",
			startup_timeout_seconds=30.0,
			stopped=True,
			create_time=3.0,
			base_env={"B": "2"},
		)

		assert ProcessInfo.from_dict(info.to_dict()) == info

	def test_defaults_fill_missing_keys(self) -> None:
		data = {
			"id": 1,
			"pid": 2,
			"name": "api",
			"cmd": "true",
			"cwd": "/",
			"restart": False,
			"started_at": "",
			"stdout_log": "",
			"stderr_log": "",
		}

		info = ProcessInfo.from_dict(data)

		assert info.env == {}
		assert info.depends_on == []
		assert info.stopped is False
		assert info.create_time is None
		assert info.base_env is None

	def test_ignores_removed_legacy_fields(self) -> None:
		info = ProcessInfo.from_dict(
			{
				"id": 1,
				"pid": 2,
				"name": "api",
				"cmd": "true",
				"cwd": "/",
				"restart": False,
				"started_at": "",
				"stdout_log": "",
				"stderr_log": "",
				"user": "alice",
				"autoscale": {"cpu_high": 80},
				"health_check": {"kind": "tcp", "target": "host:1"},
				"docker": {"image": "nginx"},
				"cgroup": {"cpus": 1},
				"nice": 5,
			}
		)

		assert info == ProcessInfo(
			id=1,
			pid=2,
			name="api",
			cmd="true",
			cwd="/",
			restart=False,
			started_at="",
			stdout_log="",
			stderr_log="",
		)


class TestOtherModels:
	def test_group_round_trips(self) -> None:
		group = GroupInfo(name="web", created_at="t", env={"A": "1"}, env_file=".env")

		assert GroupInfo.from_dict(group.to_dict()) == group

	def test_port_round_trips(self) -> None:
		port = PortInfo(port=4000, name="web", allocated_at="t")

		assert PortInfo.from_dict(port.to_dict()) == port
