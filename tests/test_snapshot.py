#!/usr/bin/env python3

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from snapshot import parse_raw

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