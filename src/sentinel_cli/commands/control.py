"""Stop, restart and batch control commands"""

from typing import Annotated

import typer
from rich.console import Console
from rich.markup import escape

from sentinel_cli.common import console as error_console
from sentinel_cli.common import load_state
from sentinel_core.dependencies import DependencyError
from sentinel_core.process import (
	batch_restart_processes,
	batch_start_processes,
	batch_stop_processes,
	restart_process,
	stop_process,
)

console = Console()


def register_control(app: typer.Typer) -> None:
	"""Register the control commands."""

	@app.command()
	def stop(
		id_or_name: Annotated[str, typer.Argument(help="Process ID or name")],
		force: Annotated[bool, typer.Option("--force", "-f", help="Force kill with SIGKILL")] = False,
	) -> None:
		"""Stop a running process"""
		state = load_state()

		try:
			info = stop_process(state, id_or_name, force=force)
			console.print(f"[green]✓[/] Stopped [bold]{escape(info.name)}[/] (id: {info.id})")
		except ValueError as e:
			error_console.print(f"[red]✗[/] {escape(str(e))}")
			raise typer.Exit(1) from None

	@app.command()
	def restart(
		id_or_name: Annotated[str, typer.Argument(help="Process ID or name")],
	) -> None:
		"""Restart a process"""
		state = load_state()

		try:
			info = restart_process(state, id_or_name)
			console.print(f"[green]✓[/] Restarted [bold]{escape(info.name)}[/] (id: {info.id}, pid: {info.pid})")
		except ValueError as e:
			error_console.print(f"[red]✗[/] {escape(str(e))}")
			raise typer.Exit(1) from None

	@app.command()
	def stopall(
		force: Annotated[bool, typer.Option("--force", "-f", help="Force kill all")] = False,
	) -> None:
		"""Stop all managed processes"""
		state = load_state()
		processes = state.list_processes()

		if not processes:
			console.print("[dim]No processes to stop[/]")
			return

		try:
			successful, failed = batch_stop_processes(state, processes, force=force)
		except DependencyError as error:
			error_console.print(f"[red]✗[/] {escape(str(error))}")
			raise typer.Exit(1) from None

		for info in successful:
			console.print(f"[green]✓[/] Stopped [bold]{escape(info.name)}[/]")

		for info, error in failed:
			error_console.print(f"[red]✗[/] Failed to stop {escape(info.name)}: {escape(error)}")

		if successful:
			console.print(f"\n[green]Stopped {len(successful)} process(es)[/]", end="")
			if failed:
				console.print(f", [red]failed {len(failed)} process(es)[/]")
			else:
				console.print()
		if failed:
			raise typer.Exit(1)

	@app.command()
	def startall() -> None:
		"""Start all managed processes"""
		state = load_state()
		processes = state.list_processes()

		if not processes:
			console.print("[dim]No processes to start[/]")
			return

		try:
			successful, failed = batch_start_processes(state, processes)
		except DependencyError as error:
			error_console.print(f"[red]✗[/] {escape(str(error))}")
			raise typer.Exit(1) from None

		for info in successful:
			console.print(f"[green]✓[/] Started [bold]{escape(info.name)}[/] (pid: {info.pid})")

		for info, error in failed:
			error_console.print(f"[red]✗[/] Failed to start {escape(info.name)}: {escape(error)}")

		if successful:
			console.print(f"\n[green]Started {len(successful)} process(es)[/]", end="")
			if failed:
				console.print(f", [red]failed {len(failed)} process(es)[/]")
			else:
				console.print()
		if failed:
			raise typer.Exit(1)

	@app.command()
	def restartall() -> None:
		"""Restart all managed processes"""
		state = load_state()
		processes = state.list_processes()

		if not processes:
			console.print("[dim]No processes to restart[/]")
			return

		try:
			successful, failed = batch_restart_processes(state, processes)
		except DependencyError as error:
			error_console.print(f"[red]✗[/] {escape(str(error))}")
			raise typer.Exit(1) from None

		for info in successful:
			console.print(f"[green]✓[/] Restarted [bold]{escape(info.name)}[/] (pid: {info.pid})")

		for info, error in failed:
			error_console.print(f"[red]✗[/] Failed to restart {escape(info.name)}: {escape(error)}")

		if successful:
			console.print(f"\n[green]Restarted {len(successful)} process(es)[/]", end="")
			if failed:
				console.print(f", [red]failed {len(failed)} process(es)[/]")
			else:
				console.print()
		if failed:
			raise typer.Exit(1)
