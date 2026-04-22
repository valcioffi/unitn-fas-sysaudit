#!/usr/bin/env python3

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from diff import diff_packages, diff_users, diff_ports, diff_configs, diff_disk
from snapshot import parse_raw



def test_packages_added():
    result = diff_packages({"vim": "8.2"}, {"vim": "8.2", "curl": "7.81"})
    assert any(c == {"type": "added", "name": "curl", "version": "7.81"} for c in result)


def test_packages_removed():
    result = diff_packages({"vim": "8.2", "curl": "7.81"}, {"vim": "8.2"})
    assert any(c == {"type": "removed", "name": "curl", "version": "7.81"} for c in result)


def test_packages_upgraded():
    result = diff_packages({"vim": "8.2"}, {"vim": "9.0"})
    assert any(c == {"type": "changed", "name": "vim", "old": "8.2", "new": "9.0"} for c in result)


def test_packages_no_change():
    pkgs = {"vim": "8.2", "curl": "7.81"}
    assert diff_packages(pkgs, pkgs) == []



def test_users_added():
    old = [{"name": "root", "uid": 0, "home": "/root", "shell": "/bin/bash"}]
    new = old + [{"name": "deploy", "uid": 1001, "home": "/home/deploy", "shell": "/bin/bash"}]
    result = diff_users(old, new)
    assert any(c == {"type": "added", "name": "deploy", "uid": 1001} for c in result)


def test_users_removed():
    old = [
        {"name": "root", "uid": 0, "home": "/root", "shell": "/bin/bash"},
        {"name": "temp", "uid": 1002, "home": "/home/temp", "shell": "/bin/sh"},
    ]
    new = [{"name": "root", "uid": 0, "home": "/root", "shell": "/bin/bash"}]
    result = diff_users(old, new)
    assert any(c == {"type": "removed", "name": "temp", "uid": 1002} for c in result)


def test_users_modified():
    old = [{"name": "alice", "uid": 1000, "home": "/home/alice", "shell": "/bin/bash"}]
    new = [{"name": "alice", "uid": 1000, "home": "/home/alice", "shell": "/bin/sh"}]
    result = diff_users(old, new)
    assert any(c == {"type": "changed", "name": "alice"} for c in result)



def test_ports_added():
    old = [{"listen": "0.0.0.0:22", "process": "sshd"}]
    new = old + [{"listen": "0.0.0.0:8080", "process": "nginx"}]
    result = diff_ports(old, new)
    assert any(c == {"type": "added", "listen": "0.0.0.0:8080", "process": "nginx"} for c in result)


def test_ports_removed():
    old = [{"listen": "0.0.0.0:22", "process": "sshd"}, {"listen": "0.0.0.0:80", "process": "nginx"}]
    new = [{"listen": "0.0.0.0:22", "process": "sshd"}]
    result = diff_ports(old, new)
    assert any(c["type"] == "removed" and c["listen"] == "0.0.0.0:80" for c in result)


def test_ports_process_changed():
    old = [{"listen": "0.0.0.0:80", "process": "nginx"}]
    new = [{"listen": "0.0.0.0:80", "process": "apache2"}]
    result = diff_ports(old, new)
    assert any(c == {"type": "changed", "listen": "0.0.0.0:80", "old_process": "nginx", "new_process": "apache2"} for c in result)



def test_configs_modified():
    result = diff_configs({"/etc/ssh/sshd_config": "abc123"}, {"/etc/ssh/sshd_config": "def456"})
    assert any(c == {"type": "changed", "path": "/etc/ssh/sshd_config"} for c in result)


def test_configs_added():
    result = diff_configs({}, {"/etc/hosts": "abc"})
    assert any(c == {"type": "added", "path": "/etc/hosts"} for c in result)


def test_configs_no_change():
    hashes = {"/etc/ssh/sshd_config": "abc123"}
    assert diff_configs(hashes, hashes) == []



def test_disk_mount_added():
    old = [{"mount": "/", "use_pct": "40%", "source": "/dev/sda1", "fstype": "ext4", "size_kb": 100000, "used_kb": 40000, "avail_kb": 60000}]
    new = old + [{"mount": "/data", "use_pct": "10%", "source": "/dev/sdb1", "fstype": "ext4", "size_kb": 500000, "used_kb": 50000, "avail_kb": 450000}]
    result = diff_disk(old, new)
    assert any(c == {"type": "added", "mount": "/data"} for c in result)


def test_disk_mount_removed():
    old = [
        {"mount": "/", "use_pct": "40%", "source": "/dev/sda1", "fstype": "ext4", "size_kb": 100000, "used_kb": 40000, "avail_kb": 60000},
        {"mount": "/tmp", "use_pct": "5%", "source": "tmpfs", "fstype": "tmpfs", "size_kb": 10000, "used_kb": 500, "avail_kb": 9500},
    ]
    new = [old[0]]
    result = diff_disk(old, new)
    assert any(c == {"type": "removed", "mount": "/tmp"} for c in result)


def test_disk_usage_changed():
    disk = {"source": "/dev/sda1", "fstype": "ext4", "size_kb": 100000, "used_kb": 40000, "avail_kb": 60000, "mount": "/"}
    old = [{**disk, "use_pct": "40%"}]
    new = [{**disk, "use_pct": "75%"}]
    result = diff_disk(old, new)
    assert any(c == {"type": "changed", "mount": "/", "old_pct": "40%", "new_pct": "75%"} for c in result)


def test_disk_no_change():
    disk = [{"mount": "/", "use_pct": "40%", "source": "/dev/sda1", "fstype": "ext4", "size_kb": 100000, "used_kb": 40000, "avail_kb": 60000}]
    assert diff_disk(disk, disk) == []



SAMPLE_RAW = """\
---SECTION:timestamp---
2026-04-22T10:00:00+00:00
---SECTION:system---
hostname: testbox
kernel: 5.15.0
---SECTION:uptime---
2026-04-20 08:00:00
---SECTION:cpu---
2
Intel Core i5
---SECTION:memory---
4096
---SECTION:disk---
/dev/sda1\text4\t102400\t40960\t61440\t40%\t/
---SECTION:packages---
vim\t9.0
curl\t7.81
---SECTION:users---
root\t0\t/root\t/bin/bash
---SECTION:ports---
0.0.0.0:22\tsshd
---SECTION:config_hashes---
/etc/hosts\tabc123
---SECTION:end---
"""


def test_snapshot_timestamp():
    s = parse_raw(SAMPLE_RAW)
    assert s["timestamp"] == "2026-04-22T10:00:00+00:00"


def test_snapshot_packages():
    s = parse_raw(SAMPLE_RAW)
    assert s["packages"] == {"vim": "9.0", "curl": "7.81"}


def test_snapshot_users():
    s = parse_raw(SAMPLE_RAW)
    assert s["users"] == [{"name": "root", "uid": 0, "home": "/root", "shell": "/bin/bash"}]


def test_snapshot_ports():
    s = parse_raw(SAMPLE_RAW)
    assert s["ports"] == [{"listen": "0.0.0.0:22", "process": "sshd"}]


def test_snapshot_config_hashes():
    s = parse_raw(SAMPLE_RAW)
    assert s["config_hashes"] == {"/etc/hosts": "abc123"}


def test_snapshot_disk_sizes_are_int():
    s = parse_raw(SAMPLE_RAW)
    assert s["disk"][0]["size_kb"] == 102400
    assert s["disk"][0]["used_kb"] == 40960
