import typer
import secrets
import string
import ipaddress
from typing import Optional
from openstack import connect
from openstack_ops.utils import get_console, print_error, print_info, print_success, ensure_directory
from rich.table import Table

app = typer.Typer()
console = get_console()

def generate_password(length=12):
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for i in range(length))

def get_next_available_cidr(conn, base_cidr="10.0.0.0/16", prefix_len=24):
    """Simple IPAM to find next available subnet."""
    base_net = ipaddress.ip_network(base_cidr)
    used_cidrs = [ipaddress.ip_network(sub.cidr) for sub in conn.network.subnets()]
    
    for subnet in base_net.subnets(new_prefix=prefix_len):
        if subnet not in used_cidrs:
            return str(subnet)
    return None

@app.command("create")
def create_project(
    name: str = typer.Option(..., help="Project name"),
    user: str = typer.Option(..., help="Admin user for the project"),
    email: str = typer.Option("admin@localhost", help="Email for the user"),
    password: str = typer.Option(None, help="Password. Generated if not provided."),
    cloud: str = typer.Option("openstack", help="Cloud name in clouds.yaml")
):
    """Create a new project, user, and basic network infrastructure."""
    conn = connect(cloud=cloud)
    
    print_info(f"Creating project '{name}'...")
    project = conn.identity.find_project(name)
    if not project:
        project = conn.identity.create_project(name=name, domain_id="default")
        print_success(f"Project created: {project.id}")
    else:
        print_info(f"Project {name} already exists.")

    if not password:
        password = generate_password()
        print_info(f"Generated password for {user}: [bold yellow]{password}[/bold yellow]")
    
    u_obj = conn.identity.find_user(user)
    if not u_obj:
        u_obj = conn.identity.create_user(name=user, password=password, email=email, default_project_id=project.id, domain_id="default")
        print_success(f"User created: {u_obj.id}")
    else:
        print_info(f"User {user} already exists.")
        
    role = conn.identity.find_role("admin") # Or _member_
    if not role:
        role = conn.identity.find_role("_member_")
    
    if role:
        conn.identity.assign_project_role(project=project, user=u_obj, role=role)
        print_success(f"Assigned role {role.name} to {user} on {name}")

    print_info("Setting up networking...")
    
    ext_net = conn.network.find_network("public") or conn.network.find_network(name_or_id="external", allow_external=True)
    
    if not ext_net:
        print_error("External network 'public' not found! Skipping router gateway setup.")

    router_name = f"router_{name}"
    router = conn.network.find_router(router_name, project_id=project.id)
    if not router:
        ext_gateway_info = {"network_id": ext_net.id} if ext_net else None
        router = conn.network.create_router(name=router_name, project_id=project.id, external_gateway_info=ext_gateway_info)
        print_success(f"Router created: {router.name}")
    
    net_name = f"private_{name}"
    network = conn.network.find_network(net_name, project_id=project.id)
    if not network:
        network = conn.network.create_network(name=net_name, project_id=project.id)
        print_success(f"Network created: {network.name}")

    subnet_name = f"subnet_{name}"
    subnet = conn.network.find_subnet(subnet_name, project_id=project.id)
    if not subnet:
        cidr = get_next_available_cidr(conn)
        if not cidr:
            print_error("No available CIDR found in 10.0.0.0/16!")
            return
        
        subnet = conn.network.create_subnet(
            name=subnet_name,
            network_id=network.id,
            cidr=cidr,
            ip_version=4,
            project_id=project.id,
            dns_nameservers=["8.8.8.8", "8.8.4.4"]
        )
        print_success(f"Subnet {cidr} created.")
        
        conn.network.add_interface_to_router(router.id, subnet_id=subnet.id)
        print_success("Connected subnet to router.")

    sg_name = "default"
    
    output_dir = os.path.expanduser(f"~/.openstack_ops/projects/{name}")
    ensure_directory(output_dir)
    clouds_yaml = f"""
clouds:
  {name}:
    auth:
      auth_url: {conn.config.config['auth']['auth_url']}
      username: {user}
      password: {password}
      project_name: {name}
      user_domain_name: Default
      project_domain_name: Default
    region_name: {conn.config.region_name}
    identity_api_version: 3
"""
    with open(os.path.join(output_dir, "clouds.yaml"), "w") as f:
        f.write(clouds_yaml)
    
    print_success(f"Project setup complete. Credentials saved to {output_dir}/clouds.yaml")

@app.command("delete")
def delete_project(name: str = typer.Argument(..., help="Project to delete"), cloud: str = typer.Option("openstack")):
    """Delete a project and its resources (Recursive cleanup)."""
    conn = connect(cloud=cloud)
    project = conn.identity.find_project(name)
    if not project:
        print_error(f"Project {name} not found.")
        return
        
    print_info(f"Cleaning up resources for project {name}...")
    
    for router in conn.network.routers(project_id=project.id):
        print_info(f"Deleting router {router.name}")
        ports = conn.network.ports(device_id=router.id)
        for port in ports:
             conn.network.remove_interface_from_router(router.id, port_id=port.id)
        conn.network.delete_router(router)
        
    for net in conn.network.networks(project_id=project.id):
        print_info(f"Deleting network {net.name}")
        conn.network.delete_network(net)
        
    conn.identity.delete_project(project)
    print_success(f"Project {name} deleted.")

if __name__ == "__main__":
    app()