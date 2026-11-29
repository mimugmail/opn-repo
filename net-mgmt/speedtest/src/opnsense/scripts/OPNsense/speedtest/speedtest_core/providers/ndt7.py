# Copyright (C) 2026
# SPDX-License-Identifier: BSD-2-Clause

import datetime
import json
import os
import select
import socket
import statistics
import time
import urllib.error
from typing import Dict, List
from urllib.parse import urlencode, urlsplit

from .base import ProviderAdapter
from ..config import Settings
from ..errors import ProviderUnavailableError
from ..http import fetch_json
from ..models import ProbeResult, Server, SpeedResult
from ..websocket import WebSocket, WebSocketClosed, WebSocketError


NDT7_SUBPROTOCOL = "net.measurementlab.ndt.v7"
NDT7_DURATION = 10.0
NDT7_HARD_TIMEOUT = 13.0


class Ndt7Adapter(ProviderAdapter):
    provider_id = "ndt7"
    label = "M-Lab NDT7"
    requires_consent = True
    capabilities = ("download", "upload", "latency")
    profile = {
        "operator": "Measurement Lab (M-Lab)",
        "since": "M-Lab established in 2009; ndt7 data collected since 2020",
        "website": "https://www.measurementlab.net/tests/ndt/",
        "source": "https://github.com/m-lab/ndt-server",
        "privacy": "https://www.measurementlab.net/privacy/",
        "terms": "https://www.measurementlab.net/aup/",
        "license": "Open NDT7 protocol and Apache-2.0 server/client references",
        "discovery": "M-Lab Locate v2; short-lived URLs resolved for every run",
        "data": (
            "M-Lab collects and indefinitely publishes measurement data and the "
            "client/router IP under CC0. It recommends no more than four automated "
            "tests per day. Raw test data and connection metadata may be archived."
        ),
        "trust": (
            "Research-oriented open infrastructure; publication is the default "
            "provider contract and therefore requires explicit operator consent."
        ),
    }

    def status(self, settings: Settings) -> Dict:
        consented = settings.ndt7_consent
        return {
            "id": self.provider_id,
            "label": self.label,
            "enabled": settings.providers[self.provider_id] and consented,
            "available": consented,
            "client": "opnsense-python",
            "message": (
                "OPNsense standard-library NDT7 client"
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

    def _locate_records(self, settings: Settings):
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
        return records

    def discover(self, settings: Settings) -> List[Server]:
        servers = []
        for record in self._locate_records(settings):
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

    def _service_url(self, settings: Settings, host: str, direction: str) -> str:
        for record in self._locate_records(settings):
            if str(record.get("hostname") or "") != host:
                continue
            urls = record.get("urls") or {}
            url = urls.get(f"wss:///ndt/v7/{direction}") or urls.get(
                f"ws:///ndt/v7/{direction}"
            )
            if url:
                return str(url)
        raise ProviderUnavailableError(
            f"M-Lab Locate did not return a fresh {direction} URL for {host}"
        )

    @staticmethod
    def _number(value):
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _address_ip(value: str) -> str:
        value = str(value or "")
        if value.startswith("[") and "]" in value:
            return value[1:value.index("]")]
        if value.count(":") == 1:
            host, port = value.rsplit(":", 1)
            if port.isdigit():
                return host
        return value

    def _measurement_metrics(
        self,
        payload: dict,
        direction: str,
        client_bytes: int,
        elapsed: float,
    ):
        tcp = payload.get("TCPInfo") or {}
        connection = payload.get("ConnectionInfo") or {}
        server_bytes = self._number(tcp.get("BytesReceived"))
        server_elapsed = self._number(tcp.get("ElapsedTime")) / 1_000_000.0
        if direction == "download":
            mbps = client_bytes * 8.0 / elapsed / 1_000_000.0 if elapsed > 0 else 0.0
            bytes_sent = self._number(tcp.get("BytesSent"))
            bytes_retrans = self._number(tcp.get("BytesRetrans"))
        else:
            mbps = (
                server_bytes * 8.0 / server_elapsed / 1_000_000.0
                if server_elapsed > 0
                else client_bytes * 8.0 / elapsed / 1_000_000.0
                if elapsed > 0
                else 0.0
            )
            bytes_sent = 0.0
            bytes_retrans = 0.0
        return {
            "mbps": max(0.0, mbps),
            "minRtt": self._number(tcp.get("MinRTT")) / 1000.0,
            "retransmissionPercent": (
                bytes_retrans / bytes_sent * 100.0 if bytes_sent > 0 else None
            ),
            "clientIp": self._address_ip(str(connection.get("Client", ""))),
            "serverIp": self._address_ip(str(connection.get("Server", ""))),
            "uuid": str(connection.get("UUID", "")),
        }

    def _run_direction(
        self,
        server: Server,
        settings: Settings,
        direction: str,
        progress=None,
    ):
        host = self._host(server)
        url = self._service_url(settings, host, direction)
        try:
            connection = WebSocket.connect(
                url,
                max(5.0, float(settings.probe_timeout)),
                NDT7_SUBPROTOCOL,
            )
        except (OSError, WebSocketError) as exc:
            raise ProviderUnavailableError(
                f"NDT7 {direction} connection failed: {exc}"
            ) from exc
        started = time.monotonic()
        deadline = started + NDT7_HARD_TIMEOUT
        client_bytes = 0
        last_report = started
        metrics = {
            "mbps": 0.0,
            "minRtt": 0.0,
            "retransmissionPercent": None,
            "clientIp": "",
            "serverIp": "",
            "uuid": "",
        }
        termination_warning = ""
        payload = os.urandom(8 * 1024)
        next_payload_resize = started + 1.0
        try:
            while time.monotonic() < deadline:
                elapsed = max(0.0, time.monotonic() - started)
                connection.settimeout(
                    min(1.0, max(0.05, deadline - time.monotonic()))
                )
                readable = True
                if direction == "upload":
                    if (
                        time.monotonic() >= next_payload_resize
                        and len(payload) < 64 * 1024
                        and elapsed > 0
                        and client_bytes * 8.0 / elapsed / 1_000_000.0 > 100.0
                    ):
                        payload = os.urandom(min(64 * 1024, len(payload) * 2))
                        next_payload_resize = time.monotonic() + 1.0
                    connection.send_binary(payload)
                    client_bytes += len(payload)
                    readable = (
                        connection.pending() > 0
                        or bool(select.select([connection], [], [], 0.002)[0])
                    )
                if readable:
                    opcode, frame = connection.receive()
                    if direction == "download" and opcode == 0x2:
                        client_bytes += len(frame)
                    elif direction == "upload" and opcode == 0x2:
                        raise WebSocketError(
                            "NDT7 server sent unexpected binary data during upload"
                        )
                    elif opcode == 0x1:
                        try:
                            measurement = json.loads(frame.decode("utf-8"))
                        except (UnicodeDecodeError, json.JSONDecodeError):
                            measurement = None
                        if isinstance(measurement, dict):
                            current = self._measurement_metrics(
                                measurement,
                                direction,
                                client_bytes,
                                elapsed,
                            )
                            for key, value in current.items():
                                if (
                                    value not in ("", None)
                                    and (value != 0 or key == "retransmissionPercent")
                                ):
                                    metrics[key] = value
                if time.monotonic() - last_report >= 0.2 and progress is not None:
                    last_report = time.monotonic()
                    current = self._measurement_metrics(
                        {},
                        direction,
                        client_bytes,
                        elapsed,
                    )
                    mbps = metrics["mbps"] or current["mbps"]
                    percent = min(100.0, elapsed / NDT7_DURATION * 100.0)
                    progress.sample(direction, mbps, elapsed, percent)
                    details = {
                        "provider": self.provider_id,
                        "target": server.selection_name,
                        "direction": direction,
                        "currentMbps": round(mbps, 2),
                    }
                    if metrics["minRtt"] > 0:
                        details["latency"] = round(metrics["minRtt"], 2)
                    progress.update(
                        f"measuring-{direction}",
                        f"Measuring {direction} at {mbps:.1f} Mbps",
                        (48 + percent * 0.24)
                        if direction == "download"
                        else (72 + percent * 0.2),
                        **details,
                    )
        except WebSocketClosed:
            pass
        except (OSError, socket.timeout, WebSocketError) as exc:
            if client_bytes == 0 and metrics["mbps"] <= 0:
                raise ProviderUnavailableError(
                    f"NDT7 {direction} transfer failed: {exc}"
                ) from exc
            termination_warning = f"NDT7 {direction} ended with a transport warning: {exc}"
        finally:
            connection.close()
        if client_bytes == 0 and metrics["mbps"] <= 0:
            raise ProviderUnavailableError(
                f"NDT7 {direction} transfer returned no usable data"
            )
        final_elapsed = max(0.001, min(time.monotonic() - started, NDT7_DURATION))
        final = self._measurement_metrics({}, direction, client_bytes, final_elapsed)
        if progress is not None:
            final_mbps = metrics["mbps"] or final["mbps"]
            progress.sample(direction, final_mbps, final_elapsed, 100.0)
            final_details = {
                "provider": self.provider_id,
                "target": server.selection_name,
                "direction": direction,
                "currentMbps": round(final_mbps, 2),
            }
            if metrics["minRtt"] > 0:
                final_details["latency"] = round(metrics["minRtt"], 2)
            progress.update(
                f"measuring-{direction}",
                f"Measuring {direction} at {final_mbps:.1f} Mbps",
                72 if direction == "download" else 92,
                **final_details,
            )
        return {
            "mbps": metrics["mbps"] or final["mbps"],
            "minRtt": metrics["minRtt"],
            "retransmissionPercent": metrics["retransmissionPercent"],
            "clientIp": metrics["clientIp"],
            "serverIp": metrics["serverIp"],
            "uuid": metrics["uuid"],
            "warning": termination_warning,
        }

    def run(self, server: Server, settings: Settings, progress=None) -> SpeedResult:
        if not settings.ndt7_consent:
            raise ProviderUnavailableError("M-Lab NDT7 consent is required")
        download = self._run_direction(server, settings, "download", progress)
        upload = self._run_direction(server, settings, "upload", progress)
        latency_values = [
            value
            for value in (download["minRtt"], upload["minRtt"])
            if value > 0
        ]
        latency_method = "tcp-min-rtt"
        if latency_values:
            latency = min(latency_values)
        else:
            probe = self.probe(server, settings)
            latency = probe.latency if probe.succeeded else 0.0
            latency_method = "tcp-connect"
        client_ip = download["clientIp"] or upload["clientIp"]
        server_ip = download["serverIp"] or upload["serverIp"]
        warnings = [
            "NDT7 uses one TCP stream and may under-measure multi-gigabit links.",
            "M-Lab publishes NDT7 measurement results and the client IP under CC0.",
        ]
        warnings.extend(
            result["warning"]
            for result in (download, upload)
            if result.get("warning")
        )
        return SpeedResult(
            provider=self.provider_id,
            timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            client_ip=client_ip,
            server=server,
            latency=latency,
            jitter=None,
            download=download["mbps"],
            upload=upload["mbps"],
            latency_method=latency_method,
            jitter_method="not-supplied",
            engine="opnsense-python-websocket",
            warnings=warnings,
            client_metadata={"ip": client_ip} if client_ip else {},
            server_metadata={
                "id": server.server_id,
                "name": server.selection_name,
                "fqdn": self._host(server),
                "ip": server_ip,
                "location": server.location,
                "country": server.country,
            },
            network_metadata={
                "protocol": "NDT7 over TLS WebSocket / TCP",
                "streams": 1,
                "downloadUuid": download["uuid"],
                "uploadUuid": upload["uuid"],
                "retransmissionPercent": {
                    "download": download["retransmissionPercent"],
                    "upload": None,
                },
                "publication": "M-Lab CC0",
            },
        )
