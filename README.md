# Openstack Management Toolkit [![WTFPL](http://www.wtfpl.net/wp-content/uploads/2012/12/wtfpl-badge-4.png)](http://www.wtfpl.net/)


Designed and tested for [OpenStack 2025.2 Flamingo](https://releases.openstack.org/flamingo/index.html).

- **Modern CLI**: Built with `typer` and `rich` for a beautiful, user-friendly terminal interface.
- **Image Management**: Download, verify, and import cloud images (Cirros, Ubuntu, CentOS Stream) into Glance.
- **Project Provisioning**: idempotent creation of Projects, Users, Roles, and Tenant Networks.
- **Network Setup**: Easy initialization of provider/external networks.
- **Security**: auto-generated high-entropy passwords and `clouds.yaml` configuration.

## Installation

```bash
git clone https://github.com/1903mfd/ops.git
cd ops
pip install -e .
```

## Usage

```bash
# List available default images
ops image list-available

# Import specific images
ops image import cirros ubuntu22

# Import all defaults
ops image import --all

# Create a new tenant with user and network
ops project create --name demo --user demo_admin --email demo@example.com

# Initialize external network
ops network init-external --cidr 192.168.100.0/24 --pool-start 192.168.100.50 --pool-end 192.168.100.150
```

Ensure you have access to the cloud, typically by sourcing an admin RC file or having `clouds.yaml` in `~/.config/openstack/`.