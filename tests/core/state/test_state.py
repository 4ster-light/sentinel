from datetime import datetime
from pathlib import Path

import pytest

from sentinel_core.state import PortInfo, ProcessInfo, State, get_log_paths


class TestProcessInfo:
	def test_to_dict(self):
		info = ProcessInfo(
			id=1,
			pid=12345,
			name="test",
			cmd="echo hello",
			cwd="/tmp",
			restart=True,
			started_at="2024-01-01T00:00:00",
			stdout_log="/tmp/test.stdout.log",
			stderr_log="/tmp/test.stderr.log",
			env={"VAR": "value"},
		)

		data = info.to_dict()

		assert data["id"] == 1
		assert data["pid"] == 12345
		assert data["name"] == "test"
		assert data["cmd"] == "echo hello"
		assert data["cwd"] == "/tmp"
		assert data["restart"] is True
		assert data["started_at"] == "2024-01-01T00:00:00"
		assert data["stdout_log"] == "/tmp/test.stdout.log"
		assert data["stderr_log"] == "/tmp/test.stderr.log"
		assert data["env"] == {"VAR": "value"}
		assert data["startup_timeout_seconds"] is None

	def test_to_dict_with_startup_timeout(self):
		info = ProcessInfo(
			id=1,
			pid=12345,
			name="test",
			cmd="echo hello",
			cwd="/tmp",
			restart=False,
			started_at="2024-01-01T00:00:00",
			stdout_log="/tmp/a.stdout.log",
			stderr_log="/tmp/a.stderr.log",
			startup_timeout_seconds=12.5,
		)
		data = info.to_dict()
		assert data["startup_timeout_seconds"] == 12.5

	def test_from_dict(self):
		data = {
			"id": 1,
			"pid": 12345,
			"name": "test",
			"cmd": "echo hello",
			"cwd": "/tmp",
			"restart": True,
			"started_at": "2024-01-01T00:00:00",
			"stdout_log": "/tmp/test.stdout.log",
			"stderr_log": "/tmp/test.stderr.log",
			"env": {"VAR": "value"},
		}

		info = ProcessInfo.from_dict(data)

		assert info.id == 1
		assert info.pid == 12345
		assert info.name == "test"
		assert info.cmd == "echo hello"
		assert info.cwd == "/tmp"
		assert info.restart is True
		assert info.started_at == "2024-01-01T00:00:00"
		assert info.stdout_log == "/tmp/test.stdout.log"
		assert info.stderr_log == "/tmp/test.stderr.log"
		assert info.env == {"VAR": "value"}

	def test_from_dict_without_env(self):
		data = {
			"id": 1,
			"pid": 12345,
			"name": "test",
			"cmd": "echo hello",
			"cwd": "/tmp",
			"restart": False,
			"started_at": "2024-01-01T00:00:00",
			"stdout_log": "/tmp/test.stdout.log",
			"stderr_log": "/tmp/test.stderr.log",
		}

		info = ProcessInfo.from_dict(data)

		assert info.env == {}
		assert info.startup_timeout_seconds is None


class TestPortInfo:
	def test_to_dict(self):
		info = PortInfo(port=8080, name="webapp", allocated_at="2024-01-01T00:00:00")

		data = info.to_dict()

		assert data["port"] == 8080
		assert data["name"] == "webapp"
		assert data["allocated_at"] == "2024-01-01T00:00:00"

	def test_from_dict(self):
		data = {"port": 8080, "name": "webapp", "allocated_at": "2024-01-01T00:00:00"}

		info = PortInfo.from_dict(data)

		assert info.port == 8080
		assert info.name == "webapp"
		assert info.allocated_at == "2024-01-01T00:00:00"


