# Copyright (C) 2026
# SPDX-License-Identifier: BSD-2-Clause

import datetime
import statistics
import time
from typing import Dict, List
from .base import ProviderAdapter
from ..config import Settings, normalize_http_url
from ..errors import ProviderUnavailableError
from ..http import (
    endpoint,
    measure_http_latency,
    open_request,
    timed_download,
    timed_upload,
    with_query,
)
from ..models import ProbeResult, Server, SpeedResult


class CloudflareAdapter(ProviderAdapter):
    provider_id = "cloudflare"
    label = "Cloudflare"
    capabilities = ("download", "upload", "latency", "jitter")
    profile = {
        "operator": "Cloudflare, Inc.",
        "since": "Cloudflare Speed Test launched in 2020",
        "website": "https://speed.cloudflare.com/",
        "source": "https://github.com/cloudflare/speedtest",
        "privacy": "https://www.cloudflare.com/privacypolicy/",
        "terms": "https://www.cloudflare.com/website-terms/",
        "license": "Cloudflare service terms; browser library is MIT",
        "discovery": "DNS-routed global edge; no volatile target list",
        "data": (
            "Cloudflare estimates ASN and location from the IP, truncates IPv4 "
            "to /24 and IPv6 to /48, and shares anonymized measurement data with "
            "partners. A test can consume up to 200 MB; this adapter does not call "
            "the browser result-sharing endpoint."
        ),
        "trust": (
            "Global commercial network with public methodology. /__down and /__up "
            "are not documented as a versioned API, and automated non-browser use "
            "is not explicitly permitted in the terms reviewed."
        ),
    }

    def status(self, settings: Settings) -> Dict:
        return {
            "id": self.provider_id,
            "label": self.label,
            "enabled": settings.providers[self.provider_id],
            "available": True,
            "client": "edge-http",
            "message": "OPNsense standard-library edge HTTP engine",
            "supportsCustomServers": True,
            "supportsPublicDiscovery": True,
            "capabilities": list(self.capabilities),
            "website": "https://speed.cloudflare.com/",
            "protocol": "Edge HTTP",
        }

    def discover(self, settings: Settings) -> List[Server]:
        base_url = normalize_http_url(settings.cloudflare_base_url)
        if not base_url:
            raise ProviderUnavailableError("The automatic edge base URL is invalid")
        return [
            Server(
                provider="cloudflare",
                server_id="edge",
                name="Automatic global edge",
                location="Global / DNS-routed",
                country="",
                base_url=base_url,
                download_path="__down",
                upload_path="__up",
                ping_path="__down",
                source="public",
            )
        ]

    @staticmethod
    def _prepare(server: Server, settings: Settings) -> Server:
        server.base_url = normalize_http_url(server.base_url, settings.cloudflare_base_url)
        if not server.base_url:
            raise ProviderUnavailableError("The edge target URL is invalid")
        server.download_path = server.download_path or "__down"
        server.upload_path = server.upload_path or "__up"
        server.ping_path = server.ping_path or "__down"
        return server

    def probe(self, server: Server, settings: Settings, progress=None) -> ProbeResult:
        try:
            server = self._prepare(server, settings)
            timings = []
            errors = []
            url = with_query(endpoint(server.base_url, server.ping_path), bytes=0)
            for _ in range(settings.ping_samples):
                for _attempt in range(2):
                    try:
                        _latency, _jitter, sample = measure_http_latency(
                            url,
                            1,
                            settings.probe_timeout,
                        )
                        timings.extend(sample)
                        break
                    except Exception as exc:
                        errors.append(str(exc))
            if not timings:
                raise ProviderUnavailableError(
                    errors[-1] if errors else "No latency samples were returned"
                )
            latency = statistics.median(timings)
            jitter = (
                statistics.mean(
                    abs(current - previous)
                    for previous, current in zip(timings, timings[1:])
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
        except Exception as exc:
            return ProbeResult(server=server, error=str(exc))

    @staticmethod
    def _client_info(server: Server, settings: Settings):
        try:
            with open_request(endpoint(server.base_url, "cdn-cgi/trace"), settings.probe_timeout) as response:
                trace = response.read(16384).decode("utf-8", "replace")
            values = {}
            for line in trace.splitlines():
                if "=" in line:
                    key, value = line.split("=", 1)
                    values[key] = value
            return values, []
        except Exception as exc:
            return {}, [f"Edge client metadata lookup failed: {exc}"]

    def run(self, server: Server, settings: Settings, progress=None) -> SpeedResult:
        server = self._prepare(server, settings)
        probe = self.probe(server, settings)
        if probe.error:
            raise ProviderUnavailableError(f"Edge latency probe failed: {probe.error}")
        download_url = endpoint(server.base_url, server.download_path)
        upload_url = endpoint(server.base_url, server.upload_path)
        def report_transfer(direction, mbps, elapsed, percent):
            if progress is not None:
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

        download, download_warnings = timed_download(
            lambda stream: with_query(
                download_url, bytes=25_000_000, r=f"{time.time_ns()}-{stream}"
            ),
            settings.test_duration,
            settings.transfer_streams,
            settings.probe_timeout,
            report_transfer,
        )
        upload, upload_warnings = timed_upload(
            lambda stream: with_query(upload_url, r=f"{time.time_ns()}-{stream}"),
            settings.test_duration,
            settings.transfer_streams,
            settings.probe_timeout,
            report_transfer,
        )
        client_metadata, client_warnings = self._client_info(server, settings)
        client_ip = str(client_metadata.get("ip", ""))
        colo = str(client_metadata.get("colo", ""))
        if colo and "DNS-routed" in server.location:
            server.location = f"Global / edge {colo}"
        return SpeedResult(
            provider="cloudflare",
            timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            client_ip=client_ip,
            server=server,
            latency=probe.latency,
            jitter=probe.jitter,
            download=download,
            upload=upload,
            packet_loss=None,
            packet_loss_method="",
            engine="standard-library",
            warnings=download_warnings + upload_warnings + client_warnings,
            client_metadata=client_metadata,
            server_metadata={
                "id": server.server_id,
                "name": server.selection_name,
                "baseUrl": server.base_url,
                "location": server.location,
                "colo": colo,
            },
            network_metadata={
                "protocol": "HTTP",
                "transferEngine": "standard-library",
                "edge": dict(client_metadata),
            },
        )
