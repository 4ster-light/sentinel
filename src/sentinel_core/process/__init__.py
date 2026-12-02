"""Process management."""

from sentinel_core.errors import ProcessIdentityError
from sentinel_core.process.batch import batch_restart_processes, batch_start_processes, batch_stop_processes
from sentinel_core.process.identity import managed_process
from sentinel_core.process.lifecycle import running_dependency_problems, start_process, stop_process
from sentinel_core.process.status import (
	cleanup_dead_processes,
	get_process_status,
	restart_from_info,
	restart_process,
)

__all__ = [
	"ProcessIdentityError",
	"batch_restart_processes",
	"batch_start_processes",
	"batch_stop_processes",
	"cleanup_dead_processes",
	"get_process_status",
	"managed_process",
	"restart_from_info",
	"restart_process",
	"running_dependency_problems",
	"start_process",
	"stop_process",
]
