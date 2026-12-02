"""The clean command"""

import typer
from rich.console import Console
from rich.markup import escape

from sentinel_cli.common import load_state
from sentinel_core.process import (
	cleanup_dead_processes,
)

console = Console()


def register_clean(app: typer.Typer) -> None:
	"""Register the clean commands."""

	@app.command()
	def clean() -> None:
		"""Remove dead processes from state"""
		state = load_state()
		removed = cleanup_dead_processes(state)

		if removed:
			for info in removed:
				console.print(f"[yellow]✓[/] Removed dead process [bold]{escape(info.name)}[/] (id: {info.id})")
		else:
			console.print("[dim]No dead processes found[/]")
