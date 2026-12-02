"""Tests for cgroups v2 resource limits"""

import pytest

import sentinel_core.isolation.cgroups as cgroups
from sentinel_core.config.options import parse_memory_spec
from sentinel_core.isolation.cgroups import apply_limits, group_dir, limits_files, own_cgroup_dir, remove_group
from sentinel_core.models import CgroupConfig, DockerConfig, ProcessInfo
from sentinel_core.orchestration import cluster
from sentinel_core.orchestration.cluster import scale_cluster
from sentinel_core.process import cleanup_dead_processes, restart_process, start_process, stop_process
from sentinel_core.state import State


def write_cgroup_file(tmp_path, content):
	path = tmp_path / "self.cgroup"
	path.write_text(content)
	return path


def alt_cgroup_root(tmp_path):
	alt = tmp_path / "alt-cgroup"
	alt.mkdir()
	(alt / "cgroup.controllers").write_text("cpu io memory pids\n")
	return alt


class TestOwnCgroupDir:
	def test_parses_the_v2_line(self, tmp_path):
		cgroup_file = write_cgroup_file(tmp_path, "0::/user.slice/session-1\n")

		assert own_cgroup_dir(tmp_path, cgroup_file=cgroup_file) == tmp_path / "user.slice" / "session-1"

	def test_skips_v1_and_short_lines(self, tmp_path):
		cgroup_file = write_cgroup_file(tmp_path, "12:devices:/foo\ngarbage\n0::/real\n")

		assert own_cgroup_dir(tmp_path, cgroup_file=cgroup_file) == tmp_path / "real"

	def test_keeps_colons_and_a_leading_x_in_the_path(self, tmp_path):
		cgroup_file = write_cgroup_file(tmp_path, "0::/Xapp:two\n")

		assert own_cgroup_dir(tmp_path, cgroup_file=cgroup_file) == tmp_path / "Xapp:two"

	def test_reports_a_file_without_a_v2_line(self, tmp_path):
		cgroup_file = write_cgroup_file(tmp_path, "12:devices:/foo\n")

		with pytest.raises(ValueError, match="cannot find the caller's cgroup in /proc/self/cgroup") as excinfo:
			own_cgroup_dir(tmp_path, cgroup_file=cgroup_file)

		assert str(excinfo.value) == "cannot find the caller's cgroup in /proc/self/cgroup"

	def test_reports_an_unreadable_file(self, tmp_path):
		with pytest.raises(ValueError, match="cannot read /proc/self/cgroup"):
			own_cgroup_dir(tmp_path, cgroup_file=tmp_path / "absent.cgroup")


class TestParseMemorySpec:
	def test_none(self):
		assert parse_memory_spec(None) is None

	@pytest.mark.parametrize(
		("raw", "expected"),
		[
			("2048", 2048),
			("100K", 100 * 1024),
			("512M", 512 * 1024**2),
			("1G", 1024**3),
			("1.5G", int(1.5 * 1024**3)),
			("2m", 2 * 1024**2),
		],
	)
	def test_parses_bytes_and_suffixes(self, raw, expected):
		assert parse_memory_spec(raw) == expected

	@pytest.mark.parametrize("raw", ["", "   ", "512X", "M", "abc", "-5M", "0"])
	def test_invalid_raises(self, raw):
		with pytest.raises(ValueError, match="invalid --memory"):
			parse_memory_spec(raw)


class TestGroupDir:
	def test_leaf_lives_under_the_sentinel_parent(self, cgroup_root):
		assert group_dir("web") == own_cgroup_dir(cgroup_root) / "sentinel" / "web"

	def test_requires_a_v2_unified_hierarchy(self, tmp_path, monkeypatch):
		root = tmp_path / "cgroup"
		root.mkdir()
		monkeypatch.setattr(cgroups, "CGROUP_ROOT", root)

		with pytest.raises(ValueError, match="cgroups v2"):
			group_dir("web")

	def test_uses_the_given_root_over_the_default(self, cgroup_root, tmp_path):
		alt_root = alt_cgroup_root(tmp_path)

		assert group_dir("web", root=alt_root) == own_cgroup_dir(alt_root) / "sentinel" / "web"


class TestLimitsFiles:
	def test_cpu_share_becomes_a_quota(self):
		assert limits_files(CgroupConfig(cpus=1.5)) == {"cpu.max": "150000 100000"}

	def test_fractional_share_rounds_to_the_period(self):
		assert limits_files(CgroupConfig(cpus=0.25)) == {"cpu.max": "25000 100000"}

	def test_all_three_limits(self):
		files = limits_files(CgroupConfig(cpus=1, memory_bytes=1024, pids_limit=5))

		assert files == {"cpu.max": "100000 100000", "memory.max": "1024", "pids.max": "5"}


