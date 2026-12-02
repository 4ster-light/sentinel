"""Import direction rules for sentinel_core."""

import ast
from pathlib import Path

import sentinel_core

CORE = Path(sentinel_core.__file__).parent

RANKS = {
	"errors": 0,
	"humanize": 0,
	"models": 0,
	"isolation": 1,
	"state": 1,
	"dependencies": 1,
	"process": 2,
	"config": 3,
	"metrics": 3,
	"orchestration": 3,
	"remote": 3,
}


def domain(module: str) -> str | None:
	parts = module.split(".")
	if parts[0] != "sentinel_core" or len(parts) < 2:
		return None
	return parts[1]


def imports_of(path: Path) -> set[str]:
	tree = ast.parse(path.read_text())
	found: set[str] = set()
	for node in ast.walk(tree):
		if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module is not None:
			found.add(node.module)
		elif isinstance(node, ast.Import):
			found.update(alias.name for alias in node.names)
	return found


def test_core_imports_point_downward() -> None:
	violations: list[str] = []
	for path in sorted(CORE.rglob("*.py")):
		relative = path.relative_to(CORE).with_suffix("")
		parts = [part for part in relative.parts if part != "__init__"]
		if not parts:
			continue
		source = parts[0]
		if source not in RANKS:
			continue
		for target in imports_of(path):
			other = domain(target)
			if other is None or other == source:
				continue
			if RANKS.get(other, 99) > RANKS[source]:
				violations.append(f"{relative}: {source} imports {other}")
	assert not violations, "\n".join(violations)
