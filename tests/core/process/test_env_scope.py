"""Tests for explicit environment files"""

from pathlib import Path

from sentinel_core.process import start_process


def test_explicit_env_file_overrides_inherited_values(
	state, spawn_process, tmp_path: Path, monkeypatch, wait_for
) -> None:
	monkeypatch.setenv("SENTINEL_SCOPE_VALUE", "from-host")
	env_file = tmp_path / "app.env"
	env_file.write_text("SENTINEL_SCOPE_VALUE=from-file\nONLY_IN_FILE=yes\n")
	output = tmp_path / "output.txt"
	spawn_process(
		f"sh -c 'printf %s \"$SENTINEL_SCOPE_VALUE\" > {output}'",
		name="scope",
		env_file=str(env_file),
	)
	wait_for(lambda: output.exists() and output.read_text() == "from-file")


def test_explicit_file_overrides_process_env(state, tmp_path: Path, wait_for) -> None:
	env_file = tmp_path / "app.env"
	env_file.write_text("SENTINEL_SCOPE_VALUE=from-file\n")
	output = tmp_path / "output.txt"
	start_process(
		state,
		f"sh -c 'printf %s \"$SENTINEL_SCOPE_VALUE\" > {output}'",
		name="scope-override",
		env_file=str(env_file),
		env={"SENTINEL_SCOPE_VALUE": "from-process"},
	)
	wait_for(lambda: output.exists() and output.read_text() == "from-file")
