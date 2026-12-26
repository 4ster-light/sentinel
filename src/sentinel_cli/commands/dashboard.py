"""Read-only live Rich dashboard command"""

import sys
import time
from datetime import datetime
from typing import Annotated

import typer
from rich import box
from rich.console import Console, Group
from rich.live import Live
from rich.markup import escape
from rich.table import Table

from sentinel_cli.common import load_state
from sentinel_core.humanize import format_memory_mb, format_uptime_seconds, uptime_from_started_at
from sentinel_core.process import get_process_status
from sentinel_core.state import State

console = Console()


def build_dashboard(state: State) -> Group:
	"""Build the read-only process and group tables for one dashboard refresh."""
	processes = Table(title="Processes", show_header=True, header_style="bold", box=box.SIMPLE_HEAD)
	processes.add_column("ID", style="cyan", justify="right")
	processes.add_column("NAME", style="bold", min_width=8, max_width=24, overflow="ellipsis")
	processes.add_column("PID", justify="right")
	processes.add_column("STATUS")
	processes.add_column("CPU", justify="right")
	processes.add_column("MEM", justify="right")
	processes.add_column("UPTIME", justify="right")
	processes.add_column("RESTART")
	processes.add_column("GROUP", style="magenta", max_width=16, overflow="ellipsis")
	processes.add_column("COMMAND", min_width=8, max_width=40, overflow="ellipsis")

	for info in state.list_processes():
		status = get_process_status(info)
		status_str = "[green]running[/]" if status.running else f"[red]{status.status}[/]"
		restart_str = "[green]✓[/]" if info.restart else "[dim]-[/]"
		group_str = escape(info.group) if info.group else "[dim]-[/]"
		processes.add_row(
			str(info.id),
			escape(info.name),
			str(info.pid),
			status_str,
			f"{status.cpu_percent:.1f}%",
			format_memory_mb(status.memory_mb),
			format_uptime_seconds(uptime_from_started_at(info.started_at)),
			restart_str,
			group_str,
			escape(info.cmd),
		)

	groups = Table(title="Groups", show_header=True, header_style="bold", box=box.SIMPLE_HEAD)
	groups.add_column("GROUP", style="bold")
	groups.add_column("PROCESSES", justify="right")
	groups.add_column("ENV VARS", justify="right")
	groups.add_column("CREATED")

	for group in state.list_groups():
		groups.add_row(
			escape(group.name),
			str(len(state.get_processes_in_group(group.name))),
			str(len(group.env)),
			group.created_at,
		)

	header = f"Sentinel dashboard - {datetime.now().isoformat(timespec='seconds')}"
	return Group(header, processes, groups)


def dashboard(
	refresh: Annotated[float, typer.Option("--refresh", help="Seconds between refreshes")] = 2.0,
	once: Annotated[bool, typer.Option("--once", help="Print one snapshot and exit")] = False,
) -> None:
	"""Show a read-only live table of processes and groups"""
	if refresh <= 0:
		console.print("[red]✗[/] --refresh must be greater than 0")
		raise typer.Exit(1)

	state = load_state()
	if once or not sys.stdout.isatty():
		console.print(build_dashboard(state))
		return

	try:
		with Live(build_dashboard(state), console=console, refresh_per_second=1 / refresh) as live:
			while True:
				time.sleep(refresh)
				live.update(build_dashboard(load_state()))
	except KeyboardInterrupt:
		console.print("[dim]Stopped dashboard[/]")
