"""Lazy restart checks shared by read-only commands."""

from rich.console import Console
from rich.markup import escape

from sentinel_cli.commands.daemon import is_daemon_running
from sentinel_core.models import ProcessInfo
from sentinel_core.orchestration.restart import check_and_restart_processes
from sentinel_core.state import State

console = Console()


def _perform_lazy_restart_check(state: State) -> None:
	"""Perform a one-time check for dead processes and restart/cleanup as needed."""
	if is_daemon_running():
		return

	def on_restart(old_info: ProcessInfo, new_info: ProcessInfo) -> None:
		console.print(
			f"[yellow]⚠[/] Auto-restarted [bold]{escape(new_info.name)}[/] (old_pid: {old_info.pid}, new_pid: {new_info.pid})"
		)

	def on_cleanup(info: ProcessInfo) -> None:
		console.print(f"[dim]Cleaned up dead process [bold]{escape(info.name)}[/] (id: {info.id})[/]")

	restarted, cleaned_up = check_and_restart_processes(state, on_restart=on_restart, on_cleanup=on_cleanup)

	if restarted or cleaned_up:
		console.print()
