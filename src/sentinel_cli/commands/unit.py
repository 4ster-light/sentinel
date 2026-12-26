"""Generate systemd units from recorded processes"""

from typing import Annotated

import typer
from rich.console import Console
from rich.markup import escape

from sentinel_cli.common import console as error_console
from sentinel_cli.common import load_state
from sentinel_core.systemd import render_systemd_group, render_systemd_service

console = Console()
unit_app = typer.Typer(
	name="unit",
	help="Generate delegation units for recorded processes",
	no_args_is_help=True,
)


@unit_app.command("systemd")
def systemd(
	name: Annotated[str | None, typer.Argument(help="Recorded process name")] = None,
	group: Annotated[str | None, typer.Option("--group", "-g", help="Recorded group name")] = None,
) -> None:
	"""Print a systemd user unit and the systemctl handoff steps."""
	if (name is None) == (group is None):
		error_console.print("[red]✗[/] Provide a process name or --group NAME")
		raise typer.Exit(1)

	state = load_state()
	try:
		if group is not None:
			if state.get_group(group) is None:
				error_console.print(f"[red]✗[/] Group '{escape(group)}' not found")
				raise typer.Exit(1)
			output = render_systemd_group(group, state.get_processes_in_group(group))
		else:
			assert name is not None
			info = state.find_process(name)
			if info is None:
				error_console.print(f"[red]✗[/] Process not found: {escape(name)}")
				raise typer.Exit(1)
			output = render_systemd_service(info)
	except ValueError as e:
		error_console.print(f"[red]✗[/] {escape(str(e))}")
		raise typer.Exit(1) from None

	typer.echo(output, nl=False)
