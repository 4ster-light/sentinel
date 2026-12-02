"""CLI interface for Sentinel"""

import typer

from sentinel_cli.commands.cluster import cluster_app
from sentinel_cli.commands.daemon import daemon_app
from sentinel_cli.commands.dashboard import dashboard as dashboard_command
from sentinel_cli.commands.group import group_app
from sentinel_cli.commands.metrics import metrics_app
from sentinel_cli.commands.port import port_app
from sentinel_cli.commands.remote import remote_app
from sentinel_cli.commands.startup import startup_app
from sentinel_cli.commands.up import up as up_command
from sentinel_cli.main import register_main_commands

app = typer.Typer(
	name="sentinel",
	help="A lightweight, language-agnostic, process orchestrator with advanced features for developers and DevOps",
	no_args_is_help=True,
)

register_main_commands(app)
app.command(name="dashboard")(dashboard_command)
app.command(name="up")(up_command)
app.add_typer(port_app, name="port")
app.add_typer(cluster_app, name="cluster")
app.add_typer(group_app, name="group")
app.add_typer(daemon_app, name="daemon")
app.add_typer(startup_app, name="startup")
app.add_typer(metrics_app, name="metrics")
app.add_typer(remote_app, name="remote")

__all__ = ["app"]
