"""The run command"""

import shlex
from typing import Annotated

import typer
from rich.console import Console
from rich.markup import escape

from sentinel_cli.commands.daemon import is_daemon_running
from sentinel_cli.common import console as error_console
from sentinel_cli.common import load_state
from sentinel_core.config.options import StartOptions
from sentinel_core.orchestration.cluster import ScaleSpec, instance_name
from sentinel_core.process import (
	running_dependency_problems,
	start_process,
)
from sentinel_core.state import ProcessInfo

console = Console()


def register_run(app: typer.Typer) -> None:
	"""Register the run commands."""

	@app.command()
	def run(
		command: Annotated[list[str], typer.Argument(help="Command to run")],
		shell: Annotated[
			bool,
			typer.Option("--shell", help="Read a single command argument as a shell command line"),
		] = False,
		literal: Annotated[
			bool,
			typer.Option("--literal", help="Read a single command argument as an executable path"),
		] = False,
		name: Annotated[str | None, typer.Option("--name", "-n", help="Process name")] = None,
		restart: Annotated[
			bool, typer.Option("--restart", "-r", help="Restart on exit while the monitor runs")
		] = False,
		group: Annotated[str | None, typer.Option("--group", "-g", help="Process group")] = None,
		env_file: Annotated[str | None, typer.Option("--env-file", "-e", help="Path to .env file")] = None,
		cwd: Annotated[str | None, typer.Option("--cwd", help="Working directory for the process")] = None,
		startup_timeout: Annotated[
			float | None,
			typer.Option(
				"--startup-timeout",
				"-S",
				help="Wait up to this many seconds; fail if the process exits before then",
			),
		] = None,
		instances: Annotated[
			int,
			typer.Option("--instances", "-c", help="Number of instances to start"),
		] = 1,
		scale: Annotated[
			str | None,
			typer.Option("--scale", help="Instance range: N or MIN-MAX (for example 2-4)"),
		] = None,
		depends_on: Annotated[
			list[str] | None,
			typer.Option("--depends-on", "-d", help="Start only after this process is running (repeatable)"),
		] = None,
	) -> None:
		"""Start a background process"""
		state = load_state()
		if shell and literal:
			error_console.print("[red]✗[/] --shell and --literal are mutually exclusive")
			raise typer.Exit(1)
		if shell and len(command) != 1:
			error_console.print("[red]✗[/] --shell requires one command string")
			raise typer.Exit(1)
		if not command[0].strip():
			error_console.print("[red]✗[/] Command cannot be empty")
			raise typer.Exit(1)
		# One argument is a shell command line unless --literal marks it as an
		# executable path; several arguments are joined without shell syntax.
		shell_line = not literal and (shell or len(command) == 1)
		cmd = command[0] if shell_line else shlex.join(command)
		try:
			command_name = shlex.split(command[0])[0] if shell_line else command[0]
		except ValueError, IndexError:
			error_console.print("[red]✗[/] Command must contain a valid executable name")
			raise typer.Exit(1) from None

		options = StartOptions(
			cmd=cmd,
			name=name,
			restart=restart,
			group=group,
			env_file=env_file,
			cwd=cwd,
			startup_timeout_seconds=startup_timeout,
			instances=instances,
			scale=scale,
			depends_on=depends_on or [],
		)

		try:
			options.validate()
		except ValueError as e:
			error_console.print(f"[red]✗[/] {escape(str(e))}")
			raise typer.Exit(1) from None

		base_name = name or command_name.split("/")[-1]
		started_infos: list[ProcessInfo] = []
		scale_spec = options.scale_spec
		if scale_spec is None and options.instances > 1:
			scale_spec = ScaleSpec(options.instances, options.instances)
		cluster_mode = scale_spec is not None
		instance_count = scale_spec.min_instances if scale_spec is not None else 1
		dependency_problems = running_dependency_problems(state, options.depends_on)
		if dependency_problems:
			for problem in dependency_problems:
				error_console.print(f"[red]✗[/] {escape(problem)}")
			raise typer.Exit(1)

		try:
			for index in range(1, instance_count + 1):
				instance_label = instance_name(base_name, index) if cluster_mode else base_name
				info = start_process(
					state,
					cmd,
					name=instance_label,
					restart=options.restart,
					group=options.group,
					env_file=options.env_file,
					cwd=options.cwd,
					startup_timeout_seconds=options.startup_timeout_seconds,
					depends_on=options.depends_on,
					cluster=base_name if cluster_mode else None,
					cluster_index=index if cluster_mode else None,
					cluster_min=scale_spec.min_instances if scale_spec else None,
					cluster_max=scale_spec.max_instances if scale_spec else None,
				)
				started_infos.append(info)
				group_label = f" in group [bold]{escape(group)}[/]" if group else ""
				console.print(
					f"[green]✓[/] Started [bold]{escape(info.name)}[/] (id: {info.id}, pid: {info.pid}){group_label}"
				)

			if restart and not is_daemon_running():
				console.print(
					"[yellow]⚠[/] Restart flag set but the monitor is not running. "
					"Run 'sentinel daemon start' for restart-on-exit."
				)

			if cluster_mode:
				console.print(f"[green]✓[/] Started {len(started_infos)} instance(s) of [bold]{escape(base_name)}[/]")
		except ValueError as e:
			error_console.print(f"[red]✗[/] {escape(str(e))}")
			raise typer.Exit(1) from None
