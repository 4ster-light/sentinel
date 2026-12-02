"""Main process commands."""

import typer

from sentinel_cli.commands import clean, control, inspect, run


def register_main_commands(app: typer.Typer) -> None:
	"""Register all main commands with the app"""
	run.register_run(app)
	control.register_control(app)
	inspect.register_inspect(app)
	clean.register_clean(app)
