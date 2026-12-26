"""Click command tree for the generated CLI reference."""

import typer

from sentinel_cli import app

cli = typer.main.get_command(app)
