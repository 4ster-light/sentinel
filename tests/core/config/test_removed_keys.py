"""Removed configuration keys fail with a clear message"""

from pathlib import Path

import pytest

from sentinel_core.config import ConfigError, load_config
from sentinel_core.config.file import REMOVED_PROCESS_KEYS


@pytest.mark.parametrize("key", sorted(REMOVED_PROCESS_KEYS))
def test_removed_process_key_explains_its_replacement(tmp_path: Path, key: str) -> None:
	value = "true" if key == "restart" else "1"
	if key in {"docker", "health_http", "health_tcp", "user", "ionice", "memory"}:
		value = '"x"'
	if key == "docker":
		value = '{ image = "nginx" }'
	if key == "autoscale":
		value = '["cpu:80:40"]'
	path = tmp_path / "sentinel.toml"
	path.write_text(f'[processes.api]\ncmd = "true"\n{key} = {value}\n')

	with pytest.raises(ConfigError, match=r"was removed in 1\.0"):
		load_config(path)
