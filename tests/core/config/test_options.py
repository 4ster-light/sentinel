"""Tests for StartOptions validation"""

import pytest

from sentinel_core.config.options import StartOptions
from sentinel_core.models.naming import ScaleSpec


class TestStartOptionsValidation:
	def test_valid_defaults_and_fractional_timeout(self):
		StartOptions(cmd="sleep 10").validate()
		StartOptions(cmd="sleep 10", startup_timeout_seconds=0.5).validate()

	def test_invalid_startup_timeout(self):
		options = StartOptions(cmd="sleep 10", startup_timeout_seconds=0)
		with pytest.raises(ValueError, match=r"^--startup-timeout must be greater than 0$"):
			options.validate()

	def test_invalid_instances(self):
		options = StartOptions(cmd="sleep 10", instances=0)
		with pytest.raises(ValueError, match=r"^--instances must be at least 1$"):
			options.validate()

	def test_scale_cannot_be_combined_with_instances(self):
		options = StartOptions(cmd="sleep 10", instances=2, scale="2-4")
		with pytest.raises(ValueError, match=r"^--scale cannot be combined with --instances$"):
			options.validate()

	def test_scale_cannot_be_combined_with_depends_on(self):
		options = StartOptions(cmd="sleep 10", scale="2-4", depends_on=["db"])
		with pytest.raises(ValueError, match=r"^--scale cannot be combined with --depends-on$"):
			options.validate()

	def test_depends_on_rejects_blank_names(self):
		options = StartOptions(cmd="sleep 10", depends_on=["  "])
		with pytest.raises(ValueError, match=r"^--depends-on requires a process name$"):
			options.validate()

	def test_depends_on_cannot_name_the_process_itself(self):
		options = StartOptions(cmd="sleep 10", name="api", depends_on=["api"])
		with pytest.raises(ValueError, match=r"^--depends-on cannot name the process itself$"):
			options.validate()

	def test_depends_on_cannot_be_combined_with_instances(self):
		options = StartOptions(cmd="sleep 10", instances=2, depends_on=["db"])
		with pytest.raises(ValueError, match=r"^--depends-on cannot be combined with --instances$"):
			options.validate()

	def test_invalid_scale_is_rejected(self):
		options = StartOptions(cmd="sleep 10", scale="4-2")
		with pytest.raises(ValueError, match="scale maximum"):
			options.validate()

	def test_scale_spec_returns_none_without_scale(self):
		assert StartOptions(cmd="sleep 10").scale_spec is None

	def test_scale_spec_parses_a_range(self):
		assert StartOptions(cmd="sleep 10", scale="2-4").scale_spec == ScaleSpec(2, 4)
