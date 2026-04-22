#!/usr/bin/env python3

import json
import argparse

RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
BOLD = "\033[1m"
RESET = "\033[0m"


def load_snapshot(path):
    with open(path) as f:
        return json.load(f)


def diff_packages(old, new):
    changes = []
    for pkg in sorted(set(new) - set(old)):
        changes.append({"type": "added", "name": pkg, "version": new[pkg]})
    for pkg in sorted(set(old) - set(new)):
        changes.append({"type": "removed", "name": pkg, "version": old[pkg]})
    for pkg in sorted(set(old) & set(new)):
        if old[pkg] != new[pkg]:
            changes.append({"type": "changed", "name": pkg, "old": old[pkg], "new": new[pkg]})
    return changes


def diff_users(old, new):
    changes = []
    old_map = {u["name"]: u for u in old}
    new_map = {u["name"]: u for u in new}
    for name in sorted(set(new_map) - set(old_map)):
        changes.append({"type": "added", "name": name, "uid": new_map[name]["uid"]})
    for name in sorted(set(old_map) - set(new_map)):
        changes.append({"type": "removed", "name": name, "uid": old_map[name]["uid"]})
    for name in sorted(set(old_map) & set(new_map)):
        if old_map[name] != new_map[name]:
            changes.append({"type": "changed", "name": name})
    return changes


def diff_ports(old, new):
    changes = []
    old_map = {p["listen"]: p["process"] for p in old}
    new_map = {p["listen"]: p["process"] for p in new}
    for addr in sorted(set(new_map) - set(old_map)):
        changes.append({"type": "added", "listen": addr, "process": new_map[addr]})
    for addr in sorted(set(old_map) - set(new_map)):
        changes.append({"type": "removed", "listen": addr, "process": old_map[addr]})
    for addr in sorted(set(old_map) & set(new_map)):
        if old_map[addr] != new_map[addr]:
            changes.append({"type": "changed", "listen": addr, "old_process": old_map[addr], "new_process": new_map[addr]})
    return changes


def diff_configs(old, new):
    changes = []
    for f in sorted(set(old) | set(new)):
        if f not in old:
            changes.append({"type": "added", "path": f})
        elif f not in new:
            changes.append({"type": "removed", "path": f})
        elif old[f] != new[f]:
            changes.append({"type": "changed", "path": f})
    return changes


def diff_disk(old, new):
    changes = []
    old_map = {d["mount"]: d for d in old}
    new_map = {d["mount"]: d for d in new}
    for mount in sorted(set(new_map) - set(old_map)):
        changes.append({"type": "added", "mount": mount})
    for mount in sorted(set(old_map) - set(new_map)):
        changes.append({"type": "removed", "mount": mount})
    for mount in sorted(set(old_map) & set(new_map)):
        o, n = old_map[mount], new_map[mount]
        if o["use_pct"] != n["use_pct"]:
            changes.append({"type": "changed", "mount": mount, "old_pct": o["use_pct"], "new_pct": n["use_pct"]})
    return changes


def _compute_all_diffs(old, new):
    return {
        "configs": diff_configs(old.get("config_hashes", {}), new.get("config_hashes", {})),
        "users": diff_users(old.get("users", []), new.get("users", [])),
        "ports": diff_ports(old.get("ports", []), new.get("ports", [])),
        "packages": diff_packages(old.get("packages", {}), new.get("packages", {})),
        "disk": diff_disk(old.get("disk", []), new.get("disk", [])),
    }


def _format_changes(section, changes):
    lines = []
    for c in changes:
        t = c["type"]
        if section == "packages":
            if t == "added":
                lines.append(f"  {GREEN}+ {c['name']} ({c['version']}){RESET}")
            elif t == "removed":
                lines.append(f"  {RED}- {c['name']} ({c['version']}){RESET}")
            else:
                lines.append(f"  {YELLOW}~ {c['name']}: {c['old']} -> {c['new']}{RESET}")
        elif section == "users":
            if t == "added":
                lines.append(f"  {GREEN}+ user: {c['name']} (uid={c['uid']}){RESET}")
            elif t == "removed":
                lines.append(f"  {RED}- user: {c['name']} (uid={c['uid']}){RESET}")
            else:
                lines.append(f"  {YELLOW}~ user: {c['name']} modified{RESET}")
        elif section == "ports":
            if t == "added":
                lines.append(f"  {GREEN}+ listening: {c['listen']}{RESET}")
            elif t == "removed":
                lines.append(f"  {RED}- no longer listening: {c['listen']}{RESET}")
            else:
                lines.append(f"  {YELLOW}~ {c['listen']}: process changed ({c['old_process']} -> {c['new_process']}){RESET}")
        elif section == "configs":
            if t == "added":
                lines.append(f"  {GREEN}+ new watched file: {c['path']}{RESET}")
            elif t == "removed":
                lines.append(f"  {RED}- file removed: {c['path']}{RESET}")
            else:
                lines.append(f"  {YELLOW}~ MODIFIED: {c['path']}{RESET}")
        elif section == "disk":
            if t == "added":
                lines.append(f"  {GREEN}+ new mount: {c['mount']}{RESET}")
            elif t == "removed":
                lines.append(f"  {RED}- mount removed: {c['mount']}{RESET}")
            else:
                lines.append(f"  {YELLOW}~ {c['mount']}: {c['old_pct']} -> {c['new_pct']} used{RESET}")
    return lines


def generate_report(old, new):
    diffs = _compute_all_diffs(old, new)
    lines = [
        f"{BOLD}{'='*60}",
        " sysaudit drift report",
        f"{'='*60}{RESET}",
        f"  Old: {old['timestamp']}",
        f"  New: {new['timestamp']}",
        "",
    ]

    section_titles = {
        "configs": "Config files",
        "users": "Users",
        "ports": "Open ports",
        "packages": "Packages",
        "disk": "Disk usage",
    }

    total_changes = 0
    for key, title in section_titles.items():
        changes = diffs[key]
        lines.append(f"{BOLD}{CYAN}[{title}]{RESET}")
        if changes:
            total_changes += len(changes)
            lines.extend(_format_changes(key, changes))
        else:
            lines.append("  No changes.")
        lines.append("")

    if total_changes == 0:
        lines.append(f"{GREEN}{BOLD}No drift detected. System is consistent.{RESET}")
    else:
        lines.append(f"{YELLOW}{BOLD}{total_changes} change(s) detected.{RESET}")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Compare two sysaudit snapshots.")
    parser.add_argument("old", help="Path to the older snapshot JSON")
    parser.add_argument("new", help="Path to the newer snapshot JSON")
    parser.add_argument("--json", action="store_true", help="Output raw diff as JSON")
    args = parser.parse_args()

    old = load_snapshot(args.old)
    new = load_snapshot(args.new)

    if args.json:
        diffs = _compute_all_diffs(old, new)
        output = {
            "old_timestamp": old["timestamp"],
            "new_timestamp": new["timestamp"],
        }
        for key, changes in diffs.items():
            output[f"{key}_changes"] = len(changes)
        print(json.dumps(output, indent=2))
    else:
        print(generate_report(old, new))


if __name__ == "__main__":
    main()
