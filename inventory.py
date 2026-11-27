#!/usr/bin/env python3
"""Network Inventory & Reachability Checker.

Reads a CSV inventory of network devices, validates the IP addresses,
checks whether each device accepts TCP connections on a given port
(in parallel), and prints or exports a report.

Usage:
    python inventory.py check devices.csv --timeout 1 --json report.json
    python inventory.py summary devices.csv
"""
import argparse
import csv
import ipaddress
import json
import socket
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass


@dataclass
class Device:
    name: str
    ip: str
    device_type: str
    location: str
    port: int = 22


def load_devices(path):
    """Load devices from a CSV file. Raises ValueError on invalid rows."""
    devices = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        required = {"name", "ip", "type", "location"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"CSV is missing columns: {', '.join(sorted(missing))}")
        for line_no, row in enumerate(reader, start=2):
            try:
                ipaddress.ip_address(row["ip"].strip())
            except ValueError:
                raise ValueError(f"Line {line_no}: invalid IP address '{row['ip']}'")
            port_text = (row.get("port") or "").strip()
            port = int(port_text) if port_text else 22
            if not 1 <= port <= 65535:
                raise ValueError(f"Line {line_no}: invalid port {port}")
            devices.append(
                Device(
                    name=row["name"].strip(),
                    ip=row["ip"].strip(),
                    device_type=row["type"].strip(),
                    location=row["location"].strip(),
                    port=port,
                )
            )
    return devices


def check_device(device, timeout=1.0):
    """Try a TCP connection to the device and measure latency."""
    start = time.perf_counter()
    try:
        with socket.create_connection((device.ip, device.port), timeout=timeout):
            latency = round((time.perf_counter() - start) * 1000, 1)
            return {"name": device.name, "ip": device.ip, "port": device.port,
                    "status": "UP", "latency_ms": latency}
    except OSError:
        return {"name": device.name, "ip": device.ip, "port": device.port,
                "status": "DOWN", "latency_ms": None}


def check_all(devices, timeout=1.0, workers=20):
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(lambda d: check_device(d, timeout), devices))


def summarize(devices):
    """Count devices by type, location and /24 subnet."""
    by_type = Counter(d.device_type for d in devices)
    by_location = Counter(d.location for d in devices)
    by_subnet = Counter(
        str(ipaddress.ip_network(f"{d.ip}/24", strict=False))
        for d in devices
        if ipaddress.ip_address(d.ip).version == 4
    )
    return {"total": len(devices), "by_type": dict(by_type),
            "by_location": dict(by_location), "by_subnet": dict(by_subnet)}


def print_results(results):
    print(f"{'NAME':<18}{'IP':<18}{'PORT':<7}{'STATUS':<8}LATENCY")
    for r in results:
        lat = f"{r['latency_ms']} ms" if r["latency_ms"] is not None else "-"
        print(f"{r['name']:<18}{r['ip']:<18}{r['port']:<7}{r['status']:<8}{lat}")
    up = sum(1 for r in results if r["status"] == "UP")
    print(f"\n{up}/{len(results)} devices reachable")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Network inventory checker")
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="Check device reachability")
    p_check.add_argument("csv_file")
    p_check.add_argument("--timeout", type=float, default=1.0)
    p_check.add_argument("--json", dest="json_out", help="Save report as JSON")

    p_sum = sub.add_parser("summary", help="Summarize the inventory")
    p_sum.add_argument("csv_file")

    args = parser.parse_args(argv)
    try:
        devices = load_devices(args.csv_file)
    except (OSError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    if args.command == "check":
        results = check_all(devices, timeout=args.timeout)
        print_results(results)
        if args.json_out:
            with open(args.json_out, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=2)
            print(f"Report saved to {args.json_out}")
    else:
        print(json.dumps(summarize(devices), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
