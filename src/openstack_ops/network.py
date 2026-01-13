import typer
from openstack import connect
from openstack_ops.utils import get_console, print_error, print_info, print_success

app = typer.Typer()
console = get_console()

@app.command("init-external")
def init_external(
    name: str = typer.Option("public", help="Name of the external network"),
    cidr: str = typer.Option("192.168.0.0/24", help="CIDR for the external network"),
    gateway: str = typer.Option("192.168.0.1", help="Gateway IP"),
    pool_start: str = typer.Option("192.168.0.100", help="Allocation pool start"),
    pool_end: str = typer.Option("192.168.0.200", help="Allocation pool end"),
    cloud: str = typer.Option("openstack", help="Cloud name")
):
    """Initialize the provider/external network."""
    conn = connect(cloud=cloud)
    
    if conn.network.find_network(name):
        print_error(f"Network {name} already exists.")
        return

    print_info(f"Creating external network {name}...")
    try:
        network = conn.network.create_network(
            name=name,
            is_router_external=True,
            provider_network_type="flat",
            provider_physical_network="physnet1"
        )
        
        subnet = conn.network.create_subnet(
            name=f"{name}_subnet",
            network_id=network.id,
            cidr=cidr,
            gateway_ip=gateway,
            enable_dhcp=False,
            allocation_pools=[{"start": pool_start, "end": pool_end}],
            ip_version=4
        )
        print_success(f"External network setup complete. ID: {network.id}")
        
    except Exception as e:
        print_error(f"Failed to setup external network: {e}")

@app.command("list")
def list_networks(cloud: str = typer.Option("openstack")):
    """List all networks."""
    conn = connect(cloud=cloud)
    for net in conn.network.networks():
        console.print(f"[bold]{net.name}[/bold] (ID: {net.id}) - External: {net.is_router_external}")

if __name__ == "__main__":
    app()