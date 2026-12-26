"""Tests for CLI group commands"""

from typer.testing import CliRunner

from sentinel_cli import app
from sentinel_core.process import start_process
from sentinel_core.state import State

runner = CliRunner()


class TestGroupCommands:
	"""Tests for group management commands"""

	def test_group_create_command(self, state: State):
		"""Test creating a group"""
		result = runner.invoke(app, ["group", "create", "testgroup"])
		assert result.exit_code == 0
		assert "Created" in result.stdout
		assert "testgroup" in result.stdout

	def test_group_create_with_env(self, state: State):
		"""Test creating a group with env vars"""
		result = runner.invoke(
			app,
			["group", "create", "testgroup", "--env", "VAR1=value1", "--env", "VAR2=value2"],
		)
		assert result.exit_code == 0
		assert "Created" in result.stdout

	def test_group_create_duplicate(self, state: State):
		"""Test creating duplicate group fails"""
		runner.invoke(app, ["group", "create", "testgroup"])
		result = runner.invoke(app, ["group", "create", "testgroup"])
		assert result.exit_code != 0

	def test_group_list_empty(self):
		"""Test listing groups when none exist"""
		result = runner.invoke(app, ["group", "list"])
		assert result.exit_code == 0
		assert "No groups" in result.stdout or "GROUP" in result.stdout

	def test_group_list_with_groups(self, state: State):
		"""Test listing groups"""
		state.create_group("group1")
		state.create_group("group2")

		result = runner.invoke(app, ["group", "list"])
		assert result.exit_code == 0
		assert "group1" in result.stdout or "group2" in result.stdout

	def test_group_list_specific(self, state: State):
		"""Test listing specific group"""
		state.create_group("testgroup")
		info = start_process(state, "echo test", name="proc1")
		state.add_process_to_group("testgroup", info.id)

		result = runner.invoke(app, ["group", "list", "testgroup"])
		assert result.exit_code == 0
		assert "testgroup" in result.stdout
		assert "proc1" in result.stdout

	def test_group_list_nonexistent(self):
		"""Test listing nonexistent group"""
		result = runner.invoke(app, ["group", "list", "nonexistent"])
		assert result.exit_code != 0

	def test_group_add_process(self, state: State):
		"""Test adding process to group"""
		state.create_group("testgroup")
		info = start_process(state, "echo test", name="proc1")

		result = runner.invoke(app, ["group", "add", "testgroup", str(info.id)])
		assert result.exit_code == 0
		assert "Added" in result.stdout

	def test_group_add_nonexistent_group(self, state: State):
		"""Test adding to nonexistent group fails"""
		info = start_process(state, "echo test", name="proc1")
		result = runner.invoke(app, ["group", "add", "nonexistent", str(info.id)])
		assert result.exit_code != 0

	def test_group_add_nonexistent_process(self, state: State):
		"""Test adding nonexistent process fails"""
		state.create_group("testgroup")
		result = runner.invoke(app, ["group", "add", "testgroup", "9999"])
		assert result.exit_code != 0

	def test_group_remove_process(self, state: State):
		"""Test removing process from group"""
		state.create_group("testgroup")
		info = start_process(state, "echo test", name="proc1")
		state.add_process_to_group("testgroup", info.id)

		result = runner.invoke(app, ["group", "remove", str(info.id)])
		assert result.exit_code == 0
		assert "Removed" in result.stdout

	def test_group_remove_nonexistent_process(self):
		"""Test removing nonexistent process fails"""
		result = runner.invoke(app, ["group", "remove", "9999"])
		assert result.exit_code != 0

	def test_group_remove_process_not_in_group(self, state: State):
		"""Test removing a process that is not in any group"""
		info = start_process(state, "echo test", name="ungrouped")

		result = runner.invoke(app, ["group", "remove", str(info.id)])

		assert result.exit_code == 0
		assert "not in any group" in result.stdout

	def test_group_create_invalid_env_var(self, state: State):
		"""Test creating a group with a malformed KEY=VALUE env var fails"""
		result = runner.invoke(app, ["group", "create", "badenv", "--env", "NOEQUALS"])

		assert result.exit_code != 0
		assert "Invalid environment variable" in result.stdout

	def test_group_create_missing_env_file(self, state: State):
		"""Test creating a group with a missing env file fails"""
		result = runner.invoke(app, ["group", "create", "badfile", "--env-file", "/nonexistent/.env"])

		assert result.exit_code != 0
		assert "not found" in result.stdout

	def test_group_start(self, state: State):
		"""Test starting group processes"""
		state.create_group("testgroup")
		info1 = start_process(state, "echo test1", name="proc1")
		info2 = start_process(state, "echo test2", name="proc2")
		state.add_process_to_group("testgroup", info1.id)
		state.add_process_to_group("testgroup", info2.id)

		# Remove from state to simulate need to start
		state.remove_process(info1.id)
		state.remove_process(info2.id)

		result = runner.invoke(app, ["group", "start", "testgroup"])
		assert result.exit_code == 0

	def test_group_start_nonexistent(self):
		"""Test starting nonexistent group fails"""
		result = runner.invoke(app, ["group", "start", "nonexistent"])
		assert result.exit_code != 0

	def test_group_stop(self, state: State):
		"""Test stopping group processes"""
		state.create_group("testgroup")
		info1 = start_process(state, "sleep 10", name="proc1")
		info2 = start_process(state, "sleep 10", name="proc2")
		state.add_process_to_group("testgroup", info1.id)
		state.add_process_to_group("testgroup", info2.id)

		result = runner.invoke(app, ["group", "stop", "testgroup"])
		assert result.exit_code == 0

	def test_group_stop_nonexistent(self):
		"""Test stopping nonexistent group fails"""
		result = runner.invoke(app, ["group", "stop", "nonexistent"])
		assert result.exit_code != 0

	def test_group_restart(self, state: State):
		"""Test restarting group processes"""
		state.create_group("testgroup")
		info1 = start_process(state, "echo test1", name="proc1")
		info2 = start_process(state, "echo test2", name="proc2")
		state.add_process_to_group("testgroup", info1.id)
		state.add_process_to_group("testgroup", info2.id)

		result = runner.invoke(app, ["group", "restart", "testgroup"])
		assert result.exit_code == 0

	def test_group_delete(self, state: State):
		"""Test deleting a group"""
		state.create_group("testgroup")

		result = runner.invoke(app, ["group", "delete", "testgroup"])
		assert result.exit_code == 0
		assert "Deleted" in result.stdout

	def test_group_delete_nonexistent(self):
		"""Test deleting nonexistent group fails"""
		result = runner.invoke(app, ["group", "delete", "nonexistent"])
		assert result.exit_code != 0

	def test_group_delete_with_processes(self, state: State):
		"""Test deleting group with --with-processes"""
		state.create_group("testgroup")
		info1 = start_process(state, "sleep 10", name="proc1")
		state.add_process_to_group("testgroup", info1.id)

		result = runner.invoke(app, ["group", "delete", "testgroup", "--with-processes"])
		assert result.exit_code == 0
		assert "Deleted" in result.stdout

	def test_group_delete_with_stop_alias(self, state: State):
		"""Test deleting group with --stop alias"""
		state.create_group("testgroup")
		info1 = start_process(state, "sleep 10", name="proc1")
		state.add_process_to_group("testgroup", info1.id)

		result = runner.invoke(app, ["group", "delete", "testgroup", "--stop"])
		assert result.exit_code == 0
		assert "Deleted" in result.stdout

	def test_group_delete_unassigns_processes_without_flag(self, state: State):
		state.create_group("testgroup")
		info = start_process(state, "sleep 10", name="proc1")
		state.add_process_to_group("testgroup", info.id)

		result = runner.invoke(app, ["group", "delete", "testgroup"])
		assert result.exit_code == 0
		assert "unassigned from group" in result.stdout

	def test_group_list_specific_shows_env_and_empty_processes(self, state: State, tmp_path):
		env_file = tmp_path / "group.env"
		env_file.write_text("A=1\n")
		state.create_group("envgroup", env={"KEY": "VAL"}, env_file=str(env_file))

		result = runner.invoke(app, ["group", "list", "envgroup"])
		assert result.exit_code == 0
		assert "Environment file:" in result.stdout
		assert "KEY=VAL" in result.stdout
		assert "Processes: none" in result.stdout

	def test_group_stop_and_restart_empty_and_nonexistent(self, state: State):
		state.create_group("empty")

		assert runner.invoke(app, ["group", "stop", "empty"]).exit_code == 0
		assert runner.invoke(app, ["group", "restart", "empty"]).exit_code == 0
		assert runner.invoke(app, ["group", "restart", "missing"]).exit_code == 1

	def test_group_batch_errors_and_partial_failures(self, state: State, monkeypatch):
		import sentinel_cli.commands.group as group_mod
		from sentinel_core.dependencies import DependencyError

		state.create_group("web")
		info1 = start_process(state, "sleep 10", name="w1")
		info2 = start_process(state, "sleep 10", name="w2")
		state.add_process_to_group("web", info1.id)
		state.add_process_to_group("web", info2.id)

		for subcmd, helper in (
			("start", "batch_start_processes"),
			("restart", "batch_restart_processes"),
		):
			monkeypatch.setattr(
				group_mod,
				helper,
				lambda *a, **kw: (_ for _ in ()).throw(DependencyError("dep cycle")),
			)
			dep_res = runner.invoke(app, ["group", subcmd, "web"])
			assert dep_res.exit_code == 1
			assert "dep cycle" in dep_res.stdout

		for subcmd, helper in (
			("start", "batch_start_processes"),
			("stop", "batch_stop_processes"),
			("restart", "batch_restart_processes"),
		):
			monkeypatch.setattr(group_mod, helper, lambda *a, **kw: ([info1], [(info2, "failed")]))
			res = runner.invoke(app, ["group", subcmd, "web"])
			assert res.exit_code == 1
			assert "failed 1 process(es)" in res.stdout