class TestApplyLimits:
	def test_creates_the_parent_and_leaf_and_moves_the_pid(self, cgroup_root):
		leaf = apply_limits("web", 4242, CgroupConfig(cpus=1, memory_bytes=1024, pids_limit=5))

		assert leaf == group_dir("web")
		assert (leaf / "cpu.max").read_text(encoding="utf-8") == "100000 100000"
		assert (leaf / "memory.max").read_text(encoding="utf-8") == "1024"
		assert (leaf / "pids.max").read_text(encoding="utf-8") == "5"
		assert (leaf / "cgroup.procs").read_text(encoding="utf-8") == "4242\n"

	def test_a_second_start_replaces_the_limits(self, cgroup_root):
		apply_limits("web", 1, CgroupConfig(memory_bytes=1024))

		leaf = apply_limits("web", 2, CgroupConfig(memory_bytes=2048))

		assert (leaf / "memory.max").read_text(encoding="utf-8") == "2048"
		assert (leaf / "cgroup.procs").read_text(encoding="utf-8") == "2\n"

	def test_an_unwritable_tree_fails_with_a_clear_error(self, cgroup_root):
		parent = own_cgroup_dir(cgroup_root) / "sentinel"
		parent.parent.mkdir(parents=True, exist_ok=True)
		parent.write_text("occupied by a file", encoding="utf-8")

		with pytest.raises(ValueError, match="cannot apply cgroup limits"):
			apply_limits("web", 4242, CgroupConfig(cpus=1))

	def test_a_control_file_that_cannot_be_written_fails(self, cgroup_root):
		apply_limits("web", 1, CgroupConfig(cpus=1))
		leaf = group_dir("web")
		(leaf / "memory.max").unlink(missing_ok=True)
		(leaf / "memory.max").mkdir()

		with pytest.raises(ValueError, match="cannot apply cgroup limits"):
			apply_limits("web", 2, CgroupConfig(cpus=1, memory_bytes=1024))

	def test_uses_the_given_root_over_the_default(self, cgroup_root, tmp_path):
		alt_root = alt_cgroup_root(tmp_path)

		leaf = apply_limits("web", 4242, CgroupConfig(cpus=1), root=alt_root)

		assert leaf == group_dir("web", root=alt_root)


class TestRemoveGroup:
	def test_removes_an_empty_leaf(self, cgroup_root):
		apply_limits("web", 4242, CgroupConfig(cpus=1, memory_bytes=1024, pids_limit=5))

		leaf = group_dir("web")
		remove_group("web")

		assert not leaf.exists()

	def test_a_missing_group_is_tolerated(self, cgroup_root):
		remove_group("nope")

	def test_an_unreadable_tree_is_tolerated(self, cgroup_root, monkeypatch):
		def broken_own_dir(root):
			raise ValueError("no cgroup here")

		monkeypatch.setattr(cgroups, "own_cgroup_dir", broken_own_dir)
		remove_group("web")

	def test_uses_the_given_root_over_the_default(self, cgroup_root, tmp_path):
		alt_root = alt_cgroup_root(tmp_path)
		leaf = apply_limits("web", 4242, CgroupConfig(cpus=1), root=alt_root)

		remove_group("web", root=alt_root)

		assert not leaf.exists()

	def test_a_busy_group_is_tolerated(self, cgroup_root):
		apply_limits("web", 4242, CgroupConfig(cpus=1))
		(group_dir("web") / "child").mkdir()

		leaf = group_dir("web")
		remove_group("web")

		assert leaf.exists()

	def test_tolerates_an_unlinkable_control_file(self, cgroup_root):
		apply_limits("web", 4242, CgroupConfig(cpus=1))
		leaf = group_dir("web")
		(leaf / "cpu.max").unlink(missing_ok=True)
		(leaf / "cpu.max").mkdir()

		remove_group("web")

		assert leaf.exists()

	def test_a_tree_without_v2_is_tolerated(self, tmp_path, monkeypatch):
		root = tmp_path / "cgroup"
		root.mkdir()
		monkeypatch.setattr(cgroups, "CGROUP_ROOT", root)

		remove_group("web")


