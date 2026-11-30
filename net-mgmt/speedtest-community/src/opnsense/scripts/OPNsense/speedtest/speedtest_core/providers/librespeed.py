# Copyright (C) 2026
# SPDX-License-Identifier: BSD-2-Clause

import datetime
import json
import time
from typing import Dict, List
from urllib.parse import urlsplit

from .base import ProviderAdapter
from ..config import Settings, normalize_http_url
from ..errors import ProviderUnavailableError
from ..http import (
    endpoint,
    fetch_json,
    measure_http_latency,
    open_request,
    timed_download,
    timed_upload,
    with_query,
)
from ..models import ProbeResult, Server, SpeedResult


class LibreSpeedAdapter(ProviderAdapter):
    provider_id = "librespeed"
    label = "LibreSpeed"
    capabilities = ("download", "upload", "latency", "jitter")
    profile = {
        "operator": "LibreSpeed community",
        "since": "Web project repository established in 2016; first release in 2017",
        "website": "https://librespeed.org/",
        "source": "https://github.com/librespeed/speedtest",
        "privacy": "https://librespeed.org/",
        "terms": "https://github.com/librespeed/speedtest/blob/master/README.md",
        "license": "LGPL-3.0",
        "discovery": "Official public server JSON or operator-managed custom endpoint",
        "data": (
            "The selected LibreSpeed backend sees the client IP and HTTP request "
            "metadata. Results and optional ISP/geo data are provider/backend "
            "dependent and stay local unless that backend separately stores them."
        ),
        "trust": (
            "Open protocol and self-hostable server. The plugin does not enable "
            "telemetry/sharing; quality and logging practices depend on the "
            "specific sponsor-operated endpoint."
        ),
    }

    def status(self, settings: Settings) -> Dict:
        return {
            "id": self.provider_id,
            "label": self.label,
            "enabled": settings.providers[self.provider_id],
            "available": True,
            "client": "standard-library",
            "message": "OPNsense standard-library transfer engine",
            "supportsCustomServers": True,
            "supportsPublicDiscovery": True,
            "capabilities": list(self.capabilities),
            "website": "https://librespeed.org/",
            "protocol": "HTTP",
        }

    @staticmethod
    def _server_from_payload(payload: Dict) -> Server:
        base_url = normalize_http_url(str(payload.get("server", "")))
        if not base_url:
            raise ValueError("HTTP measurement target is missing a valid base URL")
        return Server(
            provider="librespeed",
            name=str(payload.get("name") or "LibreSpeed server"),
            server_id=str(payload.get("id") or urlsplit(base_url).hostname or base_url),
            location=str(payload.get("location", "")),
            country=str(payload.get("country", "")),
            base_url=base_url,
            download_path=str(payload.get("dlURL") or "backend/garbage.php"),
            upload_path=str(payload.get("ulURL") or "backend/empty.php"),
            ping_path=str(payload.get("pingURL") or "backend/empty.php"),
            ip_path=str(payload.get("getIpURL") or "backend/getIP.php"),
            source="public",
            metadata={
                "sponsor": str(payload.get("sponsorName", "")),
                "sponsorUrl": str(payload.get("sponsorURL", "")),
            },
        )

    def discover(self, settings: Settings) -> List[Server]:
        try:
            payload = fetch_json(settings.librespeed_list_url, settings.probe_timeout * 3)
        except Exception as exc:
            raise ProviderUnavailableError(f"HTTP target discovery failed: {exc}") from exc
        if not isinstance(payload, list):
            raise ProviderUnavailableError("The HTTP target list did not return a JSON array")
        servers = []
        for item in payload:
            if not isinstance(item, dict):
                continue
            try:
                servers.append(self._server_from_payload(item))
            except ValueError:
                continue
        if not servers:
            raise ProviderUnavailableError("The HTTP target list contained no usable targets")
        return servers

    @staticmethod
    def _prepare(server: Server) -> Server:
        server.base_url = normalize_http_url(server.base_url)
        if not server.base_url:
            raise ProviderUnavailableError("The HTTP measurement target URL is invalid")
        server.download_path = server.download_path or "backend/garbage.php"
        server.upload_path = server.upload_path or "backend/empty.php"
        server.ping_path = server.ping_path or "backend/empty.php"
        server.ip_path = server.ip_path or "backend/getIP.php"
        return server

    def probe(self, server: Server, settings: Settings, progress=None) -> ProbeResult:
        try:
            server = self._prepare(server)
            latency, jitter, samples = measure_http_latency(
                endpoint(server.base_url, server.ping_path),
                settings.ping_samples,
                settings.probe_timeout,
            )
            return ProbeResult(
                server=server,
                latency=latency,
                jitter=jitter,
                samples=samples,
                score=latency + jitter * 0.25,
            )
        except Exception as exc:
            return ProbeResult(server=server, error=str(exc))

    def _client_info(self, server: Server, settings: Settings):
        if not server.ip_path:
            return "", {}, []
        try:
            url = with_query(endpoint(server.base_url, server.ip_path), isp="true", r=time.time_ns())
            with open_request(url, settings.probe_timeout) as response:
                text = response.read(16384).decode("utf-8", "replace")
            try:
                payload = json.loads(text)
                if isinstance(payload, dict):
                    client_ip = str(payload.get("processedString") or payload.get("ip") or "")
                    raw = payload.get("rawIspInfo")
                    metadata = dict(raw) if isinstance(raw, dict) else {}
                    processed = str(payload.get("processedString") or "")
                    parsed_ip = client_ip.split(" - ", 1)[0].strip()
                    if parsed_ip:
                        metadata["ip"] = parsed_ip
                    if processed:
                        metadata["processedString"] = processed
                    return parsed_ip, metadata, []
            except json.JSONDecodeError:
                pass
            parsed_ip = text.strip().split(" - ", 1)[0][:128]
            return parsed_ip, {"ip": parsed_ip, "processedString": text.strip()}, []
        except Exception as exc:
            return "", {}, [f"Client IP lookup failed: {exc}"]

    def run(self, server: Server, settings: Settings, progress=None) -> SpeedResult:
        server = self._prepare(server)
        probe = self.probe(server, settings)
        if probe.error:
            raise ProviderUnavailableError(f"HTTP target latency probe failed: {probe.error}")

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
                download_url, ckSize=32, r=f"{time.time_ns()}-{stream}"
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
        client_ip, client_metadata, client_warnings = self._client_info(server, settings)
        return SpeedResult(
            provider="librespeed",
            timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            client_ip=client_ip,
            server=server,
            latency=probe.latency,
            jitter=probe.jitter,
            download=download,
            upload=upload,
            engine="standard-library",
            warnings=download_warnings + upload_warnings + client_warnings,
            client_metadata=client_metadata,
            server_metadata={
                "id": server.server_id,
                "name": server.selection_name,
                "baseUrl": server.base_url,
                "location": server.location,
                "country": server.country,
                "sponsor": server.metadata.get("sponsor", ""),
            },
            network_metadata={
                "protocol": "HTTP",
                "transferEngine": "standard-library",
            },
        )