class TestState:
	def test_init(self, state: State):
		assert state.processes == {}
		assert state.ports == {}
		assert state.next_id == 1

	def test_get_next_id(self, state: State):
		id1 = state.get_next_id()
		id2 = state.get_next_id()
		id3 = state.get_next_id()

		assert id1 == 1
		assert id2 == 2
		assert id3 == 3
		assert state.next_id == 4

	def test_add_process(self, state: State):
		info = ProcessInfo(
			id=1,
			pid=12345,
			name="test",
			cmd="echo hello",
			cwd="/tmp",
			restart=False,
			started_at=datetime.now().isoformat(),
			stdout_log="/tmp/test.stdout.log",
			stderr_log="/tmp/test.stderr.log",
		)

		state.add_process(info)

		assert 1 in state.processes
		assert state.processes[1].name == "test"

	def test_get_process(self, state: State):
		info = ProcessInfo(
			id=1,
			pid=12345,
			name="test",
			cmd="echo hello",
			cwd="/tmp",
			restart=False,
			started_at=datetime.now().isoformat(),
			stdout_log="/tmp/test.stdout.log",
			stderr_log="/tmp/test.stderr.log",
		)

		state.add_process(info)

		retrieved = state.get_process(1)
		assert retrieved is not None
		assert retrieved.name == "test"
		assert state.get_process(999) is None

	def test_find_process_by_name(self, state: State):
		info = ProcessInfo(
			id=1,
			pid=12345,
			name="myapp",
			cmd="echo hello",
			cwd="/tmp",
			restart=False,
			started_at=datetime.now().isoformat(),
			stdout_log="/tmp/test.stdout.log",
			stderr_log="/tmp/test.stderr.log",
		)

		state.add_process(info)

		found = state.find_process_by_name("myapp")
		assert found is not None
		assert found.id == 1
		assert state.find_process_by_name("nonexistent") is None

	def test_remove_process(self, state: State):
		info = ProcessInfo(
			id=1,
			pid=12345,
			name="test",
			cmd="echo hello",
			cwd="/tmp",
			restart=False,
			started_at=datetime.now().isoformat(),
			stdout_log="/tmp/test.stdout.log",
			stderr_log="/tmp/test.stderr.log",
		)

		state.add_process(info)
		removed = state.remove_process(1)
		assert removed is not None
		assert removed.name == "test"
		assert 1 not in state.processes
		assert state.remove_process(1) is None

	def test_list_processes(self, state: State):
		for ident, name in ((1, "proc1"), (2, "proc2")):
			state.add_process(
				ProcessInfo(
					id=ident,
					pid=12345 + ident,
					name=name,
					cmd=f"echo {ident}",
					cwd="/tmp",
					restart=False,
					started_at=datetime.now().isoformat(),
					stdout_log="/tmp/test.stdout.log",
					stderr_log="/tmp/test.stderr.log",
				)
			)

		assert {p.name for p in state.list_processes()} == {"proc1", "proc2"}

	@pytest.mark.usefixtures("require_sockets")
	def test_allocate_port_auto(self, state: State):
		port = state.allocate_port("webapp")

		assert port is not None
		assert 1024 <= port <= 65535
		assert port in state.ports
		assert state.ports[port].name == "webapp"

	@pytest.mark.usefixtures("require_sockets")
	def test_allocate_port_specific(self, state: State):
		import socket

		sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
		sock.bind(("127.0.0.1", 0))
		available_port = sock.getsockname()[1]
		sock.close()

		port = state.allocate_port("webapp", available_port)

		assert port == available_port
		assert port in state.ports
		assert state.ports[port].name == "webapp"

	@pytest.mark.usefixtures("require_sockets")
	def test_allocate_port_duplicate(self, state: State):
		import socket

		sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
		sock.bind(("127.0.0.1", 0))
		available_port = sock.getsockname()[1]
		sock.close()

		assert state.allocate_port("webapp", available_port) == available_port
		assert state.allocate_port("other", available_port) is None

	@pytest.mark.usefixtures("require_sockets")
	def test_free_port(self, state: State):
		port = state.allocate_port("webapp")
		assert port is not None

		assert state.free_port(port) is True
		assert port not in state.ports
		assert state.free_port(port) is False

	@pytest.mark.usefixtures("require_sockets")
	def test_get_port(self, state: State):
		port = state.allocate_port("webapp")
		assert port is not None

		info = state.get_port(port)
		assert info is not None
		assert info.port == port
		assert info.name == "webapp"
		assert state.get_port(99999) is None

	@pytest.mark.usefixtures("require_sockets")
	def test_list_ports(self, state: State):
		state.allocate_port("webapp")
		state.allocate_port("api")
		state.allocate_port("webapp")

		assert len(state.list_ports()) == 3
		webapp_ports = state.list_ports(name="webapp")
		assert len(webapp_ports) == 2
		assert all(p.name == "webapp" for p in webapp_ports)
		api_ports = state.list_ports(name="api")
		assert len(api_ports) == 1
		assert api_ports[0].name == "api"

	@pytest.mark.usefixtures("require_sockets")
	def test_save_and_load(self, state: State, temp_state_dir: Path):
		info = ProcessInfo(
			id=1,
			pid=12345,
			name="test",
			cmd="echo hello",
			cwd="/tmp",
			restart=True,
			started_at="2024-01-01T00:00:00",
			stdout_log="/tmp/test.stdout.log",
			stderr_log="/tmp/test.stderr.log",
			env={"VAR": "value"},
		)
		state.add_process(info)
		state.allocate_port("webapp", 8080)
		state.get_next_id()

		new_state = State()

		assert new_state.next_id == 2
		assert 1 in new_state.processes
		assert new_state.processes[1].name == "test"
		assert new_state.processes[1].env == {"VAR": "value"}
		assert 8080 in new_state.ports
		assert new_state.ports[8080].name == "webapp"


class TestHelperFunctions:
	def test_get_log_paths(self):
		stdout, stderr = get_log_paths("myapp")

		assert stdout.name == "myapp.stdout.log"
		assert stderr.name == "myapp.stderr.log"
		assert stdout.parent == stderr.parent

	def test_get_log_paths_sanitization(self):
		stdout, stderr = get_log_paths("my app/with:special*chars?")

		assert stdout.name == "my%20app%2Fwith%3Aspecial%2Achars%3F.stdout.log"
		assert stderr.name == "my%20app%2Fwith%3Aspecial%2Achars%3F.stderr.log"


class TestFindProcess:
	def _add_process(self, state: State, id_: int, name: str) -> None:
		state.add_process(
			ProcessInfo(
				id=id_,
				pid=1000 + id_,
				name=name,
				cmd="sleep 10",
				cwd="/tmp",
				restart=False,
				started_at="2024-01-01T00:00:00",
				stdout_log="/tmp/out.log",
				stderr_log="/tmp/err.log",
			)
		)

	def test_find_process_by_int_id(self, state: State):
		self._add_process(state, 1, "alpha")
		found = state.find_process(1)
		assert found is not None
		assert found.name == "alpha"

	def test_find_process_by_numeric_string_prefers_id(self, state: State):
		self._add_process(state, 1, "alpha")
		found = state.find_process("1")
		assert found is not None
		assert found.name == "alpha"

	def test_find_process_by_name(self, state: State):
		self._add_process(state, 1, "alpha")
		found = state.find_process("alpha")
		assert found is not None
		assert found.id == 1

	def test_find_process_missing_returns_none(self, state: State):
		self._add_process(state, 1, "alpha")
		assert state.find_process(99) is None
		assert state.find_process("nope") is None
