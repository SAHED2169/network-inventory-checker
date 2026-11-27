# Network Inventory & Reachability Checker

A small Python command-line tool for IT and network teams. It reads a CSV
inventory of devices (switches, firewalls, servers, printers), validates the
IP addresses, checks which devices accept TCP connections, and summarizes the
inventory by type, location and subnet.

Built with the Python standard library only, so there is nothing to install.

## Features

- CSV inventory loading with validation (IP address, port range, required columns)
- Parallel TCP reachability checks with latency measurement
- Inventory summary by device type, location and /24 subnet
- JSON report export
- Unit tests

## Requirements

- Python 3.8+

## Usage

```bash
# Check which devices are reachable (TCP connect to each device's port)
python inventory.py check devices.csv --timeout 1

# Save the result as JSON
python inventory.py check devices.csv --json report.json

# Summarize the inventory
python inventory.py summary devices.csv
```

### CSV format

```csv
name,ip,type,location,port
core-switch-01,192.168.1.1,switch,Server Room,22
```

The `port` column is optional (default: 22).

## Run the tests

```bash
python -m unittest -v
```

## Project structure

| File | Purpose |
|------|---------|
| `inventory.py` | CLI and core logic |
| `devices.csv` | Sample inventory |
| `test_inventory.py` | Unit tests |

## Ideas for future work

- SNMP or SSH based checks
- CSV/HTML report export
- Scheduled checks with alerts

## License

MIT
