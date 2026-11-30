# Copyright (C) 2026
# SPDX-License-Identifier: BSD-2-Clause

from .cloudflare import CloudflareAdapter
from .iperf3 import Iperf3Adapter
from .librespeed import LibreSpeedAdapter
from .ndt7 import Ndt7Adapter
from .ookla import OoklaAdapter


def provider_adapters():
    return {
        "cloudflare": CloudflareAdapter(),
        "librespeed": LibreSpeedAdapter(),
        "ookla": OoklaAdapter(),
        "ndt7": Ndt7Adapter(),
        "iperf3": Iperf3Adapter(),
    }
