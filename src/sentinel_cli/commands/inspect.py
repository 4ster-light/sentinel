"""List, status and logs commands"""

from typing import Annotated

import typer
from rich.console import Console
from rich.markup import escape
from rich.table import Table

from sentinel_cli.common import console as error_console
from sentinel_cli.common import load_state
from sentinel_cli.lazy import _perform_lazy_restart_check
from sentinel_core.humanize import format_memory_mb, format_uptime_seconds, uptime_from_started_at
from sentinel_core.process import (
	get_process_status,
)
from sentinel_core.process.logs import clear_logs, show_logs

console = Console()


def register_inspect(app: typer.Typer) -> None:
	"""Register the inspect commands."""

	@app.command(name="list")
	def list_cmd() -> None:
		"""List all managed processes"""
		state = load_state()
		_perform_lazy_restart_check(state)
		processes = state.list_processes()

		if not processes:
			console.print("[dim]No processes running[/]")
			return

		table = Table(show_header=True, header_style="bold")
		table.add_column("ID", style="cyan", justify="right")
		table.add_column("NAME", style="bold", max_width=24, overflow="ellipsis")
		table.add_column("PID", justify="right")
		table.add_column("STATUS")
		table.add_column("CPU", justify="right")
		table.add_column("MEM", justify="right")
		table.add_column("UPTIME", justify="right")
		table.add_column("RESTART")
		table.add_column("USER", max_width=16, overflow="ellipsis")
		table.add_column("GROUP", style="magenta", max_width=16, overflow="ellipsis")
		table.add_column("COMMAND", max_width=40, overflow="ellipsis")

		for info in processes:
			status = get_process_status(info)
			status_str = "[green]running[/]" if status.running else f"[red]{status.status}[/]"
			restart_str = "[green]✓[/]" if info.restart else "[dim]-[/]"
			user_str = escape(info.user) if info.user else "[dim]-[/]"
			group_str = escape(info.group) if info.group else "[dim]-[/]"

			table.add_row(
				str(info.id),
				escape(info.name),
				str(info.pid),
				status_str,
				f"{status.cpu_percent:.1f}%",
				format_memory_mb(status.memory_mb),
				format_uptime_seconds(uptime_from_started_at(info.started_at)),
				restart_str,
				user_str,
				group_str,
				escape(info.cmd),
			)

		console.print(table)

	@app.command()
	def status(
		id_or_name: Annotated[str, typer.Argument(help="Process ID or name")],
	) -> None:
		"""Show detailed status of a process"""
		state = load_state()
		_perform_lazy_restart_check(state)

		info = state.find_process(id_or_name)

		if not info:
			error_console.print(f"[red]✗[/] Process not found: {escape(id_or_name)}")
			raise typer.Exit(1)

		proc_status = get_process_status(info)

		console.print(f"\n[bold]{escape(info.name)}[/] (id: {info.id})")
		console.print(f"  PID:       {info.pid}")
		console.print(f"  Status:    {'[green]running[/]' if proc_status.running else f'[red]{proc_status.status}[/]'}")
		console.print(f"  CPU:       {proc_status.cpu_percent:.1f}%")
		console.print(f"  Memory:    {format_memory_mb(proc_status.memory_mb)}")
		console.print(f"  Uptime:    {format_uptime_seconds(uptime_from_started_at(info.started_at))}")
		console.print(f"  Restart:   {'yes' if info.restart else 'no'}")
		console.print(f"  User:      {escape(info.user) if info.user else 'default'}")
		console.print(f"  Group:     {escape(info.group) if info.group else 'none'}")
		console.print(f"  Depends:   {escape(', '.join(info.depends_on)) if info.depends_on else 'none'}")
		docker_label = f"{escape(info.docker.image)} ({info.docker.engine})" if info.docker is not None else "none"
		console.print(f"  Docker:    {docker_label}")
		console.print(f"  CWD:       {escape(info.cwd)}")
		console.print(f"  Command:   {escape(info.cmd)}")
		console.print(f"  Stdout:    {escape(info.stdout_log)}")
		console.print(f"  Stderr:    {escape(info.stderr_log)}")

	@app.command()
	def logs(
		id_or_name: Annotated[str, typer.Argument(help="Process ID or name")],
		lines: Annotated[int, typer.Option("--lines", "-n", help="Number of lines to show", min=0)] = 50,
		follow: Annotated[bool, typer.Option("--follow", "-f", help="Follow log output")] = False,
		stream: Annotated[
			str,
			typer.Option("--stream", "-s", help="Stream to show: stdout, stderr, or both"),
		] = "both",
		clear: Annotated[bool, typer.Option("--clear", "-c", help="Clear logs")] = False,
	) -> None:
		"""View process logs"""
		state = load_state()

		info = state.find_process(id_or_name)

		if not info:
			error_console.print(f"[red]✗[/] Process not found: {escape(id_or_name)}")
			raise typer.Exit(1)

		if clear:
			clear_logs(info.stdout_log, info.stderr_log)
			console.print(f"[green]✓[/] Cleared logs for [bold]{escape(info.name)}[/]")
			return

		try:
			show_logs(info.stdout_log, info.stderr_log, lines=lines, follow=follow, stream=stream)
		except ValueError as e:
			error_console.print(str(e), markup=False)
			raise typer.Exit(1) from None
