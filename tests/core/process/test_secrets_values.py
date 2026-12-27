"""Value tests for secrets read by process commands"""

from pathlib import Path

import pytest

from sentinel_core.process import restart_process, start_process
from sentinel_core.state import State


def write_secrets(tmp_path: Path, content: str = "TOKEN=topsecret-value\n") -> Path:
	path = tmp_path / "secrets.env"
	path.write_text(content)
	return path


class TestSecretsAtStart:
	def test_resolves_a_reference_from_the_secrets_file(self, state: State, tmp_path, spawn_process, wait_for):
		secrets = write_secrets(tmp_path)
		out = tmp_path / "token.txt"

		info = spawn_process(f'printf %s "${{TOKEN}}" > {out}', name="sealed", secrets_file=str(secrets))

		wait_for(lambda: out.exists() and out.stat().st_size > 0)
		assert out.read_text(encoding="utf-8") == "topsecret-value"
		assert "${TOKEN}" in info.cmd

	def test_the_state_keeps_the_reference_and_never_the_value(self, state: State, tmp_path, spawn_process, wait_for):
		secrets = write_secrets(tmp_path)
		out = tmp_path / "token.txt"

		info = spawn_process(f'printf %s "${{TOKEN}}" > {out}', name="sealed", secrets_file=str(secrets))

		wait_for(lambda: out.exists() and out.stat().st_size > 0)
		raw_state = (state.store.state_dir / "state.json").read_text(encoding="utf-8")
		assert "${TOKEN}" in raw_state
		assert "topsecret-value" not in raw_state
		assert info.secrets_file == str(secrets.resolve())

	def test_the_environment_resolves_a_reference_without_a_file(
		self, state: State, tmp_path, monkeypatch, spawn_process, wait_for
	):
		out = tmp_path / "token.txt"
		monkeypatch.setenv("SENTINEL_TEST_TOKEN", "from-env")

		spawn_process(f'printf %s "${{SENTINEL_TEST_TOKEN}}" > {out}', name="sealed")

		wait_for(lambda: out.exists() and out.stat().st_size > 0)
		assert out.read_text(encoding="utf-8") == "from-env"

	def test_a_missing_name_fails_the_start(self, state: State):
		with pytest.raises(ValueError, match="NOPE_TOKEN") as excinfo:
			start_process(state, 'echo "${NOPE_TOKEN}"', name="sealed")

		assert "do not set it" in str(excinfo.value)

	def test_a_missing_secrets_file_fails_the_start(self, state: State, tmp_path):
		with pytest.raises(ValueError, match="Cannot load secrets file"):
			start_process(state, "sleep 60", name="sealed", secrets_file=str(tmp_path / "absent.env"))

	def test_a_restart_keeps_the_secrets(self, state: State, tmp_path, spawn_process, wait_for):
		secrets = write_secrets(tmp_path)
		out = tmp_path / "token.txt"
		spawn_process(f'printf %s "${{TOKEN}}" > {out}; sleep 60', name="sealed", secrets_file=str(secrets))
		wait_for(lambda: out.exists() and out.stat().st_size > 0)
		out.unlink()

		restarted = restart_process(state, "sealed")

		wait_for(lambda: out.exists() and out.stat().st_size > 0)
		assert restarted.secrets_file == str(secrets.resolve())
		assert out.read_text(encoding="utf-8") == "topsecret-value"
