"""Tests for shared formatting helpers"""

from sentinel_core.humanize import format_memory_mb, format_uptime_seconds, uptime_from_started_at


class TestFormatUptimeSeconds:
	def test_seconds_and_boundary(self):
		assert format_uptime_seconds(42) == "42s"
		assert format_uptime_seconds(59) == "59s"
		assert format_uptime_seconds(60) == "1m 0s"

	def test_minutes_and_boundary(self):
		assert format_uptime_seconds(303) == "5m 3s"
		assert format_uptime_seconds(3599) == "59m 59s"
		assert format_uptime_seconds(3600) == "1h 0m"

	def test_hours_and_boundary(self):
		assert format_uptime_seconds(7322) == "2h 2m"
		assert format_uptime_seconds(3660) == "1h 1m"
		assert format_uptime_seconds(86399) == "23h 59m"
		assert format_uptime_seconds(86400) == "1d 0h"

	def test_days(self):
		assert format_uptime_seconds(90061) == "1d 1h"
		assert format_uptime_seconds(90000) == "1d 1h"
		assert format_uptime_seconds(172800) == "2d 0h"


class TestFormatMemoryMb:
	def test_kb_and_boundary(self):
		assert format_memory_mb(0.5) == "512KB"
		assert format_memory_mb(0.99) == "1014KB"
		assert format_memory_mb(1.0) == "1.0MB"

	def test_mb_and_boundary(self):
		assert format_memory_mb(45.26) == "45.3MB"
		assert format_memory_mb(1023.9) == "1023.9MB"
		assert format_memory_mb(1024.0) == "1.00GB"

	def test_gb(self):
		assert format_memory_mb(2048.0) == "2.00GB"
		assert format_memory_mb(2560.0) == "2.50GB"
		assert format_memory_mb(10240.0) == "10.00GB"


class TestUptimeFromStartedAt:
	def test_zero_for_now(self):
		assert uptime_from_started_at("2024-01-01T00:00:00") >= 0.0

	def test_invalid_returns_zero(self):
		assert uptime_from_started_at("not-a-date") == 0.0
