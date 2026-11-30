#!/usr/local/bin/python3
# Copyright (C) 2026
# SPDX-License-Identifier: BSD-2-Clause

"""Run the configured number of automatic Speedtest measurements."""

import json
import os
import signal
import subprocess
import sys
import syslog
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict


SCRIPT = Path(
    os.environ.get(
        "OPNSENSE_SPEEDTEST_SCRIPT",
        "/usr/local/opnsense/scripts/OPNsense/speedtest/opn_speedtest.py",
    )
)
CONFIG = Path(
    os.environ.get("OPNSENSE_SPEEDTEST_CONFIG", "/conf/config.xml")
)
PAUSE_SECONDS = 10


def measurement_count(config_path: Path = CONFIG) -> int:
    try:
        root = ET.parse(config_path).getroot()
        for path in ("./OPNsense/speedtest/shaper/multiple", "./opnsense/OPNsense/speedtest/shaper/multiple"):
            node = root.find(path)
            if node is not None:
                return max(1, min(5, int((node.text or "").strip())))
    except (OSError, ET.ParseError, TypeError, ValueError):
        pass
    return 3


def run_measurement() -> Dict:
    try:
        process = subprocess.Popen(
            [sys.executable, str(SCRIPT), "run", "auto", "auto"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        try:
            stdout, stderr = process.communicate(timeout=360)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                process.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.communicate()
            return {"error": "Automatic Speedtest timed out after 360 seconds"}
    except OSError as exc:
        return {"error": f"Could not start automatic Speedtest: {exc}"}
    try:
        payload = json.loads(stdout.strip())
    except json.JSONDecodeError:
        detail = stderr.strip() or stdout.strip()
        return {"error": detail or "No response from Speedtest"}
    return payload if isinstance(payload, dict) else {"error": "Invalid Speedtest response"}


def run() -> Dict:
    count = measurement_count()
    results = []
    errors = []
    syslog.openlog("speedtest", 0, syslog.LOG_LOCAL4)
    for index in range(count):
        if index:
            time.sleep(PAUSE_SECONDS)
        payload = run_measurement()
        if payload.get("error"):
            errors.append(payload["error"])
            syslog.syslog(
                syslog.LOG_ERR,
                f"scheduled measurement {index + 1}/{count} failed: {payload['error']}",
            )
            continue
        results.append(payload)
        syslog.syslog(
            syslog.LOG_INFO,
            "scheduled measurement "
            f"{index + 1}/{count} complete: "
            f"{payload.get('download', 0)} Mbps down, "
            f"{payload.get('upload', 0)} Mbps up",
        )
    output = {
        "status": "ok" if results else "error",
        "attempted": count,
        "completed": len(results),
        "errors": errors,
        "provider": results[-1].get("provider") if results else "",
        "download": max((float(result.get("download", 0)) for result in results), default=0),
        "upload": max((float(result.get("upload", 0)) for result in results), default=0),
        "timestamp": int(time.time()),
    }
    if not results:
        output["error"] = errors[-1] if errors else "No scheduled measurement completed"
    return output


def main() -> None:
    try:
        payload = run() if len(sys.argv) < 2 or sys.argv[1].lower() == "run" else {
            "error": f"Unknown scheduled Speedtest command: {sys.argv[1]}"
        }
    except Exception as exc:
        payload = {"error": f"Scheduled Speedtest failed: {type(exc).__name__}: {exc}"}
    print(json.dumps(payload, separators=(",", ":")))


if __name__ == "__main__":
    main()
