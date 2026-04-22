#!/usr/bin/env bash

set -euo pipefail

WATCHED_CONFIGS=(
    /etc/ssh/sshd_config
    /etc/passwd
    /etc/shadow
    /etc/group
    /etc/fstab
    /etc/hosts
    /etc/resolv.conf
    /etc/sudoers
    /etc/crontab
    /etc/hostname
)

separator() {
    echo "---SECTION:$1---"
}

separator "timestamp"
date -Iseconds

separator "system"
hostnamectl 2>/dev/null || {
    echo "hostname: $(hostname)"
    echo "kernel: $(uname -r)"
}

separator "uptime"
uptime -s 2>/dev/null || echo "unknown"

separator "cpu"
grep -c ^processor /proc/cpuinfo
grep 'model name' /proc/cpuinfo | head -1 | cut -d: -f2 | sed 's/^ //'

separator "memory"
if command -v free &>/dev/null; then
    free -m | awk '/^Mem:/ {print $2}'
else
    awk '/^MemTotal:/ {print int($2/1024)}' /proc/meminfo
fi

separator "disk"
df -k --output=source,fstype,size,used,avail,pcent,target 2>/dev/null | tail -n +2

separator "packages"
if command -v dpkg-query &>/dev/null; then
    dpkg-query -W -f='${Package}\t${Version}\n' 2>/dev/null
elif command -v rpm &>/dev/null; then
    rpm -qa --queryformat '%{NAME}\t%{VERSION}-%{RELEASE}\n' 2>/dev/null
else
    echo "UNSUPPORTED_PKG_MANAGER"
fi

separator "users"
awk -F: '($3 >= 1000 || $3 == 0) {print $1"\t"$3"\t"$6"\t"$7}' /etc/passwd

separator "ports"
if command -v ss &>/dev/null; then
    ss -tlnp 2>/dev/null | tail -n +2 | awk '{print $4"\t"$6}'
elif command -v netstat &>/dev/null; then
    netstat -tlnp 2>/dev/null | tail -n +3 | awk '{print $4"\t"$7}'
fi

separator "config_hashes"
for f in "${WATCHED_CONFIGS[@]}"; do
    if [[ -f "$f" ]]; then
        sha256sum "$f" 2>/dev/null | awk '{print $2"\t"$1}'
    fi
done

separator "end"
