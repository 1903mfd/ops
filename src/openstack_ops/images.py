import typer
import requests
import os
from typing import Dict, List
from openstack import connect
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, DownloadColumn, TransferSpeedColumn
from openstack_ops.utils import get_console, print_error, print_info, print_success, calculate_checksum, ensure_directory

app = typer.Typer()
console = get_console()

IMAGES = {
    "cirros": {
        "url": "http://download.cirros-cloud.net/0.6.2/cirros-0.6.2-x86_64-disk.img",
        "name": "CirrOS 0.6.2",
        "format": "qcow2",
        "checksum": "c8fc1a8f906d203798af95cb2c300c3c", # md5 for 0.6.2
        "checksum_algo": "md5"
    },
    "ubuntu22": {
        "url": "https://cloud-images.ubuntu.com/jammy/current/jammy-server-cloudimg-amd64.img",
        "name": "Ubuntu 22.04 LTS",
        "format": "qcow2",
        "checksum": None,
        "checksum_algo": None
    },
    "centos9": {
        "url": "https://cloud.centos.org/centos/9-stream/x86_64/images/CentOS-Stream-GenericCloud-9-latest.x86_64.qcow2",
        "name": "CentOS Stream 9",
        "format": "qcow2",
        "checksum": None,
        "checksum_algo": None
    }
}

CACHE_DIR = os.path.expanduser("~/.openstack_ops/images")

def download_file(url: str, dest_path: str):
    response = requests.get(url, stream=True)
    total_size = int(response.headers.get("content-length", 0))
    block_size = 1024
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        DownloadColumn(),
        TransferSpeedColumn(),
        console=console
    ) as progress:
        task = progress.add_task(f"Downloading {os.path.basename(dest_path)}", total=total_size)
        with open(dest_path, "wb") as file:
            for data in response.iter_content(block_size):
                file.write(data)
                progress.update(task, advance=len(data))

@app.command("list-available")
def list_available_images():
    """List images available for download/import."""
    from rich.table import Table
    table = Table(title="Available Images")
    table.add_column("Key", style="cyan")
    table.add_column("Name", style="magenta")
    table.add_column("Format", style="green")
    table.add_column("URL")
    
    for key, data in IMAGES.items():
        table.add_row(key, data["name"], data["format"], data["url"])
    
    console.print(table)

@app.command("import")
def import_image(image_keys: List[str] = typer.Argument(..., help="List of image keys to import (e.g. cirros ubuntu22). Use 'all' for all."),cloud: str = typer.Option("openstack", help="Cloud name in clouds.yaml")):
    """Download and import images into Glance."""
    conn = connect(cloud=cloud)
    
    ensure_directory(CACHE_DIR)
    
    keys_to_process = list(IMAGES.keys()) if "all" in image_keys else image_keys
    
    for key in keys_to_process:
        if key not in IMAGES:
            print_error(f"Image key '{key}' not found.")
            continue
            
        img_data = IMAGES[key]
        filename = os.path.basename(img_data["url"])
        local_path = os.path.join(CACHE_DIR, filename)
        
        # Download
        if not os.path.exists(local_path):
            print_info(f"Downloading {img_data['name']}...")
            try:
                download_file(img_data["url"], local_path)
            except Exception as e:
                print_error(f"Failed to download {key}: {e}")
                continue
        else:
            print_info(f"File {filename} already exists in cache.")
            
        if img_data["checksum"]:
            print_info("Verifying checksum...")
            curr_sum = calculate_checksum(local_path, img_data["checksum_algo"])
            if curr_sum != img_data["checksum"]:
                print_error(f"Checksum mismatch for {key}! Expected {img_data['checksum']}, got {curr_sum}. Deleting corrupt file.")
                os.remove(local_path)
                continue
            else:
                print_success("Checksum verified.")
        
        print_info(f"Uploading {img_data['name']} to Glance...")
        try:
            image = conn.image.create_image(
                name=img_data["name"],
                filename=local_path,
                disk_format=img_data["format"],
                container_format="bare",
                is_public=True,
                wait=True
            )
            print_success(f"Image uploaded successfully: {image.id}")
        except Exception as e:
            print_error(f"Failed to upload image: {e}")

if __name__ == "__main__":
    app()