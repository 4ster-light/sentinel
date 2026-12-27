"""CLI interface for Sentinel"""

from typing import Annotated

import typer

from sentinel_cli.commands.cluster import cluster_app
from sentinel_cli.commands.daemon import daemon_app
from sentinel_cli.commands.dashboard import dashboard as dashboard_command
from sentinel_cli.commands.group import group_app
from sentinel_cli.commands.port import port_app
from sentinel_cli.commands.unit import unit_app
from sentinel_cli.commands.up import up as up_command
from sentinel_cli.commands.version import version_callback, version_command
from sentinel_cli.main import register_main_commands

app = typer.Typer(
	name="sentinel",
	help="A lightweight local process runner for developers and DevOps",
	no_args_is_help=True,
)


@app.callback()
def _root_options(
	version: Annotated[
		bool,
		typer.Option(
			"--version",
			"-V",
			callback=version_callback,
			is_eager=True,
			help="Show the Sentinel version and exit",
		),
	] = False,
) -> None:
	"""Root CLI options."""


register_main_commands(app)
app.command(name="dashboard")(dashboard_command)
app.command(name="dash")(dashboard_command)
app.command(name="up")(up_command)
app.command(name="version")(version_command)
app.add_typer(port_app, name="port")
app.add_typer(cluster_app, name="cluster")
app.add_typer(group_app, name="group")
app.add_typer(daemon_app, name="daemon")
app.add_typer(unit_app, name="unit")

__all__ = ["app"]
