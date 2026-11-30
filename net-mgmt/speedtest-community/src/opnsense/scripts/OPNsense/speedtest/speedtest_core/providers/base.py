# Copyright (C) 2026
# SPDX-License-Identifier: BSD-2-Clause

import os
from abc import ABC, abstractmethod
from typing import Dict, List

from ..config import Settings
from ..models import ProbeResult, Server, SpeedResult


DEFAULT_MANAGED_PACKAGE_DIR = "/var/db/speedtest/managed-packages"


def package_managed_by_plugin(package: str) -> bool:
    directory = os.environ.get(
        "OPNSENSE_SPEEDTEST_MANAGED_PACKAGES",
        DEFAULT_MANAGED_PACKAGE_DIR,
    )
    return os.path.isfile(os.path.join(directory, package))


def transfer_progress_callback(progress, provider: str, target: str):
    def report(direction, mbps, elapsed, percent):
        if progress is None:
            return
        progress.sample(direction, mbps, elapsed, percent)
        progress.update(
            f"measuring-{direction}",
            f"Measuring {direction} at {mbps:.1f} Mbps",
            (48 + percent * 0.24) if direction == "download" else (72 + percent * 0.2),
            provider=provider,
            target=target,
            direction=direction,
            currentMbps=round(mbps, 2),
        )

    return report


class ProviderAdapter(ABC):
    provider_id = ""
    label = ""
    supports_discovery = True
    requires_consent = False
    capabilities = ()
    profile = {}
    runtime_dependency = {}

    def dependency_status(self, provider_status: Dict) -> Dict:
        dependency = dict(self.runtime_dependency)
        if not dependency or not dependency.get("package"):
            return {}
        package = dependency["package"]
        # A detected client can be installed even when consent blocks the provider.
        available = bool(provider_status.get("client"))
        required = bool(provider_status.get("enabled"))
        managed = package_managed_by_plugin(package)
        dependency.update(
            {
                "required": required,
                "available": available,
                "managed": managed,
                "installProvider": self.provider_id,
                "installRequired": required and not available,
                "inUse": False,
                "removeAllowed": False,
            }
        )
        return dependency

    def with_dependency_status(self, provider_status: Dict) -> Dict:
        dependency = self.dependency_status(provider_status)
        provider_status["dependency"] = dependency
        if dependency:
            provider_status["optionalPackage"] = dependency["package"]
            provider_status["optionalManaged"] = dependency["managed"]
            provider_status["installProvider"] = dependency["installProvider"]
        return provider_status

    @abstractmethod
    def status(self, settings: Settings) -> Dict:
        raise NotImplementedError

    @abstractmethod
    def discover(self, settings: Settings) -> List[Server]:
        raise NotImplementedError

    @abstractmethod
    def probe(self, server: Server, settings: Settings, progress=None) -> ProbeResult:
        raise NotImplementedError

    @abstractmethod
    def run(self, server: Server, settings: Settings, progress=None) -> SpeedResult:
        raise NotImplementedError
