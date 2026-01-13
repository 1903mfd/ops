import typer
import time
import os
from openstack_ops.utils import get_console, print_error

app = typer.Typer()
console = get_console()

LOG_DIRS = {
    "nova": "/var/log/nova",
    "neutron": "/var/log/neutron",
    "keystone": "/var/log/keystone",
    "glance": "/var/log/glance",
    "cinder": "/var/log/cinder"
}

def follow(file):
    file.seek(0, 2)
    while True:
        line = file.readline()
        if not line:
            time.sleep(0.1)
            continue
        yield line

@app.command("tail")
def tail_logs(component: str):
    """Tail logs for a specific component (nova, neutron, etc)."""
    if component not in LOG_DIRS:
        print_error(f"Unknown component: {component}")
        return

    log_dir = LOG_DIRS[component]
    if not os.path.exists(log_dir):
        print_error(f"Log directory {log_dir} does not exist. Are you running on the controller?")
        return
        
    log_file_path = os.path.join(log_dir, f"{component}-api.log")
    
    print_error("This feature requires running on the Linux host with read access to /var/log.")