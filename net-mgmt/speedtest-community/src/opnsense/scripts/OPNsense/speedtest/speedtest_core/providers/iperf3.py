# Copyright (C) 2026
# SPDX-License-Identifier: BSD-2-Clause

import datetime
import json
import os
import re
import socket
import statistics
import subprocess
import time
from typing import Dict, List
from urllib.parse import urlsplit

from .base import ProviderAdapter
from ..config import Settings
from ..errors import ProviderUnavailableError
from ..models import ProbeResult, Server, SpeedResult
from ..processes import stream_json_lines


class Iperf3Adapter(ProviderAdapter):
    provider_id = "iperf3"
    label = "iperf3"
    supports_discovery = False
    capabilities = ("download", "upload", "latency", "jitter", "packet-loss")
    runtime_dependency = {
        "kind": "native-cli",
        "name": "iperf3 client",
        "package": "iperf3",
        "requiredForEnabledProvider": True,
    }
    profile = {
        "operator": "ESnet / Lawrence Berkeley National Laboratory",
        "since": "iperf3 beta released in 2010; stable 3.x in 2014",
        "website": "https://software.es.net/iperf/",
        "source": "https://github.com/esnet/iperf",
        "privacy": "https://github.com/esnet/iperf",
        "terms": "https://software.es.net/iperf/invoking.html",
        "license": "BSD-3-Clause",
        "discovery": "Operator-managed only; no official public catalog",
        "data": (
            "The configured iperf3 server sees the OPNsense client connection and "
            "test counters. There is no automatic cloud result publication, "
            "geolocation, or third-party history in the adapter."
        ),
        "trust": (
            "Mature, openly licensed network engineering tool; trust and privacy "
            "depend entirely on the selected operator-managed server."
        ),
    }

    def __init__(self):
        self.binary = os.environ.get("OPNSENSE_IPERF3_BIN", "/usr/local/bin/iperf3")
        self._version = None

    def version(self):
        if self._version is not None:
            return self._version
        try:
            completed = subprocess.run(
                [self.binary, "--version"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                check=True,
                timeout=5,
                text=True,
            )
        except (FileNotFoundError, OSError, subprocess.SubprocessError):
            self._version = ""
            return ""
        match = re.search(r"iperf\s+(\d+\.\d+(?:\.\d+)?)", completed.stdout)
        self._version = match.group(1) if match else completed.stdout.strip().splitlines()[0]
        return self._version

    def supports_stream(self) -> bool:
        try:
            parts = tuple(int(part) for part in self.version().split(".")[:2])
        except ValueError:
            return False
        return parts >= (3, 17)

    def status(self, settings: Settings) -> Dict:
        version = self.version()
        return self.with_dependency_status(
            {
                "id": self.provider_id,
                "label": self.label,
                "enabled": settings.providers[self.provider_id],
                "available": bool(version),
                "client": "native-cli" if version else "",
                "message": f"iperf3 {version}" if version else "The iperf3 package is unavailable",
                "supportsCustomServers": True,
                "supportsPublicDiscovery": False,
                "requiresConsent": False,
                "capabilities": list(self.capabilities),
                "website": "https://software.es.net/iperf/",
                "protocol": "TCP / UDP",
            }
        )

    def discover(self, settings: Settings) -> List[Server]:
        return []

    @staticmethod
    def _host_and_port(server: Server):
        host = server.host.strip()
        port = server.port
        if not host and server.base_url:
            parsed = urlsplit(server.base_url)
            host = parsed.hostname or ""
            port = port or parsed.port or 0
        if not host:
            value = server.server_id.strip()
            host = value
        if host.startswith("[") and "]" in host:
            closing = host.index("]")
            suffix = host[closing + 1:]
            host = host[1:closing]
            if suffix.startswith(":") and suffix[1:].isdigit():
                port = port or int(suffix[1:])
        elif host.count(":") == 1:
            candidate, port_value = host.rsplit(":", 1)
            if port_value.isdigit():
                host = candidate
                port = port or int(port_value)
        port = port or 5201
        if not host or port < 1 or port > 65535:
            raise ProviderUnavailableError("The iperf3 target requires a valid host and port")
        return host, port

    def probe(self, server: Server, settings: Settings, progress=None) -> ProbeResult:
        try:
            host, port = self._host_and_port(server)
            timings = []
            for _ in range(settings.ping_samples):
                started = time.monotonic()
                with socket.create_connection((host, port), timeout=settings.probe_timeout):
                    timings.append((time.monotonic() - started) * 1000.0)
            latency = statistics.median(timings)
            jitter = (
                statistics.mean(
                    abs(current - previous)
                    for current, previous in zip(timings[1:], timings)
                )
                if len(timings) > 1
                else 0.0
            )
            return ProbeResult(
                server=server,
                latency=latency,
                jitter=jitter,
                samples=timings,
                score=latency + jitter * 0.25,
            )
        except (OSError, ValueError, ProviderUnavailableError) as exc:
            return ProbeResult(server=server, error=str(exc))

    @staticmethod
    def _result_sum(payload):
        end = payload.get("data", payload)
        if not isinstance(end, dict):
            return {}
        if isinstance(end.get("end"), dict):
            end = end["end"]
        return end.get("sum_received") or end.get("sum") or end.get("sum_sent") or {}

    @staticmethod
    def _throughput(payload):
        return max(
            0.0,
            float(Iperf3Adapter._result_sum(payload).get("bits_per_second", 0) or 0)
            / 1_000_000.0,
        )

    @staticmethod
    def _loss(payload):
        summary = Iperf3Adapter._result_sum(payload)
        jitter = summary.get("jitter_ms")
        packet_loss = summary.get("lost_percent")
        return (
            float(jitter) if jitter is not None else None,
            float(packet_loss) if packet_loss is not None else None,
        )

    def _run_direction(
        self,
        server: Server,
        settings: Settings,
        direction: str,
        progress=None,
    ):
        host, port = self._host_and_port(server)
        udp = server.protocol.lower() == "udp"
        streams = 1 if udp else settings.transfer_streams
        arguments = [
            self.binary,
            "-c",
            host,
            "-p",
            str(port),
            "--connect-timeout",
            str(settings.probe_timeout * 1000),
            "-t",
            str(settings.test_duration),
            "-P",
            str(streams),
        ]
        if direction == "download":
            arguments.append("-R")
        if udp:
            bandwidth = server.bandwidth or 100
            arguments.extend(["-u", "-b", f"{bandwidth}M"])
        stream = self.supports_stream()
        arguments.append("--json-stream" if stream else "-J")

        final = None

        def report(event):
            nonlocal final
            event_type = str(event.get("event", "")).lower()
            if event_type == "error":
                detail = event.get("data")
                if isinstance(detail, dict):
                    detail = detail.get("error")
                raise ProviderUnavailableError(
                    str(detail or "iperf3 reported an error")
                )
            if event_type == "end":
                final = event.get("data") or {}
                return
            if event_type != "interval" or progress is None:
                return
            mbps = self._throughput(event)
            data = event.get("data") or {}
            summary = data.get("sum") or data.get("sum_received") or data.get("sum_sent") or {}
            elapsed = max(0.0, float(summary.get("end", 0) or 0))
            percent = max(0.0, min(100.0, elapsed / settings.test_duration * 100.0))
            progress.sample(direction, mbps, elapsed, percent)
            progress.update(
                f"measuring-{direction}",
                f"Measuring {direction} at {mbps:.1f} Mbps",
                (48 + percent * 0.24)
                if direction == "download"
                else (72 + percent * 0.2),
                provider=self.provider_id,
                target=server.selection_name,
                direction=direction,
                currentMbps=round(mbps, 2),
            )

        if stream:
            events = stream_json_lines(
                arguments,
                max(60, settings.test_duration * 4),
                "iperf3",
                report,
            )
            if final is None:
                final = next(
                    (
                        event.get("data") or {}
                        for event in reversed(events)
                        if event.get("event") == "end"
                    ),
                    {},
                )
        else:
            try:
                completed = subprocess.run(
                    arguments,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=True,
                    timeout=max(60, settings.test_duration * 4),
                    text=True,
                )
                final = json.loads(completed.stdout)
            except (FileNotFoundError, OSError, subprocess.SubprocessError) as exc:
                raise ProviderUnavailableError(f"The iperf3 engine failed: {exc}") from exc
            except json.JSONDecodeError as exc:
                raise ProviderUnavailableError("The iperf3 engine returned invalid JSON") from exc
        if not final:
            raise ProviderUnavailableError(f"The iperf3 {direction} test returned no result")
        return final

    def run(self, server: Server, settings: Settings, progress=None) -> SpeedResult:
        if not self.version():
            raise ProviderUnavailableError("The iperf3 package is unavailable")
        probe = self.probe(server, settings, progress)
        if probe.error:
            raise ProviderUnavailableError(f"iperf3 target probe failed: {probe.error}")
        host, port = self._host_and_port(server)
        download_payload = self._run_direction(server, settings, "download", progress)
        upload_payload = self._run_direction(server, settings, "upload", progress)
        udp = server.protocol.lower() == "udp"
        download_jitter, download_loss = self._loss(download_payload)
        upload_jitter, upload_loss = self._loss(upload_payload)
        losses = [loss for loss in (download_loss, upload_loss) if loss is not None]
        jitter_values = [
            value
            for value in (download_jitter, upload_jitter)
            if value is not None
        ]
        packet_loss = max(losses) if udp and losses else None
        warnings = [
            "UDP mode reports loss and throughput at the configured offered "
            "rate, not link capacity."
        ] if udp else []
        return SpeedResult(
            provider=self.provider_id,
            timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            client_ip="",
            server=server,
            latency=probe.latency,
            jitter=(
                statistics.mean(jitter_values)
                if udp and jitter_values
                else None
                if udp
                else probe.jitter
            ),
            packet_loss=packet_loss,
            packet_loss_method="iperf3-udp" if udp and packet_loss is not None else "",
            download=self._throughput(download_payload),
            upload=self._throughput(upload_payload),
            latency_method="tcp-connect",
            jitter_method="iperf3-udp" if udp else "tcp-connect-difference",
            engine="iperf3",
            warnings=warnings,
            server_metadata={
                "id": server.server_id,
                "name": server.selection_name,
                "host": host,
                "port": port,
                "protocol": server.protocol or "tcp",
            },
            network_metadata={
                "protocol": "UDP" if udp else "TCP",
                "streams": 1 if udp else settings.transfer_streams,
                "durationSeconds": settings.test_duration,
                "offeredBandwidthMbps": server.bandwidth or (100 if udp else None),
                "download": {
                    "retransmits": self._result_sum(download_payload).get("retransmits"),
                    "jitterMs": download_jitter if udp else None,
                    "lostPercent": download_loss if udp else None,
                },
                "upload": {
                    "retransmits": self._result_sum(upload_payload).get("retransmits"),
                    "jitterMs": upload_jitter if udp else None,
                    "lostPercent": upload_loss if udp else None,
                },
            },
        )
