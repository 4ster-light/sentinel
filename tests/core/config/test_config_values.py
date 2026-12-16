"""Value tests for the configuration loader"""

from pathlib import Path

import pytest

from sentinel_core.config import ConfigError, load_config
from sentinel_core.config.options import StartOptions
from sentinel_core.config.up import _template
from sentinel_core.orchestration.cluster import ScaleSpec


def write_config(tmp_path: Path, content: str) -> Path:
	path = tmp_path / "sentinel.toml"
	path.write_text(content)
	return path


FULL_PROCESS = """\
[processes.api]
cmd = "python app.py"
restart = true
group = "staff"
env_file = ".env"
cwd = "/srv/app"
startup_timeout = 30
depends_on = ["db"]
"""


class TestProcessOptions:
	def test_maps_every_process_key(self, tmp_path: Path) -> None:
		path = write_config(tmp_path, FULL_PROCESS)

		options = load_config(path)["api"]

		assert options == StartOptions(
			cmd="python app.py",
			name="api",
			restart=True,
			group="staff",
			env_file=".env",
			cwd="/srv/app",
			startup_timeout_seconds=30,
			depends_on=["db"],
		)

	def test_applies_the_documented_defaults(self, tmp_path: Path) -> None:
		path = write_config(tmp_path, '[processes.api]\ncmd = "true"\n')

		options = load_config(path)["api"]

		assert options == StartOptions(cmd="true", name="api")

	def test_maps_a_clustered_process(self, tmp_path: Path) -> None:
		content = """\
[processes.db]
cmd = "sleep 300"

[processes.web]
cmd = "python web.py"
scale = "2-4"

[processes.late]
cmd = "sleep 60"
depends_on = ["db"]
"""
		path = write_config(tmp_path, content)

		specs = load_config(path)

		assert specs["web"] == StartOptions(cmd="python web.py", name="web", scale="2-4")
		assert specs["late"] == StartOptions(cmd="sleep 60", name="late", depends_on=["db"])

	def test_maps_the_root_secrets_file(self, tmp_path: Path) -> None:
		content = 'secrets_file = "secrets.env"\n\n[processes.api]\ncmd = "true"\n'
		path = write_config(tmp_path, content)

		specs = load_config(path)

		assert specs["api"] == StartOptions(cmd="true", name="api", secrets_file="secrets.env")

	def test_reads_a_yaml_stack(self, tmp_path: Path) -> None:
		path = tmp_path / "sentinel.yaml"
		path.write_text('processes:\n  api:\n    cmd: "true"\n')

		assert load_config(path)["api"] == StartOptions(cmd="true", name="api")


class TestTemplate:
	def test_builds_a_host_process(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
		monkeypatch.chdir(tmp_path)
		options = StartOptions(
			cmd="python app.py",
			name="api",
			restart=True,
			group="staff",
			env_file=".env",
			secrets_file="/srv/secrets.env",
			startup_timeout_seconds=30.0,
			depends_on=["db"],
		)

		info = _template(7, "api", "api", 1, options, None)

		assert info.id == 7
		assert info.pid == 0
		assert info.name == "api"
		assert info.cmd == "python app.py"
		assert info.cwd == str(tmp_path.resolve())
		assert info.restart is True
		assert info.started_at == ""
		assert info.stdout_log == ""
		assert info.stderr_log == ""
		assert info.group == "staff"
		assert info.depends_on == ["db"]
		assert info.cluster is None
		assert info.cluster_index is None
		assert info.cluster_min is None
		assert info.cluster_max is None
		assert info.env_file == ".env"
		assert info.secrets_file == "/srv/secrets.env"
		assert info.startup_timeout_seconds == 30.0

	def test_builds_a_clustered_process(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
		monkeypatch.chdir(tmp_path)
		options = StartOptions(cmd="python web.py", name="web", scale="2-4")

		info = _template(9, "web-1", "web", 1, options, ScaleSpec(2, 4))

		assert info.name == "web-1"
		assert info.cluster == "web"
		assert info.cluster_index == 1
		assert info.cluster_min == 2
		assert info.cluster_max == 4


class TestErrorMessages:
	@pytest.mark.parametrize(
		("content", "message"),
		[
			(
				'[processes.api]\nname = "x"\ncmd = "true"\n',
				"'name' is not allowed; the table key already names the process",
			),
			('[processes.api]\ncmd = "true"\nbogus = 1\n', "unknown key 'bogus'"),
			("[processes.api]\nrestart = true\n", "'cmd' is required"),
			('[processes.api]\ncmd = ""\n', "'cmd' cannot be empty"),
			('[processes.api]\ncmd = "   "\n', "'cmd' cannot be empty"),
			("[processes.api]\ncmd = 5\n", "'cmd' must be a string"),
			('[processes.api]\ncmd = "x"\nrestart = "yes"\n', "'restart' must be a boolean"),
			('[processes.api]\ncmd = "x"\ninstances = "2"\n', "'instances' must be an integer"),
			('[processes.api]\ncmd = "x"\nstartup_timeout = "x"\n', "'startup_timeout' must be a number"),
			('[processes.api]\ncmd = "x"\ngroup = 5\n', "'group' must be a string"),
			('[processes.api]\ncmd = "x"\ndepends_on = "db"\n', "'depends_on' must be a list of strings"),
			('[processes.api]\ncmd = "x"\ndepends_on = [""]\n', "'depends_on' must be a list of strings"),
		],
	)
	def test_process_errors_cite_the_file_and_the_process(self, tmp_path: Path, content: str, message: str) -> None:
		path = write_config(tmp_path, content)

		with pytest.raises(ConfigError) as excinfo:
			load_config(path)

		assert str(excinfo.value) == f"{path}: process 'api': {message}"

	def test_unknown_root_key_cites_the_file(self, tmp_path: Path) -> None:
		path = write_config(tmp_path, 'version = 1\n[processes.api]\ncmd = "true"\n')

		with pytest.raises(ConfigError) as excinfo:
			load_config(path)

		assert str(excinfo.value) == f"{path}: unknown root key 'version'"

	def test_a_non_string_secrets_file_cites_the_file(self, tmp_path: Path) -> None:
		path = write_config(tmp_path, 'secrets_file = 5\n[processes.api]\ncmd = "true"\n')

		with pytest.raises(ConfigError) as excinfo:
			load_config(path)

		assert str(excinfo.value) == f"{path}: 'secrets_file' must be a string"

	def test_empty_processes_table_cites_the_file(self, tmp_path: Path) -> None:
		path = write_config(tmp_path, "[processes]\n")

		with pytest.raises(ConfigError) as excinfo:
			load_config(path)

		assert str(excinfo.value) == f"{path}: 'processes' must define at least one process"

	def test_non_table_process_cites_the_file_and_the_process(self, tmp_path: Path) -> None:
		path = write_config(tmp_path, "processes = { bad = 5 }\n")

		with pytest.raises(ConfigError) as excinfo:
			load_config(path)

		assert "process 'bad' must be a table" in str(excinfo.value)

	def test_missing_file_cites_the_path(self, tmp_path: Path) -> None:
		path = tmp_path / "absent.toml"

		with pytest.raises(ConfigError) as excinfo:
			load_config(path)

		assert str(excinfo.value) == f"Configuration file '{path}' does not exist"

	def test_unsupported_suffix_cites_the_suffix(self, tmp_path: Path) -> None:
		path = tmp_path / "sentinel.ini"
		path.write_text("x = 1\n")

		with pytest.raises(ConfigError) as excinfo:
			load_config(path)

		assert str(excinfo.value) == "Unsupported configuration format '.ini'; use .toml, .yaml or .yml"
