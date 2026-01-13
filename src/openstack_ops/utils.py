import os
import hashlib
from typing import Optional
from rich.console import Console
from rich.panel import Panel

console = Console()

def get_console() -> Console:
    return console

def print_error(message: str):
    console.print(f"[bold red]ERROR:[/bold red] {message}")

def print_info(message: str):
    console.print(f"[bold blue]INFO:[/bold blue] {message}")

def print_success(message: str):
    console.print(f"[bold green]SUCCESS:[/bold green] {message}")

def calculate_checksum(file_path: str, algorithm: str = "md5") -> str:
    hash_obj = hashlib.new(algorithm)
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_obj.update(chunk)
    return hash_obj.hexdigest()

def ensure_directory(path: str):
    if not os.path.exists(path):
        os.makedirs(path)

def get_env_var(name: str, default: Optional[str] = None) -> str:
    val = os.getenv(name, default)
    if val is None:
        raise ValueError(f"EnvVar {name} is not set.")
    return val