class TestCgroupConfigRoundTrip:
	def test_round_trip(self):
		config = CgroupConfig(cpus=1.5, memory_bytes=536870912, pids_limit=100)

		assert CgroupConfig.from_dict(config.to_dict()) == config

	def test_defaults_are_unlimited(self):
		config = CgroupConfig()

		assert config.cpus is None
		assert config.memory_bytes is None
		assert config.pids_limit is None
		assert CgroupConfig.from_dict(config.to_dict()) == config

	def test_process_info_persists_the_limits(self):
		info = ProcessInfo(
			id=1,
			pid=2,
			name="web",
			cmd="sleep 30",
			cwd="/",
			restart=False,
			started_at="",
			stdout_log="",
			stderr_log="",
			cgroup=CgroupConfig(cpus=1, memory_bytes=1024),
		)

		assert ProcessInfo.from_dict(info.to_dict()).cgroup == CgroupConfig(cpus=1.0, memory_bytes=1024)

	def test_legacy_state_without_limits_loads(self):
		data = {
			"id": 1,
			"pid": 2,
			"name": "web",
			"cmd": "true",
			"cwd": "/",
			"restart": False,
			"started_at": "",
			"stdout_log": "",
			"stderr_log": "",
		}

		assert ProcessInfo.from_dict(data).cgroup is None


class TestStartAppliesLimits:
	def test_start_records_and_applies_the_limits(self, state: State, cgroup_root, spawn_process):
		info = spawn_process("sleep 60", name="limited", cgroup=CgroupConfig(cpus=1, memory_bytes=1024, pids_limit=5))

		leaf = group_dir("limited")
		assert info.cgroup == CgroupConfig(cpus=1, memory_bytes=1024, pids_limit=5)
		assert (leaf / "cpu.max").read_text(encoding="utf-8") == "100000 100000"
		assert str(info.pid) in (leaf / "cgroup.procs").read_text(encoding="utf-8")

	def test_stop_removes_the_leaf(self, state: State, cgroup_root, spawn_process, wait_for, pid_is_gone):
		info = spawn_process("sleep 60", name="limited", cgroup=CgroupConfig(cpus=1))

		leaf = group_dir("limited")
		stop_process(state, info.id)
		wait_for(lambda: pid_is_gone(info.pid))

		assert not leaf.exists()

	def test_restart_reapplies_the_limits(self, state: State, cgroup_root, spawn_process):
		spawn_process("sleep 60", name="limited", cgroup=CgroupConfig(cpus=1, memory_bytes=1024))

		restarted = restart_process(state, "limited")

		leaf = group_dir("limited")
		assert str(restarted.pid) in (leaf / "cgroup.procs").read_text(encoding="utf-8")
		assert (leaf / "memory.max").read_text(encoding="utf-8") == "1024"

	def test_start_failure_leaves_no_leaf(self, state: State, cgroup_root):
		parent = own_cgroup_dir(cgroup_root) / "sentinel"
		parent.parent.mkdir(parents=True, exist_ok=True)
		parent.write_text("occupied by a file", encoding="utf-8")

		with pytest.raises(ValueError, match="cannot apply cgroup limits"):
			start_process(state, "sleep 60", name="limited", cgroup=CgroupConfig(cpus=1))

		assert not group_dir("limited").exists()

	def test_cleanup_removes_the_leaf_of_a_dead_process(
		self, state: State, cgroup_root, spawn_process, wait_for, pid_is_gone
	):
		info = spawn_process("true", name="gone", cgroup=CgroupConfig(cpus=1))

		leaf = group_dir("gone")
		wait_for(lambda: pid_is_gone(info.pid))
		cleanup_dead_processes(state)

		assert not leaf.exists()

	def test_limits_are_refused_for_docker_processes(self, state: State):
		with pytest.raises(ValueError, match="cannot be combined"):
			start_process(
				state, "docker run x", name="boxed", docker=DockerConfig(image="alpine"), cgroup=CgroupConfig(cpus=1)
			)


class TestClusterPassesLimits:
	def test_a_scaled_instance_inherits_the_limits(self, state: State, monkeypatch):
		recorded: list[dict] = []

		def spy_start(state, cmd, **kwargs):
			recorded.append(dict(kwargs))
			return ProcessInfo(
				id=9,
				pid=123,
				name=kwargs.get("name", "x"),
				cmd=cmd,
				cwd="/",
				restart=False,
				started_at="",
				stdout_log="",
				stderr_log="",
			)

		monkeypatch.setattr(cluster, "start_process", spy_start)
		template = ProcessInfo(
			id=1,
			pid=0,
			name="web-1",
			cmd="sleep 60",
			cwd="/",
			restart=False,
			started_at="",
			stdout_log="",
			stderr_log="",
			cluster="web",
			cluster_index=1,
			cluster_min=2,
			cluster_max=2,
			cgroup=CgroupConfig(cpus=1),
		)
		state.add_process(template)

		scale_cluster(state, "web", 2)

		assert recorded[0]["cgroup"] == CgroupConfig(cpus=1)
