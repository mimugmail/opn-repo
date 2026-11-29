# Copyright (C) 2026
# SPDX-License-Identifier: BSD-2-Clause

import socket
import subprocess
from urllib.parse import urlsplit

from .models import Server


def measurement_route(server: Server):
    host = server.host
    port = server.port
    if not host and server.base_url:
        parsed = urlsplit(server.base_url)
        host = parsed.hostname or ""
        port = port or parsed.port or (443 if parsed.scheme == "https" else 80)
    if not host:
        host = server.server_id
    if server.provider == "ookla" and host.isdigit():
        return {}
    if not host:
        return {}
    try:
        addresses = socket.getaddrinfo(
            host,
            port or 443,
            type=socket.SOCK_STREAM,
        )
    except OSError:
        return {}
    family, _, _, _, sockaddr = addresses[0]
    address = sockaddr[0]
    route = {
        "destination": address,
        "interface": "",
        "gateway": "",
        "localAddress": "",
        "family": "IPv6" if family == socket.AF_INET6 else "IPv4",
    }
    try:
        with socket.socket(family, socket.SOCK_DGRAM) as probe:
            probe.connect((address, port or 443))
            route["localAddress"] = probe.getsockname()[0]
    except OSError:
        pass
    try:
        completed = subprocess.run(
            ["/sbin/route", "-n", "get", address],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=True,
            timeout=3,
            text=True,
        )
    except (FileNotFoundError, OSError, subprocess.SubprocessError):
        return route
    for line in completed.stdout.splitlines():
        stripped = line.strip()
        if stripped.startswith("interface:"):
            route["interface"] = stripped.split(":", 1)[1].strip()
        elif stripped.startswith("gateway:"):
            route["gateway"] = stripped.split(":", 1)[1].strip()
    return route
