import typer
from typing import Optional
from rich.console import Console
from openstack_ops import images, projects, network

app = typer.Typer(help="OpenStack Management Toolkit", no_args_is_help=True)

app.add_typer(images.app, name="image", help="Manage OpenStack Images")
app.add_typer(projects.app, name="project", help="Manage Projects and Tenants")
app.add_typer(network.app, name="network", help="Manage Networks")

@app.callback()
def main():
    """
    OpenStack Management Toolkit, developed by Furkan Demir.
    """
    pass

if __name__ == "__main__":
    app()
