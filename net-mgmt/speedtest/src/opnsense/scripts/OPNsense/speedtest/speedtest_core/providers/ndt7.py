# Copyright (C) 2026
# SPDX-License-Identifier: BSD-2-Clause

import datetime
import os
import re
import socket
import statistics
import subprocess
import time
import urllib.error
from typing import Dict, List
from urllib.parse import urlencode, urlsplit

from .base import ProviderAdapter
from ..config import Settings
from ..errors import ProviderUnavailableError
from ..http import fetch_json
from ..models import ProbeResult, Server, SpeedResult
from ..processes import stream_json_lines


class Ndt7Adapter(ProviderAdapter):
    provider_id = "ndt7"
    label = "M-Lab NDT7"
    requires_consent = True
    capabilities = ("download", "upload", "latency")

    def __init__(self):
        configured = os.environ.get("OPNSENSE_NDT7_BIN")
        self.binaries = (
            [configured]
            if configured
            else ["/usr/local/bin/ndt7-client", "/usr/local/bin/ndt7-client-go"]
        )
        self.binary = self.binaries[0]
        self._engine = None

    def engine(self):
        if self._engine is not None:
            return self._engine
        for binary in self.binaries:
            for arguments in (
                [binary, "--version"],
                [binary, "--help"],
                [binary, "-h"],
            ):
                try:
                    completed = subprocess.run(
                        arguments,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        check=False,
                        timeout=5,
                        text=True,
                    )
                except (FileNotFoundError, OSError, subprocess.SubprocessError):
                    continue
                output = completed.stdout.strip()
                if (
                    completed.returncode != 0
                    and "--format" not in output
                    and "-format" not in output
                ):
                    continue
                if output and (
                    "--format" in output
                    or "-format" in output
                    or "ndt7" in output.lower()
                ):
                    self.binary = binary
                    rust = (
                        "--format" in output
                        or bool(re.search(r"(?im)^ndt7-client(?:\s+|/)v?\d", output))
                    )
                    self._engine = {
                        "available": True,
                        "style": "rust" if rust else "go",
                        "version": (
                            "NDT7 Rust helper 0.3.1"
                            if rust
                            else "Official NDT7 Go client"
                        ),
                    }
                    return self._engine
        self._engine = {"available": False, "style": "", "version": ""}
        return self._engine

    def status(self, settings: Settings) -> Dict:
        engine = self.engine()
        consented = settings.ndt7_consent
        enabled = settings.providers[self.provider_id] and consented
        return {
            "id": self.provider_id,
            "label": self.label,
            "enabled": enabled,
            "available": bool(consented and engine["available"]),
            "client": "native-cli" if engine["available"] else "",
            "message": (
                engine["version"]
                if consented and engine["available"]
                else "Optional NDT7 engine is not installed"
                if consented
                else "Consent to M-Lab data publication is required"
            ),
            "supportsCustomServers": False,
            "supportsPublicDiscovery": True,
            "requiresConsent": True,
            "consented": consented,
            "capabilities": list(self.capabilities),
            "website": "https://www.measurementlab.net/tests/ndt/",
            "protocol": "WebSocket / TCP",
        }

    @staticmethod
    def _locate_url(settings: Settings) -> str:
        separator = "&" if "?" in settings.ndt7_locate_url else "?"
        return (
            settings.ndt7_locate_url
            + separator
            + urlencode({"client_name": "opnsense-speedtest"})
        )

    def discover(self, settings: Settings) -> List[Server]:
        if not settings.ndt7_consent:
            raise ProviderUnavailableError(
                "M-Lab NDT7 consent is required before public target discovery"
            )
        try:
            payload = fetch_json(self._locate_url(settings), settings.probe_timeout * 3)
        except (OSError, ValueError, urllib.error.URLError) as exc:
            raise ProviderUnavailableError(f"M-Lab Locate failed: {exc}") from exc
        records = payload.get("results") if isinstance(payload, dict) else None
        if not isinstance(records, list):
            raise ProviderUnavailableError("M-Lab Locate returned invalid target data")
        servers = []
        for record in records:
            if not isinstance(record, dict):
                continue
            host = str(record.get("hostname") or "").strip()
            location = record.get("location") or {}
            if not host:
                continue
            servers.append(
                Server(
                    provider=self.provider_id,
                    name="M-Lab NDT7",
                    server_id=host,
                    location=str(location.get("city", "")),
                    country=str(location.get("country", "")),
                    base_url=f"https://{host}",
                    host=host,
                    port=443,
                    download_path="ndt/v7/download",
                    upload_path="ndt/v7/upload",
                    source="public",
                    metadata={
                        "machine": str(record.get("machine", "")),
                        "discovery": "mlab-locate-v2",
                    },
                )
            )
        return servers

    @staticmethod
    def _host(server: Server) -> str:
        host = server.host
        if not host and server.base_url:
            host = urlsplit(server.base_url).hostname or ""
        if not host:
            host = server.server_id
        if not host or "/" in host or " " in host:
            raise ProviderUnavailableError("The NDT7 target hostname is invalid")
        return host

    def probe(self, server: Server, settings: Settings, progress=None) -> ProbeResult:
        if not settings.ndt7_consent:
            return ProbeResult(server=server, error="M-Lab NDT7 consent is required")
        engine = self.engine()
        if not engine["available"]:
            return ProbeResult(server=server, error="The optional NDT7 engine is unavailable")
        timings = []
        try:
            host = self._host(server)
            for _ in range(settings.ping_samples):
                started = time.monotonic()
                with socket.create_connection((host, 443), timeout=settings.probe_timeout):
                    timings.append((time.monotonic() - started) * 1000.0)
        except (OSError, ProviderUnavailableError) as exc:
            return ProbeResult(server=server, error=str(exc))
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

    @staticmethod
    def _number(value):
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0.0

    @classmethod
    def _measurement(cls, event):
        if event.get("Key") == "measurement":
            return event.get("Value") or {}, "go"
        if event.get("Type") == "Measurement":
            measurement = dict(event.get("Measurement") or {})
            measurement.setdefault("Test", event.get("Test"))
            return measurement, "rust"
        return {}, ""

    @classmethod
    def _throughput(cls, measurement, direction):
        if direction == "download":
            app = measurement.get("AppInfo") or {}
            elapsed = cls._number(app.get("ElapsedTime"))
            return 8.0 * cls._number(app.get("NumBytes")) / elapsed if elapsed else 0.0
        tcp = measurement.get("TCPInfo") or {}
        elapsed = cls._number(tcp.get("ElapsedTime"))
        return 8.0 * cls._number(tcp.get("BytesReceived")) / elapsed if elapsed else 0.0

    @classmethod
    def _summary(cls, event):
        if event.get("Type") == "Summary":
            return event.get("Summary") or {}, "rust"
        if "ServerFQDN" in event:
            return event, "go"
        return None, ""

    @classmethod
    def _subtest_value(cls, summary, direction, field):
        subtest = summary.get(direction.title()) or {}
        value = subtest.get(field)
        if isinstance(value, dict):
            return cls._number(value.get("Value"))
        key = field + "Mbps" if field == "Throughput" else field + "Ms"
        if field == "Retransmission":
            key = "RetransmissionPct"
        return cls._number(subtest.get(key, value))

    def _command(self, server: Server, style: str):
        host = self._host(server)
        if style == "rust":
            return [
                self.binary,
                "--format",
                "json",
                "--server",
                host,
            ]
        return [
            self.binary,
            "-format=json",
            "-server=" + host,
            "-client-name=opnsense-speedtest",
            "-scheme=wss",
            "-timeout=55s",
        ]

    def run(self, server: Server, settings: Settings, progress=None) -> SpeedResult:
        if not settings.ndt7_consent:
            raise ProviderUnavailableError("M-Lab NDT7 consent is required")
        engine = self.engine()
        if not engine["available"]:
            raise ProviderUnavailableError("The optional NDT7 engine is unavailable")
        summary = None
        summary_style = engine["style"]

        def report(event):
            nonlocal summary, summary_style
            if event.get("Key") == "error":
                raise ProviderUnavailableError(
                    str((event.get("Value") or {}).get("Failure", "NDT7 reported an error"))
                )
            if event.get("Type") == "Error":
                raise ProviderUnavailableError(str(event.get("Error", "NDT7 reported an error")))
            measurement, _ = self._measurement(event)
            candidate, candidate_style = self._summary(event)
            if candidate is not None:
                summary = candidate
                summary_style = candidate_style or summary_style
                return
            if not measurement:
                return
            direction = str(measurement.get("Test", "")).lower()
            origin = str(measurement.get("Origin", "")).lower()
            if direction not in ("download", "upload"):
                return
            if direction == "download" and origin != "client":
                return
            if direction == "upload" and origin != "server":
                return
            mbps = self._throughput(measurement, direction)
            elapsed_us = self._number(
                (measurement.get("AppInfo") or {}).get("ElapsedTime")
                or (measurement.get("TCPInfo") or {}).get("ElapsedTime")
            )
            elapsed = elapsed_us / 1_000_000.0
            percent = min(100.0, elapsed / 10.0 * 100.0)
            if progress is not None and mbps > 0:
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
            tcp = measurement.get("TCPInfo") or {}
            min_rtt = self._number(tcp.get("MinRTT")) / 1000.0
            if progress is not None and min_rtt > 0:
                progress.update(
                    f"measuring-{direction}",
                    f"Measuring {direction} at {mbps:.1f} Mbps",
                    None,
                    provider=self.provider_id,
                    target=server.selection_name,
                    direction=direction,
                    latency=round(min_rtt, 2),
                )

        events = stream_json_lines(
            self._command(server, engine["style"]),
            75,
            "NDT7",
            report,
        )
        if summary is None:
            for event in reversed(events):
                candidate, candidate_style = self._summary(event)
                if candidate is not None:
                    summary = candidate
                    summary_style = candidate_style
                    break
        if summary is None:
            raise ProviderUnavailableError("The NDT7 engine returned no final summary")
        download = self._subtest_value(summary, "download", "Throughput")
        upload = self._subtest_value(summary, "upload", "Throughput")
        latency_values = [
            self._subtest_value(summary, direction, "Latency")
            for direction in ("download", "upload")
        ]
        latency_values = [value for value in latency_values if value > 0]
        latency = min(latency_values) if latency_values else 0.0
        warnings = [
            "NDT7 uses one TCP stream and may under-measure multi-gigabit links.",
            "M-Lab publishes NDT7 measurement results and the client IP under CC0.",
        ]
        server_fqdn = str(summary.get("ServerFQDN", self._host(server)))
        client_ip = str(summary.get("ClientIP", ""))
        return SpeedResult(
            provider=self.provider_id,
            timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            client_ip=client_ip,
            server=server,
            latency=latency,
            jitter=None,
            download=download,
            upload=upload,
            latency_method="tcp-min-rtt",
            jitter_method="not-supplied",
            engine=f"ndt7-{summary_style}",
            warnings=warnings,
            client_metadata={"ip": client_ip} if client_ip else {},
            server_metadata={
                "id": server.server_id,
                "name": server.selection_name,
                "fqdn": server_fqdn,
                "ip": str(summary.get("ServerIP", "")),
                "location": server.location,
                "country": server.country,
            },
            network_metadata={
                "protocol": "NDT7 over TLS WebSocket / TCP",
                "streams": 1,
                "retransmissionPercent": {
                    direction: self._subtest_value(
                        summary, direction, "Retransmission"
                    )
                    for direction in ("download", "upload")
                },
                "publication": "M-Lab CC0",
            },
        )
