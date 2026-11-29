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


class ProviderAdapter(ABC):
    provider_id = ""
    label = ""
    supports_discovery = True
    requires_consent = False
    capabilities = ()
    profile = {}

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
