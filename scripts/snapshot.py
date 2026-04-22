#!/usr/bin/env python3

import json
import sys
import os
import re
from datetime import datetime

SNAPSHOT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "snapshots")


def parse_system(lines):
    info = {}
    for line in lines:
        if ":" in line:
            key, _, val = line.partition(":")
            info[key.strip().lower().replace(" ", "_")] = val.strip()
    return info


def parse_disk(lines):
    disks = []
    for line in lines:
        parts = line.split()
        if len(parts) >= 7:
            disks.append({
                "source": parts[0],
                "fstype": parts[1],
                "size_kb": int(parts[2]) if parts[2].isdigit() else parts[2],
                "used_kb": int(parts[3]) if parts[3].isdigit() else parts[3],
                "avail_kb": int(parts[4]) if parts[4].isdigit() else parts[4],
                "use_pct": parts[5],
                "mount": parts[6],
            })
    return disks


def parse_packages(lines):
    pkgs = {}
    for line in lines:
        parts = line.split("\t", 1)
        if len(parts) == 2:
            pkgs[parts[0]] = parts[1]
    return pkgs


def parse_users(lines):
    users = []
    for line in lines:
        parts = line.split("\t")
        if len(parts) >= 4:
            users.append({
                "name": parts[0],
                "uid": int(parts[1]),
                "home": parts[2],
                "shell": parts[3],
            })
    return users


def parse_ports(lines):
    ports = []
    for line in lines:
        parts = line.split("\t", 1)
        if parts:
            addr = parts[0]
            proc = parts[1] if len(parts) > 1 else ""
            ports.append({"listen": addr, "process": proc})
    return ports


def parse_config_hashes(lines):
    hashes = {}
    for line in lines:
        parts = line.split("\t", 1)
        if len(parts) == 2:
            hashes[parts[0]] = parts[1]
    return hashes


def parse_raw(raw: str) -> dict:
    sections: dict[str, list[str]] = {}
    current = None

    for line in raw.splitlines():
        m = re.match(r"^---SECTION:(\w+)---$", line)
        if m:
            current = m.group(1)
            sections[current] = []
        elif current and current != "end":
            sections.setdefault(current, []).append(line)

    for key in sections:
        sections[key] = [line for line in sections[key] if line.strip()]

    timestamp = sections["timestamp"][0] if sections.get("timestamp") else datetime.now().isoformat()

    snapshot = {
        "timestamp": timestamp,
        "system": parse_system(sections.get("system", [])),
        "uptime_since": (sections.get("uptime", ["unknown"])[0]),
        "cpu": {
            "cores": int(sections["cpu"][0]) if sections.get("cpu") else 0,
            "model": sections["cpu"][1] if sections.get("cpu") and len(sections["cpu"]) > 1 else "unknown",
        },
        "memory_mb": int(sections["memory"][0]) if sections.get("memory") else 0,
        "disk": parse_disk(sections.get("disk", [])),
        "packages": parse_packages(sections.get("packages", [])),
        "users": parse_users(sections.get("users", [])),
        "ports": parse_ports(sections.get("ports", [])),
        "config_hashes": parse_config_hashes(sections.get("config_hashes", [])),
    }

    return snapshot


def main():
    raw = sys.stdin.read()
    snapshot = parse_raw(raw)

    os.makedirs(SNAPSHOT_DIR, exist_ok=True)
    ts = re.sub(r"[:\+]", "-", snapshot["timestamp"])[:19]
    outpath = os.path.join(SNAPSHOT_DIR, f"{ts}.json")

    with open(outpath, "w") as f:
        json.dump(snapshot, f, indent=2)

    print(f"Snapshot saved: {outpath}")
    print(f"  Packages: {len(snapshot['packages'])}")
    print(f"  Users:    {len(snapshot['users'])}")
    print(f"  Ports:    {len(snapshot['ports'])}")
    print(f"  Configs:  {len(snapshot['config_hashes'])}")


if __name__ == "__main__":
    main()
