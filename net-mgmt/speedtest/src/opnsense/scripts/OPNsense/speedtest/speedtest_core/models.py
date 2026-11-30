# Copyright (C) 2026
# SPDX-License-Identifier: BSD-2-Clause

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List


PROVIDER_LABELS = {
    "cloudflare": "Cloudflare",
    "librespeed": "LibreSpeed",
    "ookla": "Speedtest.net (Ookla)",
    "ndt7": "M-Lab NDT7",
    "iperf3": "iperf3",
}


@dataclass
class Server:
    provider: str
    name: str
    server_id: str = ""
    uuid: str = ""
    location: str = ""
    country: str = ""
    base_url: str = ""
    host: str = ""
    port: int = 0
    download_path: str = ""
    upload_path: str = ""
    ping_path: str = ""
    ip_path: str = ""
    protocol: str = "tcp"
    bandwidth: int = 0
    source: str = "public"
    enabled: bool = True
    available: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def key(self) -> str:
        endpoint = f"{self.host}:{self.port}" if self.host and self.port else self.host
        identifier = self.server_id or self.base_url.rstrip("/") or endpoint or self.uuid
        return "|".join((self.provider, identifier))

    @property
    def selection_name(self) -> str:
        suffix = self.location.strip()
        return self.name if not suffix or suffix in self.name else f"{self.name}, {suffix}"

    def as_dict(self) -> Dict[str, Any]:
        payload = asdict(self)
        payload["providerLabel"] = PROVIDER_LABELS.get(self.provider, self.provider)
        payload["selectionName"] = self.selection_name
        return payload


@dataclass
class ProbeResult:
    server: Server
    latency: float = 0.0
    jitter: Any = 0.0
    samples: List[float] = field(default_factory=list)
    score: float = float("inf")
    error: str = ""
    selection_score: Any = None
    selection_factors: Dict[str, Any] = field(default_factory=dict)
    route: Dict[str, Any] = field(default_factory=dict)

    @property
    def succeeded(self) -> bool:
        return not self.error and bool(self.samples)

    def as_dict(self) -> Dict[str, Any]:
        return {
            "provider": self.server.provider,
            "providerLabel": PROVIDER_LABELS.get(self.server.provider, self.server.provider),
            "serverId": self.server.server_id,
            "serverUuid": self.server.uuid,
            "server": self.server.selection_name,
            "latency": round(self.latency, 2) if self.succeeded else None,
            "jitter": round(self.jitter, 2) if self.succeeded else None,
            "sampleCount": len(self.samples),
            "score": round(self.score, 2) if self.succeeded else None,
            "selectionScore": (
                round(self.selection_score, 4)
                if self.selection_score is not None
                else None
            ),
            "selectionFactors": self.selection_factors,
            "route": self.route,
            "error": self.error,
        }


@dataclass
class SpeedResult:
    provider: str
    timestamp: str
    client_ip: str
    server: Server
    latency: float
    download: float
    upload: float
    server_id_output: Any = None
    link: str = ""
    jitter: float = 0.0
    packet_loss: Any = None
    packet_loss_method: str = ""
    loaded_latency: float = 0.0
    engine: str = ""
    warnings: List[str] = field(default_factory=list)
    client_metadata: Dict[str, Any] = field(default_factory=dict)
    server_metadata: Dict[str, Any] = field(default_factory=dict)
    network_metadata: Dict[str, Any] = field(default_factory=dict)
    samples: List[Dict[str, Any]] = field(default_factory=list)
    latency_method: str = ""
    jitter_method: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "provider": self.provider,
            "providerLabel": PROVIDER_LABELS.get(self.provider, self.provider),
            "clientip": self.client_ip,
            "client": dict(self.client_metadata, ip=self.client_ip or self.client_metadata.get("ip", "")),
            "serverid": (
                self.server.server_id if self.server_id_output is None else self.server_id_output
            ),
            "serveruuid": self.server.uuid,
            "servername": self.server.selection_name,
            "country": self.server.country,
            "location": self.server.location,
            "latency": round(self.latency, 2),
            "jitter": round(self.jitter, 2) if self.jitter is not None else None,
            "packetLoss": self.packet_loss,
            "packetLossMeasured": self.packet_loss is not None,
            "packetLossMethod": self.packet_loss_method,
            "loadedLatency": round(self.loaded_latency, 2),
            "latencyMethod": self.latency_method,
            "jitterMethod": self.jitter_method,
            "download": round(self.download, 2),
            "upload": round(self.upload, 2),
            "link": self.link,
            "engine": self.engine,
            "warnings": self.warnings,
            "serverDetails": self.server_metadata
            or {
                "id": self.server.server_id,
                "name": self.server.selection_name,
                "location": self.server.location,
                "country": self.server.country,
            },
            "network": self.network_metadata,
            "samples": self.samples,
        }
