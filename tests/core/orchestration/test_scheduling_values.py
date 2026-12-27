"""Value tests for dependency ordering and scale ranges"""

import pytest

from sentinel_core.dependencies import DependencyError, _find_cycle, start_order, stop_order
from sentinel_core.models import ProcessInfo
from sentinel_core.orchestration.cluster import ScaleSpec, instance_name


def process(name: str, depends_on: tuple[str, ...] = ()) -> ProcessInfo:
	return ProcessInfo(
		id=0,
		pid=0,
		name=name,
		cmd="true",
		cwd="/",
		restart=False,
		started_at="",
		stdout_log="",
		stderr_log="",
		depends_on=list(depends_on),
	)


class TestStartOrder:
	def test_dependency_precedes_dependent(self) -> None:
		web = process("web", ("app",))
		app = process("app", ("db",))
		db = process("db")

		assert [p.name for p in start_order([web, app, db])] == ["db", "app", "web"]

	def test_diamond_keeps_input_order_between_peers(self) -> None:
		top = process("top", ("left", "right"))
		left = process("left", ("base",))
		right = process("right", ("base",))
		base = process("base")

		assert [p.name for p in start_order([top, left, right, base])] == ["base", "left", "right", "top"]

	def test_independent_processes_keep_input_order(self) -> None:
		assert [p.name for p in start_order([process("c"), process("a"), process("b")])] == ["c", "a", "b"]

	def test_unknown_dependency_is_rejected(self) -> None:
		with pytest.raises(DependencyError) as excinfo:
			start_order([process("web", ("db",))])

		assert str(excinfo.value) == "Process 'web' depends on 'db', which is neither in this batch nor running"

	def test_available_dependency_is_accepted(self) -> None:
		assert [p.name for p in start_order([process("web", ("db",))], available={"db"})] == ["web"]

	def test_non_strict_ignores_an_unknown_dependency(self) -> None:
		assert [p.name for p in start_order([process("web", ("db",))], strict=False)] == ["web"]

	def test_duplicate_name_is_rejected(self) -> None:
		with pytest.raises(DependencyError) as excinfo:
			start_order([process("web"), process("web")])

		assert str(excinfo.value) == "Duplicate process name 'web' in the dependency graph"

	def test_self_dependency_is_rejected(self) -> None:
		with pytest.raises(DependencyError) as excinfo:
			start_order([process("web", ("web",))])

		assert str(excinfo.value) == "Process 'web' cannot depend on itself"

	def test_cycle_reports_one_path(self) -> None:
		with pytest.raises(DependencyError) as excinfo:
			start_order([process("a", ("b",)), process("b", ("a",))])

		assert str(excinfo.value) == "Dependency cycle: a -> b -> a"

	def test_duplicate_dependency_edges_count_once(self) -> None:
		web = process("web", ("db", "db"))
		db = process("db")

		assert [p.name for p in start_order([web, db])] == ["db", "web"]

	def test_multi_dependency_waits_for_all_prerequisites(self) -> None:
		a = process("a")
		b = process("b", ("a",))
		c = process("c", ("a", "b"))

		assert [p.name for p in start_order([c, b, a])] == ["a", "b", "c"]

	def test_cycle_after_ready_node_reports_only_cycle(self) -> None:
		root = process("root")
		a = process("a", ("root", "b"))
		b = process("b", ("a",))

		with pytest.raises(DependencyError) as excinfo:
			start_order([root, a, b])

		assert str(excinfo.value) == "Dependency cycle: a -> b -> a"


class TestStopOrder:
	def test_reverses_the_start_order(self) -> None:
		web = process("web", ("db",))
		db = process("db")

		assert [p.name for p in stop_order([db, web])] == ["web", "db"]

	def test_ignores_missing_external_dependencies(self) -> None:
		web = process("web", ("external",))
		db = process("db")

		assert [p.name for p in stop_order([web, db])] == ["db", "web"]

	def test_cycle_falls_back_to_the_input_order(self) -> None:
		a = process("a", ("b",))
		b = process("b", ("a",))

		assert [p.name for p in stop_order([a, b])] == ["a", "b"]


class TestFindCycle:
	def test_returns_the_sorted_nodes_without_a_cycle(self) -> None:
		assert _find_cycle({"b", "a"}, {"a": [], "b": []}) == ["a", "b"]

	def test_skips_dependents_outside_the_node_set(self) -> None:
		assert _find_cycle({"a", "b"}, {"a": ["outside", "b"], "b": ["a"], "outside": []}) == ["a", "b", "a"]


class TestScaleSpec:
	@pytest.mark.parametrize(
		("raw", "expected"),
		[("2", (2, 2)), ("2-4", (2, 4)), (" 3 ", (3, 3)), ("1-64", (1, 64))],
	)
	def test_parses_a_range(self, raw: str, expected: tuple[int, int]) -> None:
		spec = ScaleSpec.parse(raw)

		assert (spec.min_instances, spec.max_instances) == expected

	@pytest.mark.parametrize("raw", ["0", "4-2", "1-65", "x", "2-", "-3", ""])
	def test_rejects_an_invalid_range(self, raw: str) -> None:
		with pytest.raises(ValueError, match="scale"):
			ScaleSpec.parse(raw)

	@pytest.mark.parametrize(("count", "expected"), [(1, False), (2, True), (3, True), (4, True), (5, False)])
	def test_allows_the_inclusive_range(self, count: int, expected: bool) -> None:
		assert ScaleSpec(2, 4).allows(count) is expected

	def test_describes_a_fixed_size_and_a_range(self) -> None:
		assert ScaleSpec(2, 2).describe() == "2"
		assert ScaleSpec(2, 4).describe() == "2-4"

	def test_instance_name(self) -> None:
		assert instance_name("web", 2) == "web-2"
