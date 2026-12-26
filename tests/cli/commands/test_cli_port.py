"""Tests for CLI port commands"""

import pytest
from typer.testing import CliRunner

from sentinel_cli import app

pytestmark = pytest.mark.usefixtures("require_sockets")

runner = CliRunner()


class TestPortCommands:
	"""Tests for port management commands"""

	def test_port_allocate_auto(self):
		"""Test allocating a port automatically"""
		result = runner.invoke(app, ["port", "allocate"])
		assert result.exit_code == 0
		assert "Allocated" in result.stdout

	def test_port_allocate_specific(self):
		"""Test allocating a specific port"""
		result = runner.invoke(app, ["port", "allocate", "19999"])
		# Port may not be available, so we just check the function runs
		assert "Allocated" in result.stdout or "Failed" in result.stdout

	def test_port_allocate_specific_with_flag(self):
		"""Test allocating a specific port with --port"""
		result = runner.invoke(app, ["port", "allocate", "--port", "19998"])
		assert "Allocated" in result.stdout or "Failed" in result.stdout

	def test_port_allocate_rejects_duplicate_port_inputs(self):
		"""Test that positional port and --port cannot be used together"""
		result = runner.invoke(app, ["port", "allocate", "19997", "--port", "19996"])
		assert result.exit_code != 0
		assert "either positional port or --port" in result.stderr

	def test_port_allocate_with_name(self):
		"""Test allocating a port with name"""
		result = runner.invoke(app, ["port", "allocate", "--name", "myport"])
		assert result.exit_code == 0
		assert "myport" in result.stdout or "Allocated" in result.stdout

	def test_port_list_empty(self):
		"""Test listing ports when none allocated"""
		result = runner.invoke(app, ["port", "list"])
		assert result.exit_code == 0

	def test_port_free(self):
		"""Test freeing a port"""
		# First allocate
		allocate_result = runner.invoke(app, ["port", "allocate", "15001"])
		if allocate_result.exit_code == 0:
			# Then free it
			free_result = runner.invoke(app, ["port", "free", "15001"])
			assert free_result.exit_code == 0

	def test_port_allocate_failure_when_already_allocated(self):
		first = runner.invoke(app, ["port", "allocate", "15002", "--name", "web"])
		assert first.exit_code == 0
		second = runner.invoke(app, ["port", "allocate", "15002", "--name", "other"])
		assert second.exit_code == 1
		assert "Failed to allocate port" in second.stderr

	def test_port_free_not_found(self):
		result = runner.invoke(app, ["port", "free", "15999"])
		assert result.exit_code == 1
		assert "not found" in result.stderr

	def test_port_list_with_allocations_and_filter(self):
		assert runner.invoke(app, ["port", "allocate", "15003", "--name", "api"]).exit_code == 0
		assert runner.invoke(app, ["port", "allocate", "15004", "--name", "web"]).exit_code == 0

		all_result = runner.invoke(app, ["port", "list"])
		assert all_result.exit_code == 0
		assert "15003" in all_result.stdout
		assert "15004" in all_result.stdout
		assert "api" in all_result.stdout
		assert "web" in all_result.stdout

		filtered = runner.invoke(app, ["port", "list", "--name", "api"])
		assert filtered.exit_code == 0
		assert "15003" in filtered.stdout
		assert "15004" not in filtered.stdout
