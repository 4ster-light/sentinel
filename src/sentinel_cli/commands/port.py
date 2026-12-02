"""Port management commands"""

from datetime import datetime
from typing import Annotated

import typer
from rich.console import Console
from rich.markup import escape
from rich.table import Table

from sentinel_cli.common import console as error_console
from sentinel_cli.common import load_state

console = Console()
port_app = typer.Typer(
	name="port",
	help="Port management commands",
	no_args_is_help=True,
)


@port_app.command("allocate")
def port_allocate(
	port: Annotated[int | None, typer.Argument(help="Specific port to allocate")] = None,
	port_option: Annotated[
		int | None,
		typer.Option("--port", "-p", help="Specific port to allocate"),
	] = None,
	name: Annotated[str, typer.Option("--name", "-n", help="Name for the allocation")] = "default",
) -> None:
	"""Allocate a port"""
	state = load_state()
	if port is not None and port_option is not None:
		error_console.print("[red]✗[/] Provide either positional port or --port, not both")
		raise typer.Exit(1)

	requested_port = port_option if port_option is not None else port
	allocated = state.allocate_port(name, requested_port)

	if allocated:
		console.print(f"[green]✓[/] Allocated port [bold]{allocated}[/] ({escape(name)})")
	else:
		error_console.print("[red]✗[/] Failed to allocate port")
		raise typer.Exit(1)


@port_app.command("free")
def port_free(
	port: Annotated[int, typer.Argument(help="Port to free")],
) -> None:
	"""Free an allocated port"""
	state = load_state()

	if state.free_port(port):
		console.print(f"[green]✓[/] Freed port [bold]{port}[/]")
	else:
		error_console.print(f"[red]✗[/] Port {port} not found")
		raise typer.Exit(1)


@port_app.command("list")
def port_list(
	name: Annotated[str | None, typer.Option("--name", "-n", help="Filter by name")] = None,
) -> None:
	"""List allocated ports"""
	state = load_state()
	ports = state.list_ports(name)

	if not ports:
		console.print("[dim]No ports allocated[/]")
		return

	table = Table(show_header=True, header_style="bold")
	table.add_column("PORT", style="cyan", justify="right")
	table.add_column("NAME", style="bold")
	table.add_column("ALLOCATED")

	for info in sorted(ports, key=lambda p: p.port):
		allocated = datetime.fromisoformat(info.allocated_at)
		table.add_row(
			str(info.port),
			escape(info.name),
			allocated.strftime("%Y-%m-%d %H:%M"),
		)

	console.print(table)
