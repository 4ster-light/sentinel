"""Show the installed Sentinel version"""

from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as metadata_version

import typer

PACKAGE_NAME = "sentinel-pm"


def package_version() -> str:
	"""Return the installed package version, or 'unknown' when metadata is absent."""
	try:
		return metadata_version(PACKAGE_NAME)
	except PackageNotFoundError:
		return "unknown"


def version_callback(show: bool) -> None:
	"""Typer eager callback for --version / -V."""
	if show:
		typer.echo(f"sentinel {package_version()}")
		raise typer.Exit()


def version_command() -> None:
	"""Show the Sentinel version"""
	typer.echo(f"sentinel {package_version()}")
