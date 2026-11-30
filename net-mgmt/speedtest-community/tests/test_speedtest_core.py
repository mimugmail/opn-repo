# Copyright (C) 2026
# SPDX-License-Identifier: BSD-2-Clause

import base64
import csv
import hashlib
import io
import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from urllib.error import URLError


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_ROOT = PLUGIN_ROOT / "src/opnsense/scripts/OPNsense/speedtest"
sys.path.insert(0, str(SCRIPT_ROOT))

import speedtest_core.history as history  # noqa: E402
import speedtest_core.http as speedtest_http  # noqa: E402
import scheduled  # noqa: E402
from speedtest_core.config import Settings, load_settings, normalize_http_url  # noqa: E402
from speedtest_core.errors import ProviderUnavailableError, SpeedtestError  # noqa: E402
from speedtest_core.history import FIELDS, append_result, clear_history, read_log  # noqa: E402
from speedtest_core.models import PROVIDER_LABELS, ProbeResult, Server, SpeedResult  # noqa: E402
from speedtest_core.network import measurement_route  # noqa: E402
from speedtest_core.orchestrator import SpeedtestOrchestrator  # noqa: E402
from speedtest_core.progress import ProgressReporter, read_progress  # noqa: E402
from speedtest_core.providers.cloudflare import CloudflareAdapter  # noqa: E402
from speedtest_core.providers.iperf3 import Iperf3Adapter  # noqa: E402
from speedtest_core.providers.librespeed import LibreSpeedAdapter  # noqa: E402
from speedtest_core.providers.ndt7 import Ndt7Adapter  # noqa: E402
from speedtest_core.providers.ookla import OoklaAdapter  # noqa: E402
from speedtest_core.providers import provider_adapters  # noqa: E402
from speedtest_core.websocket import WebSocket, WebSocketClosed  # noqa: E402


class ScheduledMeasurementTests(unittest.TestCase):
    def test_measurement_count_is_clamped_to_model_limits(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "config.xml"
            config.write_text(
                "<opnsense><OPNsense><speedtest><shaper><multiple>99</multiple>"
                "</shaper></speedtest></OPNsense></opnsense>",
                encoding="utf-8",
            )
            self.assertEqual(scheduled.measurement_count(config), 5)
            config.write_text(
                "<opnsense><OPNsense><speedtest><shaper><multiple>invalid</multiple>"
                "</shaper></speedtest></OPNsense></opnsense>",
                encoding="utf-8",
            )
            self.assertEqual(scheduled.measurement_count(config), 3)

    @mock.patch.object(scheduled.os, "killpg")
    @mock.patch.object(scheduled.subprocess, "Popen")
    def test_automatic_measurement_timeout_terminates_its_process_group(
        self, popen, killpg
    ):
        process = popen.return_value
        process.pid = 1234
        process.communicate.side_effect = [
            subprocess.TimeoutExpired(["opn_speedtest.py"], 360),
            ("", ""),
        ]
        result = scheduled.run_measurement()
        self.assertEqual(result["error"], "Automatic Speedtest timed out after 360 seconds")
        self.assertIn("auto", popen.call_args.args[0])
        self.assertTrue(popen.call_args.kwargs["start_new_session"])
        killpg.assert_called_once_with(1234, signal.SIGTERM)

    @mock.patch.object(scheduled.time, "sleep")
    @mock.patch.object(scheduled, "run_measurement")
    @mock.patch.object(scheduled, "measurement_count", return_value=3)
    def test_scheduled_run_keeps_successful_automatic_results(
        self, _count, run_measurement, sleep
    ):
        run_measurement.side_effect = [
            {"provider": "cloudflare", "download": 100.0, "upload": 20.0},
            {"error": "temporary target failure"},
            {"provider": "librespeed", "download": 95.0, "upload": 19.0},
        ]
        result = scheduled.run()
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["attempted"], 3)
        self.assertEqual(result["completed"], 2)
        self.assertEqual(result["download"], 100.0)
        self.assertEqual(result["upload"], 20.0)
        self.assertEqual(sleep.call_count, 2)

    @mock.patch.object(scheduled.time, "sleep")
    @mock.patch.object(scheduled, "run_measurement", return_value={"error": "offline"})
    @mock.patch.object(scheduled, "measurement_count", return_value=1)
    def test_scheduled_run_reports_total_failure(
        self, _count, _run_measurement, _sleep
    ):
        result = scheduled.run()
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["completed"], 0)
        self.assertEqual(result["error"], "offline")


class InterfaceRenderingTests(unittest.TestCase):
    def test_existing_legacy_speedtest_client_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            binary = root / "bin"
            binary.mkdir()
            pkg_log = root / "pkg.log"
            curl_log = root / "curl.log"
            (binary / "pkg").write_text(
                "#!/bin/sh\n"
                "printf '%s\\n' \"$*\" >> \"$PKG_LOG\"\n"
                "exit 1\n",
                encoding="utf-8",
            )
            (binary / "curl").write_text(
                "#!/bin/sh\n"
                "printf '%s\\n' \"$*\" >> \"$CURL_LOG\"\n"
                "exit 1\n",
                encoding="utf-8",
            )
            for name in ("pkg", "curl"):
                (binary / name).chmod(0o755)
            for exit_status in (0, 1):
                with self.subTest(exit_status=exit_status):
                    client = binary / "speedtest-cli"
                    client.write_text(
                        f"#!/bin/sh\nprintf '%s\\n' 'speedtest-cli 2.1.3'\nexit {exit_status}\n",
                        encoding="utf-8",
                    )
                    client.chmod(0o755)
                    completed = subprocess.run(
                        ["/bin/sh", str(SCRIPT_ROOT / "install_speedtest.sh"), "ookla"],
                        env=dict(
                            os.environ,
                            PATH=str(binary),
                            PKG_LOG=str(pkg_log),
                            CURL_LOG=str(curl_log),
                        ),
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(completed.returncode, exit_status)
                    if exit_status:
                        self.assertIn("left untouched", completed.stderr)
                    else:
                        self.assertIn("compatible Speedtest.net client", completed.stdout)
                    self.assertFalse(pkg_log.exists())
                    self.assertFalse(curl_log.exists())

    def test_optional_package_removal_only_touches_managed_packages(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            binary = root / "bin"
            managed = root / "managed"
            binary.mkdir()
            managed.mkdir()
            (managed / "iperf3").touch()
            log = root / "pkg.log"
            fake_pkg = binary / "pkg"
            fake_pkg.write_text(
                "#!/bin/sh\n"
                "printf '%s\\n' \"$*\" >> \"$PKG_LOG\"\n"
                "if [ \"$1\" = query ]; then printf '0\\n'; fi\n"
                "exit 0\n",
                encoding="utf-8",
            )
            fake_pkg.chmod(0o755)
            environment = dict(os.environ)
            environment.update(
                {
                    "PATH": f"{binary}:{environment['PATH']}",
                    "PKG_LOG": str(log),
                    "OPNSENSE_SPEEDTEST_MANAGED_PACKAGES": str(managed),
                }
            )
            subprocess.run(
                [
                    "/bin/sh",
                    str(
                        SCRIPT_ROOT
                        / "install_speedtest.sh"
                    ),
                    "remove-iperf3",
                ],
                env=environment,
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            self.assertFalse((managed / "iperf3").exists())
            self.assertIn("delete -y iperf3", log.read_text(encoding="utf-8"))
            log.unlink()
            unmanaged = root / "unmanaged"
            unmanaged.mkdir()
            environment["OPNSENSE_SPEEDTEST_MANAGED_PACKAGES"] = str(unmanaged)
            completed = subprocess.run(
                [
                    "/bin/sh",
                    str(SCRIPT_ROOT / "install_speedtest.sh"),
                    "remove-iperf3",
                ],
                env=environment,
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            self.assertIn("preserving the existing package", completed.stdout)
            self.assertFalse(log.exists())

    def test_optional_package_removal_respects_installed_dependents(self):
        cases = [
            ("remove-iperf3", "iperf3", "", "1", 0, "still required"),
            ("remove-ookla", "libidn2", "", "3", 0, "still required"),
            ("remove-ookla", "libidn2", "0", "0", 0, "installed Speedtest.net client"),
            ("remove-ookla", "libidn2", "", "0", 0, ""),
            ("remove-iperf3", "iperf3", "", "error", 1, "Unable to check"),
        ]
        for action, package, native, count, exit_status, keep_message in cases:
            with self.subTest(package=package, native=native, dependents=count), \
                    tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                managed = root / "managed"
                managed.mkdir()
                marker = managed / package
                marker.touch()
                log = root / "pkg.log"
                fake_pkg = root / "pkg"
                fake_pkg.write_text(
                    "#!/bin/sh\n"
                    "printf '%s\\n' \"$*\" >> \"$PKG_LOG\"\n"
                    "case \"$*\" in\n"
                    "  'query -e %n = \"speedtest\" %#r') printf '%s' \"$NATIVE_COUNT\" ;;\n"
                    "  query*)\n"
                    "    [ \"$DEPENDENT_COUNT\" != error ] || exit 70\n"
                    "    printf '%s\\n' \"$DEPENDENT_COUNT\" ;;\n"
                    "esac\n",
                    encoding="utf-8",
                )
                fake_pkg.chmod(0o755)
                completed = subprocess.run(
                    ["/bin/sh", str(SCRIPT_ROOT / "install_speedtest.sh"), action],
                    env=dict(
                        os.environ,
                        PATH=f"{root}:/bin:/usr/bin",
                        PKG_LOG=str(log),
                        NATIVE_COUNT=native,
                        DEPENDENT_COUNT=count,
                        OPNSENSE_SPEEDTEST_MANAGED_PACKAGES=str(managed),
                    ),
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(completed.returncode, exit_status, completed.stderr)
                calls = log.read_text(encoding="utf-8").splitlines()
                removals = [call for call in calls if "delete " in call]
                if keep_message:
                    self.assertIn(keep_message, completed.stdout + completed.stderr)
                    self.assertTrue(marker.exists())
                    self.assertEqual(removals, [])
                else:
                    self.assertFalse(marker.exists())
                    self.assertEqual(removals, [f"-o AUTOREMOVE=no delete -y {package}"])

    def test_opnsense_plugin_uses_canonical_service_identity(self):
        makefile = (PLUGIN_ROOT / "Makefile").read_text(encoding="utf-8")
        menu = (
            PLUGIN_ROOT
            / "src/opnsense/mvc/app/models/OPNsense/Speedtest/Menu/Menu.xml"
        ).read_text(encoding="utf-8")
        view = (
            PLUGIN_ROOT
            / "src/opnsense/mvc/app/views/OPNsense/Speedtest/index.volt"
        ).read_text(encoding="utf-8")
        self.assertEqual(PLUGIN_ROOT.name, "speedtest-community")
        self.assertIn("PLUGIN_NAME=\t\tspeedtest-community\n", makefile)
        self.assertIn("PLUGIN_CONFLICTS=\tspeedtest\n", makefile)
        self.assertIn('cssClass="fa fa-tachometer-alt fa-fw"', menu)
        self.assertIn('VisibleName="Speedtest" url="/ui/speedtest"', menu)
        self.assertIn('url="/ui/diagnostics/log/core/speedtest"', menu)
        self.assertNotIn('VisibleName="Measurement"', menu)
        self.assertIn('class="fa fa-tachometer-alt fa-fw opn-speedtest-mark"', view)
        self.assertNotIn("<svg class=\"opn-speedtest-mark\"", view)
        self.assertIn("speedtest-provider-overview-body", view)
        self.assertIn("speedtest-provider-settings-cloudflare", view)
        self.assertIn("frm_speedtest_provider_ndt7", view)
        self.assertIn('href="#speedtest-settings-automation"', view)
        self.assertNotIn('href="#speedtest-automation"', view)
        self.assertIn("opn-phase-track", view)
        self.assertNotIn("PLUGIN_DEPENDS", makefile)
        installer = (
            PLUGIN_ROOT
            / "src/opnsense/scripts/OPNsense/speedtest/install_speedtest.sh"
        ).read_text(encoding="utf-8")
        actions = (
            PLUGIN_ROOT
            / "src/opnsense/service/conf/actions.d/actions_speedtest.conf"
        ).read_text(encoding="utf-8")
        self.assertNotIn("cargo ", installer)
        self.assertNotIn("[install-rust]", actions)
        self.assertIn("[install-provider]", actions)
        self.assertIn("pkg install -y iperf3", installer)
        self.assertIn("remove-iperf3", installer)
        self.assertIn("remove-ookla", installer)
        deinstall = (PLUGIN_ROOT / "+POST_DEINSTALL.post").read_text(encoding="utf-8")
        self.assertIn("PKG_UPGRADE", deinstall)
        self.assertIn("/var/run/opnsense-speedtest-progress.json", deinstall)
        self.assertNotIn("rm -rf /var/db/speedtest\n", deinstall)
        self.assertNotIn("/var/db/speedtest/managed-packages", deinstall)
        settings_controller = (
            PLUGIN_ROOT
            / "src/opnsense/mvc/app/controllers/OPNsense/Speedtest/Api/SettingsController.php"
        ).read_text(encoding="utf-8")
        self.assertIn("array_key_exists('shaper', $posted)", settings_controller)
        shaper_script = (
            SCRIPT_ROOT / "shaper.php"
        ).read_text(encoding="utf-8")
        self.assertIn("speedtest_capacity_result", shaper_script)
        self.assertIn("strtolower((string)$details['network']['protocol']) !== 'udp'", shaper_script)
        syslog = (
            PLUGIN_ROOT
            / "src/etc/inc/plugins.inc.d/speedtest.inc"
        ).read_text(encoding="utf-8")
        self.assertIn("function speedtest_syslog", syslog)
        self.assertIn("'facility' => ['speedtest']", syslog)
        model = (
            PLUGIN_ROOT
            / "src/opnsense/mvc/app/models/OPNsense/Speedtest/Speedtest.xml"
        ).read_text(encoding="utf-8")
        self.assertIn("<ndt7>M-Lab NDT7</ndt7>", model)
        self.assertIn("<iperf3>iperf3</iperf3>", model)
        self.assertIn("<ndt7Consent", model)
        self.assertIn("<protocol", model)
    def test_provider_dependency_actions_share_the_status_contract(self):
        view = (
            PLUGIN_ROOT
            / "src/opnsense/mvc/app/views/OPNsense/Speedtest/index.volt"
        ).read_text(encoding="utf-8")
        self.assertIn('"installprovider"', view)
        self.assertIn("removeprovider", view)
        self.assertIn("speedtestReconcileProviderDependency", view)
        self.assertIn("dependency.installRequired", view)
        self.assertIn("dependency.removeAllowed", view)
        service = (
            PLUGIN_ROOT
            / "src/opnsense/mvc/app/controllers/OPNsense/Speedtest/Api/ServiceController.php"
        ).read_text(encoding="utf-8")
        self.assertNotIn("['ookla', 'iperf3']", service)
        self.assertIn("providerDependency", service)
        self.assertIn("installRequired", service)
        self.assertIn("removeAllowed", service)


class ConfigTests(unittest.TestCase):
    def test_config_reads_provider_flags_and_server_rows(self):
        payload = """<?xml version="1.0"?>
<opnsense>
  <OPNsense>
    <speedtest>
      <ooklaEnabled>0</ooklaEnabled>
      <defaultProvider>cloudflare</defaultProvider>
      <selectionMode>adaptive</selectionMode>
      <librespeedEnabled>1</librespeedEnabled>
      <cloudflareEnabled>1</cloudflareEnabled>
      <ndt7Enabled>1</ndt7Enabled>
      <ndt7Consent>1</ndt7Consent>
      <iperf3Enabled>1</iperf3Enabled>
      <maxCandidates>12</maxCandidates>
      <servers>
        <server uuid="0193f5f0-c3d9-4f5a-9f5c-7d3b9eaf0001">
          <enabled>0</enabled>
          <available>0</available>
          <provider>librespeed</provider>
          <name>Local</name>
          <serverId>local</serverId>
          <baseUrl>https://speed.example.test/backend</baseUrl>
          <source>custom</source>
        </server>
      </servers>
    </speedtest>
  </OPNsense>
</opnsense>
"""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.xml"
            path.write_text(payload, encoding="utf-8")
            settings = load_settings(str(path))
        self.assertFalse(settings.providers["ookla"])
        self.assertTrue(settings.providers["librespeed"])
        self.assertEqual(settings.default_provider, "cloudflare")
        self.assertEqual(settings.selection_mode, "adaptive")
        self.assertTrue(settings.providers["ndt7"])
        self.assertTrue(settings.providers["iperf3"])
        self.assertTrue(settings.ndt7_consent)
        self.assertEqual(settings.max_candidates, 12)
        self.assertEqual(len(settings.servers), 1)
        self.assertFalse(settings.servers[0].enabled)
        self.assertFalse(settings.servers[0].available)
        self.assertEqual(settings.servers[0].source, "custom")

    def test_url_normalization_accepts_protocol_relative_http_servers(self):
        self.assertEqual(
            normalize_http_url("//speed.example.test/backend"),
            "https://speed.example.test/backend",
        )
        self.assertEqual(normalize_http_url("file:///tmp/server"), "")

    def test_url_normalization_rejects_unsafe_or_credentialed_urls(self):
        invalid = [
            "https://user:secret@speed.example.test/backend",
            "https://speed.example.test/backend?token=secret",
            "https://speed.example.test/backend#fragment",
            "https://speed.example.test/back\nend",
            "https://speed.example.test\\backend",
            "https://" + ("a" * 2049),
        ]
        for url in invalid:
            with self.subTest(url=url[:80]):
                self.assertEqual(normalize_http_url(url), "")
        self.assertEqual(
            normalize_http_url(
                "https://speed.example.test/servers.json?region=west",
                allow_query=True,
            ),
            "https://speed.example.test/servers.json?region=west",
        )


class ProviderParsingTests(unittest.TestCase):
    def test_opnsense_websocket_client_masks_and_reads_native_frames(self):
        payload = b"speedtest"
        mask = b"\x01\x02\x03\x04"
        masked = WebSocket._mask(payload, mask)
        self.assertNotEqual(masked, payload)
        self.assertEqual(WebSocket._mask(masked, mask), payload)

        class SocketBuffer:
            def __init__(self, data):
                self.data = bytearray(data)
                self.sent = []

            def recv(self, size):
                chunk = bytes(self.data[:size])
                del self.data[:size]
                return chunk

            def sendall(self, data):
                self.sent.append(data)

            def settimeout(self, timeout):
                self.timeout = timeout

            def fileno(self):
                return 1

            def close(self):
                pass

        frame = bytes((0x81, 8)) + b"complete"
        connection = WebSocket(SocketBuffer(frame))
        opcode, message = connection.receive()
        self.assertEqual(opcode, 0x1)
        self.assertEqual(message, b"complete")

    def test_opnsense_websocket_preserves_frames_after_upgrade(self):
        class UpgradeSocket:
            def __init__(self):
                self.request = b""
                self.response = None
                self.sent = []
                self.timeout = None

            def sendall(self, data):
                if not self.request:
                    self.request = data
                    return
                self.sent.append(data)

            def recv(self, size):
                if self.response is None:
                    request = self.request.decode("ascii")
                    key = request.split("Sec-WebSocket-Key: ", 1)[1].split("\r\n", 1)[0]
                    accept = base64.b64encode(
                        hashlib.sha1(
                            (key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode(
                                "ascii"
                            )
                        ).digest()
                    )
                    self.response = bytearray(
                        b"HTTP/1.1 101 Switching Protocols\r\n"
                        + b"Upgrade: websocket\r\n"
                        + b"Connection: Upgrade\r\n"
                        + b"Sec-WebSocket-Accept: "
                        + accept
                        + b"\r\nSec-WebSocket-Protocol: net.measurementlab.ndt.v7\r\n\r\n"
                        + b"\x82\x04data"
                    )
                chunk = bytes(self.response[:size])
                del self.response[:size]
                return chunk

            def settimeout(self, timeout):
                self.timeout = timeout

            def fileno(self):
                return 1

            def close(self):
                pass

        sock = UpgradeSocket()
        with mock.patch(
            "speedtest_core.websocket.socket.create_connection",
            return_value=sock,
        ):
            connection = WebSocket.connect(
                "ws://ndt.example.test/ndt/v7/download?token=test",
                5,
                "net.measurementlab.ndt.v7",
            )
        opcode, payload = connection.receive()
        self.assertEqual((opcode, payload), (0x2, b"data"))
        connection.close()

    def test_provider_labels_put_network_name_before_connection_type(self):
        self.assertEqual(PROVIDER_LABELS["ookla"], "Speedtest.net (Ookla)")
        self.assertEqual(PROVIDER_LABELS["librespeed"], "LibreSpeed")
        self.assertEqual(PROVIDER_LABELS["cloudflare"], "Cloudflare")
        self.assertEqual(PROVIDER_LABELS["ndt7"], "M-Lab NDT7")
        self.assertEqual(PROVIDER_LABELS["iperf3"], "iperf3")

    def test_default_provider_settings_require_opt_in_for_new_adapters(self):
        settings = Settings()
        self.assertEqual(settings.default_provider, "ookla")
        self.assertEqual(settings.selection_mode, "preferred")
        self.assertFalse(settings.providers["ookla"])
        self.assertFalse(settings.providers["ndt7"])
        self.assertFalse(settings.providers["iperf3"])
        self.assertFalse(settings.ndt7_consent)
        self.assertFalse(settings.ookla_consent)

    def test_optional_provider_packages_are_not_plugin_dependencies(self):
        with tempfile.TemporaryDirectory() as directory:
            managed = Path(directory)
            (managed / "iperf3").touch()
            with mock.patch.dict(
                os.environ,
                {"OPNSENSE_SPEEDTEST_MANAGED_PACKAGES": str(managed)},
            ):
                settings = Settings()
                settings.providers["iperf3"] = True
                adapter = Iperf3Adapter()
                adapter._version = ""
                iperf = adapter.status(settings)
                self.assertFalse(iperf["available"])
                self.assertEqual(iperf["optionalPackage"], "iperf3")
                self.assertEqual(iperf["installProvider"], "iperf3")
                self.assertTrue(iperf["optionalManaged"])
                ookla = OoklaAdapter()
                ookla._client_cache = {
                    "id": "official",
                    "version": "Speedtest by Ookla 1.2.0",
                    "official": True,
                }
                status = ookla.status(settings)
                self.assertFalse(status["enabled"])
                self.assertFalse(status["available"])
                self.assertTrue(status["dependency"]["available"])
                self.assertFalse(status["dependency"]["installRequired"])
                self.assertEqual(status["optionalPackage"], "speedtest")
                self.assertEqual(status["installProvider"], "ookla")
                self.assertFalse(status["optionalManaged"])

    def test_provider_registry_exposes_all_adapters(self):
        self.assertEqual(
            list(provider_adapters()),
            ["cloudflare", "librespeed", "ookla", "ndt7", "iperf3"],
        )
        for adapter in provider_adapters().values():
            self.assertIn("operator", adapter.profile)
            self.assertIn("website", adapter.profile)
            self.assertIn("source", adapter.profile)
            self.assertIn("privacy", adapter.profile)
            self.assertIn("license", adapter.profile)
            self.assertIn("data", adapter.profile)
            self.assertIn("trust", adapter.profile)
        self.assertEqual(provider_adapters()["ookla"].runtime_dependency["package"], "speedtest")
        self.assertEqual(provider_adapters()["iperf3"].runtime_dependency["package"], "iperf3")
        self.assertFalse(provider_adapters()["cloudflare"].runtime_dependency)

    def test_ndt7_discovery_does_not_persist_short_lived_tokens(self):
        adapter = Ndt7Adapter()
        settings = Settings(ndt7_consent=True)
        payload = {
            "results": [
                {
                    "machine": "ndt-test.machine",
                    "hostname": "ndt.example.test",
                    "location": {"city": "Example City", "country": "US"},
                    "urls": {
                        "wss:///ndt/v7/download": (
                            "wss://ndt.example.test/ndt/v7/download?access_token=secret"
                        ),
                        "wss:///ndt/v7/upload": (
                            "wss://ndt.example.test/ndt/v7/upload?access_token=secret"
                        ),
                    },
                }
            ]
        }
        with mock.patch(
            "speedtest_core.providers.ndt7.fetch_json",
            return_value=payload,
        ):
            servers = adapter.discover(settings)
        self.assertEqual(len(servers), 1)
        self.assertEqual(servers[0].server_id, "ndt.example.test")
        self.assertEqual(servers[0].base_url, "https://ndt.example.test")
        self.assertNotIn("access_token", servers[0].base_url)
        self.assertEqual(servers[0].download_path, "ndt/v7/download")
        self.assertEqual(servers[0].location, "Example City")

    def test_ndt7_requires_explicit_publication_consent(self):
        with self.assertRaisesRegex(ProviderUnavailableError, "consent"):
            Ndt7Adapter().discover(Settings())

    def test_ookla_requires_explicit_terms_consent(self):
        with self.assertRaisesRegex(ProviderUnavailableError, "acknowledgement"):
            OoklaAdapter().discover(Settings())

    def test_ookla_discovery_accepts_wrapped_and_individual_targets(self):
        adapter = OoklaAdapter()
        adapter._client_cache = {"id": "official", "official": True}
        output = "\n".join(
            [
                json.dumps({"type": "serverList", "servers": [
                    {"id": 100, "name": "First", "host": "one.example.test:8080"},
                    {"name": "Invalid"},
                    None,
                ]}),
                json.dumps({"id": 200, "name": "Second", "host": "two.example.test:444"}),
            ]
        )
        with mock.patch.object(adapter, "_command", return_value=mock.Mock(stdout=output)):
            targets = adapter.discover(Settings(ookla_consent=True))
        self.assertEqual(
            [(server.server_id, server.host, server.port) for server in targets],
            [("100", "one.example.test", 8080), ("200", "two.example.test", 444)],
        )

    def test_enabled_provider_dependency_is_required_and_reconciled(self):
        with tempfile.TemporaryDirectory() as directory:
            managed = Path(directory)
            (managed / "iperf3").touch()
            adapter = Iperf3Adapter()
            settings = Settings(providers={"iperf3": True})
            with mock.patch.dict(
                os.environ,
                {"OPNSENSE_SPEEDTEST_MANAGED_PACKAGES": str(managed)},
            ):
                adapter._version = ""
                missing = SpeedtestOrchestrator(
                    settings,
                    {"iperf3": adapter},
                ).provider_status()["providers"][0]
                adapter._version = "3.18"
                enabled = SpeedtestOrchestrator(
                    settings,
                    {"iperf3": adapter},
                ).provider_status()["providers"][0]
                settings.providers["iperf3"] = False
                disabled = SpeedtestOrchestrator(
                    settings,
                    {"iperf3": adapter},
                ).provider_status()["providers"][0]
        self.assertTrue(missing["dependency"]["required"])
        self.assertFalse(missing["dependency"]["available"])
        self.assertTrue(missing["dependency"]["installRequired"])
        self.assertTrue(enabled["dependency"]["required"])
        self.assertTrue(enabled["dependency"]["available"])
        self.assertTrue(enabled["dependency"]["managed"])
        self.assertTrue(enabled["dependency"]["inUse"])
        self.assertFalse(enabled["dependency"]["removeAllowed"])
        self.assertFalse(disabled["dependency"]["required"])
        self.assertFalse(disabled["dependency"]["inUse"])
        self.assertTrue(disabled["dependency"]["removeAllowed"])

    def test_ndt7_status_uses_the_opnsense_standard_library_client(self):
        settings = Settings(ndt7_consent=True)
        settings.providers["ndt7"] = True
        status = Ndt7Adapter().status(settings)
        self.assertTrue(status["enabled"])
        self.assertTrue(status["available"])
        self.assertEqual(status["client"], "opnsense-python")
        self.assertTrue(status["requiresConsent"])
        self.assertIn("standard-library", status["message"])

    def test_ndt7_normalizes_native_websocket_results(self):
        adapter = Ndt7Adapter()
        progress = mock.Mock()
        directions = {
            "download": {
                "mbps": 100.0,
                "minRtt": 5.0,
                "retransmissionPercent": 0.2,
                "clientIp": "192.0.2.10",
                "serverIp": "192.0.2.20",
                "uuid": "download-uuid",
            },
            "upload": {
                "mbps": 20.0,
                "minRtt": 4.2,
                "retransmissionPercent": 0.0,
                "clientIp": "192.0.2.10",
                "serverIp": "192.0.2.20",
                "uuid": "upload-uuid",
            },
        }
        with mock.patch.object(
            adapter,
            "_run_direction",
            side_effect=lambda _server, _settings, direction, _progress: directions[direction],
        ) as run_direction:
            result = adapter.run(
                Server(
                    provider="ndt7",
                    name="M-Lab NDT7",
                    server_id="ndt.example.test",
                    host="ndt.example.test",
                ),
                Settings(ndt7_consent=True),
                progress,
            )
        self.assertEqual(result.download, 100.0)
        self.assertEqual(result.upload, 20.0)
        self.assertEqual(result.latency, 4.2)
        self.assertIsNone(result.jitter)
        self.assertEqual(result.latency_method, "tcp-min-rtt")
        self.assertEqual(result.client_ip, "192.0.2.10")
        self.assertEqual(result.network_metadata["retransmissionPercent"]["download"], 0.2)
        self.assertEqual(result.engine, "opnsense-python-websocket")
        self.assertIn("CC0", result.warnings[1])
        self.assertEqual(run_direction.call_count, 2)

    def test_ndt7_runs_both_directions_on_the_native_websocket_client(self):
        class Connection:
            def __init__(self, direction):
                self.direction = direction
                self.sent = 0
                self.messages = [
                    (
                        0x2,
                        b"x" * 8192,
                    )
                ] if direction == "download" else []
                self.messages.append(
                    (
                        0x1,
                        json.dumps(
                            {
                                "TCPInfo": {
                                    "ElapsedTime": 1_000_000,
                                    "BytesSent": 12_500_000,
                                    "BytesReceived": 12_500_000,
                                    "BytesRetrans": 0,
                                    "MinRTT": 4200,
                                },
                                "ConnectionInfo": {
                                    "Client": "192.0.2.10:54321",
                                    "Server": "192.0.2.20:443",
                                    "UUID": f"{direction}-uuid",
                                },
                            }
                        ).encode(),
                    )
                )

            def receive(self):
                if not self.messages:
                    raise WebSocketClosed()
                return self.messages.pop(0)

            def send_binary(self, payload):
                self.sent += len(payload)

            def pending(self):
                return 1

            def settimeout(self, timeout):
                self.timeout = timeout

            def fileno(self):
                return 1

            def close(self):
                pass

        adapter = Ndt7Adapter()
        server = Server(
            provider="ndt7",
            name="M-Lab NDT7",
            server_id="ndt.example.test",
            host="ndt.example.test",
        )
        settings = Settings(ndt7_consent=True)
        progress = mock.Mock()
        for direction in ("download", "upload"):
            connection = Connection(direction)
            with mock.patch.object(
                adapter,
                "_service_url",
                return_value=f"wss://ndt.example.test/{direction}",
            ), mock.patch(
                "speedtest_core.providers.ndt7.WebSocket.connect",
                return_value=connection,
            ):
                result = adapter._run_direction(
                    server,
                    settings,
                    direction,
                    progress,
                )
            self.assertGreater(result["mbps"], 0)
            self.assertEqual(result["minRtt"], 4.2)
            self.assertEqual(result["uuid"], f"{direction}-uuid")
            progress.sample.assert_called()

    def test_ndt7_upload_reaches_line_rate_while_server_is_quiet(self):
        elapsed = 0.0
        connection = mock.Mock()
        connection.pending.return_value = 0
        connection.receive.side_effect = WebSocketClosed

        def send(payload):
            nonlocal elapsed
            elapsed += len(payload) * 8 / 200_000_000

        def poll(readable, _writable, _exceptional, timeout):
            nonlocal elapsed
            if elapsed >= 1.5:
                return readable, [], []
            elapsed += timeout
            return [], [], []

        connection.send_binary.side_effect = send
        adapter = Ndt7Adapter()
        server = Server(provider="ndt7", name="M-Lab", host="ndt.example.test")
        with mock.patch.object(
            adapter, "_service_url", return_value="wss://ndt.example.test/upload"
        ), mock.patch(
            "speedtest_core.providers.ndt7.WebSocket.connect", return_value=connection
        ), mock.patch(
            "speedtest_core.providers.ndt7.select", SimpleNamespace(select=poll)
        ), mock.patch(
            "speedtest_core.providers.ndt7.time", SimpleNamespace(monotonic=lambda: elapsed)
        ):
            result = adapter._run_direction(server, Settings(ndt7_consent=True), "upload")

        self.assertAlmostEqual(result["mbps"], 200.0, delta=1.0)
        connection.receive.assert_called_once()

    def test_measurement_route_reports_opnsense_egress(self):
        class UdpSocket:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def connect(self, target):
                self.target = target

            def getsockname(self):
                return ("192.0.2.50", 49152)

        with mock.patch(
            "speedtest_core.network.socket.getaddrinfo",
            return_value=[
                (
                    socket.AF_INET,
                    socket.SOCK_STREAM,
                    0,
                    "",
                    ("198.51.100.20", 443),
                )
            ],
        ), mock.patch(
            "speedtest_core.network.socket.socket",
            return_value=UdpSocket(),
        ), mock.patch(
            "speedtest_core.network.subprocess.run",
            return_value=mock.Mock(
                stdout="gateway: 192.0.2.1\ninterface: ix0\n"
            ),
        ):
            route = measurement_route(
                Server(
                    provider="cloudflare",
                    name="Edge",
                    base_url="https://speed.cloudflare.com",
                )
            )
        self.assertEqual(route["interface"], "ix0")
        self.assertEqual(route["gateway"], "192.0.2.1")
        self.assertEqual(route["localAddress"], "192.0.2.50")

    def test_final_provider_endpoint_replaces_an_unknown_preflight_route(self):
        adapter = mock.Mock()
        adapter.label = "Ookla"
        candidate = Server(
            provider="ookla",
            name="Ookla server",
            server_id="100",
        )
        adapter.run.return_value = SpeedResult(
            provider="ookla",
            timestamp="2026-11-29T00:00:00+00:00",
            client_ip="192.0.2.10",
            server=candidate,
            latency=10.0,
            download=100.0,
            upload=20.0,
            server_metadata={
                "id": "100",
                "host": "speed.example.test",
                "ip": "198.51.100.20",
                "port": 8080,
            },
        )
        resolved_route = {
            "destination": "198.51.100.20",
            "interface": "ix0",
            "gateway": "192.0.2.1",
            "localAddress": "192.0.2.50",
            "family": "IPv4",
        }

        def route_for(server):
            return resolved_route if server.host == "198.51.100.20" else {}

        orchestrator = SpeedtestOrchestrator(
            Settings(
                providers={"ookla": True},
                ookla_consent=True,
            ),
            {"ookla": adapter},
        )
        with mock.patch(
            "speedtest_core.orchestrator.measurement_route",
            side_effect=route_for,
        ):
            result = orchestrator.run("ookla", "100")
        self.assertEqual(result["selection"]["route"], resolved_route)
        self.assertEqual(result["network"]["route"], resolved_route)

    def test_ndt7_normalizes_tcp_measurements_for_live_progress(self):
        adapter = Ndt7Adapter()
        metrics = adapter._measurement_metrics(
            {
                "TCPInfo": {
                    "BytesReceived": 25_000_000,
                    "BytesSent": 30_000_000,
                    "BytesRetrans": 30_000,
                    "ElapsedTime": 2_000_000,
                    "MinRTT": 4200,
                },
                "ConnectionInfo": {
                    "Client": "192.0.2.10:12345",
                    "Server": "192.0.2.20:443",
                    "UUID": "measurement-uuid",
                },
            },
            "upload",
            25_000_000,
            2.0,
        )
        self.assertEqual(metrics["mbps"], 100.0)
        self.assertEqual(metrics["minRtt"], 4.2)
        self.assertEqual(metrics["clientIp"], "192.0.2.10")
        self.assertEqual(metrics["uuid"], "measurement-uuid")

    def test_iperf3_streams_udp_progress_and_quality(self):
        adapter = Iperf3Adapter()
        adapter._version = "3.21"
        adapter.probe = mock.Mock(
            return_value=ProbeResult(
                server=Server(provider="iperf3", name="Local"),
                latency=3.0,
                jitter=0.5,
                samples=[3.0],
                score=3.0,
            )
        )

        def stream(arguments, timeout, engine, callback):
            reverse = "-R" in arguments
            interval = {
                "event": "interval",
                "data": {
                    "sum": {
                        "end": 1.0,
                        "bits_per_second": (125_000_000 if reverse else 25_000_000),
                        "jitter_ms": 0.8 if reverse else 0.6,
                        "lost_percent": 1.5 if reverse else 1.0,
                    }
                },
            }
            final = {
                "event": "end",
                "data": {
                    "sum_received": {
                        "bits_per_second": (
                            120_000_000 if reverse else 24_000_000
                        ),
                        "jitter_ms": 0.8 if reverse else 0.6,
                        "lost_percent": 1.5 if reverse else 1.0,
                    }
                },
            }
            for event in (interval, final):
                callback(event)
            return [interval, final]

        progress = mock.Mock()
        server = Server(
            provider="iperf3",
            name="Lab iperf3",
            host="iperf.example.test",
            port=5201,
            protocol="udp",
            bandwidth=100,
            source="custom",
        )
        with mock.patch(
            "speedtest_core.providers.iperf3.stream_json_lines",
            side_effect=stream,
        ):
            result = adapter.run(server, Settings(test_duration=2), progress)
        self.assertEqual(result.download, 120.0)
        self.assertEqual(result.upload, 24.0)
        self.assertEqual(result.packet_loss, 1.5)
        self.assertEqual(result.packet_loss_method, "iperf3-udp")
        self.assertEqual(result.jitter, 0.7)
        self.assertEqual(result.latency_method, "tcp-connect")
        progress.sample.assert_any_call("download", 125.0, 1.0, 50.0)
        progress.sample.assert_any_call("upload", 25.0, 1.0, 50.0)

    def test_iperf3_reports_streamed_error_messages(self):
        adapter = Iperf3Adapter()
        adapter._version = "3.21"
        server = Server(provider="iperf3", name="Local", host="iperf.example.test")
        message = "the server is busy running a test"
        for data in (message, {"error": message}):
            def stream(_arguments, _timeout, _engine, callback):
                callback({"event": "error", "data": data})

            with self.subTest(data=data), mock.patch(
                "speedtest_core.providers.iperf3.stream_json_lines", side_effect=stream
            ), self.assertRaisesRegex(ProviderUnavailableError, message):
                adapter._run_direction(server, Settings(), "upload")

    def test_iperf3_reads_standard_json_result_shape(self):
        self.assertEqual(
            Iperf3Adapter._result_sum(
                {
                    "end": {
                        "sum_received": {
                            "bits_per_second": 10_000_000,
                            "jitter_ms": 1.5,
                            "lost_percent": 2.5,
                        }
                    }
                }
            ),
            {
                "bits_per_second": 10_000_000,
                "jitter_ms": 1.5,
                "lost_percent": 2.5,
            },
        )

    def test_iperf3_accepts_bracketed_ipv6_and_embedded_port(self):
        server = Server(
            provider="iperf3",
            name="IPv6",
            host="[2001:db8::10]",
            port=5201,
        )
        self.assertEqual(
            Iperf3Adapter._host_and_port(server),
            ("2001:db8::10", 5201),
        )
        embedded = Server(
            provider="iperf3",
            name="Embedded port",
            host="iperf.example.test:5300",
        )
        self.assertEqual(
            Iperf3Adapter._host_and_port(embedded),
            ("iperf.example.test", 5300),
        )
        embedded_ipv6 = Server(
            provider="iperf3",
            name="Embedded IPv6 port",
            host="[2001:db8::10]:5300",
        )
        self.assertEqual(
            Iperf3Adapter._host_and_port(embedded_ipv6),
            ("2001:db8::10", 5300),
        )

    def test_iperf3_custom_hosts_have_distinct_selection_keys(self):
        first = Server(provider="iperf3", name="One", host="one.example.test", port=5201)
        second = Server(provider="iperf3", name="Two", host="two.example.test", port=5201)
        self.assertNotEqual(first.key, second.key)
        self.assertIn("one.example.test:5201", first.key)

    def test_librespeed_preserves_native_backend_paths(self):
        server = LibreSpeedAdapter._server_from_payload(
            {
                "id": 95,
                "name": "Native backend",
                "server": "//librespeed.example.test",
                "dlURL": "backend/garbage",
                "ulURL": "backend/empty",
                "pingURL": "backend/empty",
                "getIpURL": "backend/getIP",
            }
        )
        self.assertEqual(server.base_url, "https://librespeed.example.test")
        self.assertEqual(server.download_path, "backend/garbage")
        self.assertEqual(server.ip_path, "backend/getIP")

    def test_legacy_ookla_list_parser_reads_ids_and_locations(self):
        output = "\n".join(
            [
                "Retrieving speedtest.net configuration...",
                " 12345) Example Networks (London, United Kingdom) [42.7 km]",
                " 67890) Another Networks (Paris, France) [101.0 km]",
            ]
        )
        servers = OoklaAdapter._legacy_servers(output)
        self.assertEqual([server.server_id for server in servers], ["12345", "67890"])
        self.assertEqual(servers[0].name, "Example Networks")
        self.assertEqual(servers[0].location, "London")
        self.assertEqual(servers[0].country, "United Kingdom")

    def test_ookla_adapter_discovers_the_legacy_binary_name(self):
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch(
            "speedtest_core.providers.ookla.shutil.which",
            side_effect=["", "/usr/local/bin/speedtest-cli"],
        ):
            adapter = OoklaAdapter()
        self.assertEqual(adapter.binary, "/usr/local/bin/speedtest-cli")

    def test_legacy_ookla_json_result_uses_the_common_result_format(self):
        adapter = OoklaAdapter()
        adapter._client_cache = {
            "id": "legacy",
            "version": "speedtest-cli 2.1.3",
            "official": False,
        }
        payload = {
            "timestamp": "2026-11-29T00:00:00Z",
            "client": {
                "ip": "192.0.2.10",
                "isp": "Example ISP",
                "internal_ip": "192.0.2.100",
            },
            "server": {
                "id": 12345,
                "sponsor": "Legacy Networks",
                "name": "London",
                "country": "United Kingdom",
                "host": "speed.example.test:8080",
                "url": "http://speed.example.test:8080/speedtest/upload.php",
                "d": 12.5,
                "latency": 9.0,
                "lat": 51.5074,
                "lon": -0.1278,
            },
            "ping": 10.5,
            "packetLoss": 0.4,
            "download": 100_000_000,
            "upload": 20_000_000,
            "bytes_sent": 5_000_000,
            "bytes_received": 25_000_000,
        }
        with mock.patch.object(
            adapter,
            "_command",
            return_value=mock.Mock(stdout=json.dumps(payload)),
        ) as command:
            result = adapter.run(
                Server(provider="ookla", name="Legacy", server_id="12345"),
                Settings(ookla_consent=True),
            )
        output = result.as_dict()
        self.assertEqual(command.call_args.args[0], ["--json", "--server", "12345"])
        self.assertEqual(output["download"], 100.0)
        self.assertEqual(output["upload"], 20.0)
        self.assertEqual(output["latency"], 10.5)
        self.assertEqual(output["clientip"], "192.0.2.10")
        self.assertNotIn("internal_ip", output["client"])
        self.assertEqual(output["serverDetails"]["host"], "speed.example.test:8080")
        self.assertEqual(output["link"], "")

    def test_official_ookla_output_uses_bytes_per_second_and_normalizes_server(self):
        adapter = OoklaAdapter()
        adapter._client_cache = {
            "id": "official",
            "version": "Speedtest by Ookla 1.2.0",
            "official": True,
        }
        payload = {
            "timestamp": "2026-11-26T10:00:00Z",
            "interface": {
                "externalIp": "192.0.2.10",
                "name": "igc0",
                "isVpn": False,
            },
            "isp": "Example ISP",
            "server": {
                "id": 10,
                "name": "Example",
                "location": "London",
                "country": "GB",
            },
            "ping": {"latency": 12.5, "jitter": 1.25},
            "packetLoss": 1.5,
            "download": {"bandwidth": 12500000},
            "upload": {"bandwidth": 2500000},
            "result": {"url": "https://www.speedtest.net/result/example"},
        }
        completed = mock.Mock(stdout=json.dumps(payload))
        with mock.patch.object(adapter, "_command", return_value=completed):
            result = adapter.run(
                Server(provider="ookla", name="Old", server_id="10"),
                Settings(ookla_consent=True),
            )
        output = result.as_dict()
        self.assertEqual(output["download"], 100.0)
        self.assertEqual(output["upload"], 20.0)
        self.assertEqual(output["serverid"], 10)
        self.assertEqual(output["timestamp"], "2026-11-26T10:00:00Z")
        self.assertEqual(output["clientip"], "192.0.2.10")
        self.assertEqual(output["client"]["isp"], "Example ISP")
        self.assertEqual(output["serverDetails"]["id"], 10)
        self.assertEqual(output["packetLoss"], 1.5)
        self.assertTrue(output["packetLossMeasured"])

    def test_official_ookla_streams_live_latency_and_throughput(self):
        adapter = OoklaAdapter()
        adapter._client_cache = {
            "id": "official",
            "version": "Speedtest by Ookla 1.2.0",
            "official": True,
        }
        events = [
            {
                "type": "ping",
                "ping": {"latency": 4.2, "jitter": 0.5, "progress": 0.5},
            },
            {
                "type": "download",
                "download": {
                    "bandwidth": 12500000,
                    "elapsed": 1000,
                    "progress": 0.5,
                    "latency": {"iqm": 7.5},
                },
            },
            {
                "type": "upload",
                "upload": {
                    "bandwidth": 2500000,
                    "elapsed": 2000,
                    "progress": 0.75,
                    "latency": {"iqm": 8.5},
                },
            },
            {
                "type": "result",
                "timestamp": "2026-11-26T10:00:00Z",
                "interface": {"externalIp": "192.0.2.10"},
                "server": {"id": 10, "name": "Example", "location": "Test"},
                "ping": {"latency": 4.0, "jitter": 0.4},
                "download": {"bandwidth": 12500000},
                "upload": {"bandwidth": 2500000},
                "result": {},
            },
        ]
        process = mock.Mock()
        process.stdout = io.StringIO(
            "[2026-11-30 10:00:00] ignored diagnostics line\n"
            + "".join(json.dumps(event) + "\n" for event in events)
        )
        process.stderr = io.StringIO()
        process.args = ["speedtest"]
        process.wait.return_value = 0
        progress = mock.Mock()
        with mock.patch("speedtest_core.providers.ookla.subprocess.Popen", return_value=process) as popen:
            result = adapter.run(
                Server(provider="ookla", name="Example", server_id="10"),
                Settings(ookla_consent=True),
                progress,
            )
        self.assertEqual(result.download, 100.0)
        self.assertEqual(result.upload, 20.0)
        self.assertEqual(result.link, "")
        progress.sample.assert_any_call("download", 100.0, 1.0, 50.0)
        progress.sample.assert_any_call("upload", 20.0, 2.0, 75.0)
        phases = [call.args[0] for call in progress.update.call_args_list]
        self.assertIn("measuring-latency", phases)
        self.assertIn("measuring-download", phases)
        self.assertIn("measuring-upload", phases)
        arguments = popen.call_args.args[0]
        self.assertIn("jsonl", arguments)
        self.assertIn("--progress=yes", arguments)

    def test_official_ookla_stream_stops_child_when_progress_handling_fails(self):
        adapter = OoklaAdapter()
        process = mock.Mock()
        process.stdout = io.StringIO(
            json.dumps({"type": "ping", "ping": {"latency": 1, "progress": 1}}) + "\n"
        )
        process.stderr = io.StringIO()
        process.args = ["speedtest"]
        process.poll.return_value = None
        process.wait.return_value = 0
        with mock.patch(
            "speedtest_core.providers.ookla.subprocess.Popen",
            return_value=process,
        ), mock.patch.object(
            adapter,
            "_report_live_event",
            side_effect=RuntimeError("progress write failed"),
        ):
            with self.assertRaisesRegex(RuntimeError, "progress write failed"):
                adapter._stream_official_result(
                    ["-f", "jsonl"],
                    30,
                    Server(provider="ookla", name="Example"),
                    mock.Mock(),
                )
        process.kill.assert_called_once_with()

    def test_http_providers_probe_their_configured_ping_endpoints(self):
        settings = Settings(ping_samples=2)
        libre = Server(
            provider="librespeed",
            name="Libre",
            server_id="libre",
            base_url="https://libre.example.test",
            ping_path="backend/latency",
        )
        with mock.patch(
            "speedtest_core.providers.librespeed.measure_http_latency",
            return_value=(12.0, 1.0, [11.0, 13.0]),
        ) as probe:
            LibreSpeedAdapter().probe(libre, settings)
        probe.assert_called_once_with(
            "https://libre.example.test/backend/latency",
            2,
            settings.probe_timeout,
        )

        cloud = Server(
            provider="cloudflare",
            name="Cloud",
            server_id="edge",
            base_url="https://speed.example.test",
            ping_path="__down",
        )
        with mock.patch(
            "speedtest_core.providers.cloudflare.measure_http_latency",
            return_value=(8.0, 0.5, [7.5, 8.5]),
        ) as probe:
            CloudflareAdapter().probe(cloud, settings)
        self.assertEqual(probe.call_args.args[0], "https://speed.example.test/__down?bytes=0")

    def test_librespeed_keeps_provider_supplied_client_geo_metadata(self):
        response = mock.MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(
            {
                "processedString": "203.0.113.8 - Example ISP, United States",
                "rawIspInfo": {
                    "ip": "203.0.113.8",
                    "city": "Atlanta",
                    "region": "Georgia",
                    "country": "US",
                    "loc": "33.7490,-84.3880",
                    "org": "AS64500 Example ISP",
                    "timezone": "America/New_York",
                },
            }
        ).encode()
        server = Server(
            provider="librespeed",
            name="Geo target",
            server_id="geo",
            base_url="https://speed.example.test",
            ip_path="backend/getIP.php",
        )
        with mock.patch(
            "speedtest_core.providers.librespeed.open_request",
            return_value=response,
        ):
            ip, metadata, warnings = LibreSpeedAdapter()._client_info(server, Settings())
        self.assertEqual(ip, "203.0.113.8")
        self.assertEqual(metadata["loc"], "33.7490,-84.3880")
        self.assertEqual(metadata["org"], "AS64500 Example ISP")
        self.assertEqual(warnings, [])

    def test_cloudflare_keeps_edge_trace_metadata(self):
        response = mock.MagicMock()
        response.__enter__.return_value.read.return_value = (
            b"ip=198.51.100.4\nloc=US\ncolo=ATL\ntls=TLSv1.3\n"
        )
        server = Server(
            provider="cloudflare",
            name="Edge",
            server_id="edge",
            base_url="https://speed.example.test",
        )
        with mock.patch(
            "speedtest_core.providers.cloudflare.open_request",
            return_value=response,
        ):
            metadata, warnings = CloudflareAdapter._client_info(server, Settings())
        self.assertEqual(metadata["colo"], "ATL")
        self.assertEqual(metadata["loc"], "US")
        self.assertEqual(warnings, [])

    def test_cloudflare_reports_no_packet_loss_from_http_only_standard(self):
        adapter = CloudflareAdapter()
        server = Server(
            provider="cloudflare",
            name="Automatic global edge",
            server_id="edge",
            base_url="https://speed.example.test",
            download_path="__down",
            upload_path="__up",
            ping_path="__down",
        )
        with mock.patch.object(adapter, "probe", return_value=ProbeResult(
                server=server,
                latency=20.0,
                jitter=1.0,
                samples=[19, 20, 21],
                score=20.25,
            )), \
            mock.patch.object(adapter, "_client_info", return_value=({"ip": "198.51.100.9"}, [])), \
            mock.patch(
                "speedtest_core.providers.cloudflare.timed_download",
                return_value=(500.0, []),
            ), \
            mock.patch(
                "speedtest_core.providers.cloudflare.timed_upload",
                return_value=(100.0, []),
            ):
            result = adapter.run(server, Settings())
        self.assertIsNone(result.packet_loss)
        self.assertEqual(result.packet_loss_method, "")
        self.assertNotIn("packetLossProbe", result.network_metadata)


class HttpTransferTests(unittest.TestCase):
    def test_measurement_endpoints_are_relative_to_the_target(self):
        base = "https://example.test/entry"
        self.assertEqual(
            speedtest_http.endpoint(base, "/backend/empty.php?p=1"),
            "https://example.test/entry/backend/empty.php?p=1",
        )
        for path in ("//other.example.test/ping", "https://other.example.test/ping", "/other:ping"):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "must be relative"):
                speedtest_http.endpoint(base, path)

    def test_measurement_transport_never_dispatches_to_the_local_file_handler(self):
        with mock.patch("urllib.request.FileHandler.file_open") as file_open:
            with self.assertRaises(URLError):
                speedtest_http.open_request("file://example.invalid/unused", 1)
            file_open.assert_not_called()

    def test_upload_completes_on_slow_links_and_ramps_up_on_fast_links(self):
        for rate, overhead, minimum_rate in (
            (0.08, 0.02, 0.072),
            (150.0, 0.02, 105.0),
            (150.0, 1.2, 3.0),
        ):
            with self.subTest(megabits_per_second=rate, request_overhead=overhead):
                elapsed = 0.0
                sizes = []

                def upload(_url, timeout, data, method):
                    nonlocal elapsed
                    sizes.append(len(data))
                    request_time = overhead + len(data) * 8 / (rate * 1_000_000)
                    if request_time > timeout:
                        elapsed += timeout
                        raise TimeoutError("simulated POST timed out")
                    elapsed += request_time
                    return io.BytesIO(b"ok")

                with mock.patch.object(
                    speedtest_http, "time", SimpleNamespace(perf_counter=lambda: elapsed)
                ), mock.patch.object(speedtest_http, "open_request", side_effect=upload):
                    measured, warnings = speedtest_http.timed_upload(
                        lambda _stream: "https://example.test/upload", 8, 1, 3
                    )

                self.assertEqual(warnings, [])
                self.assertGreaterEqual(measured, minimum_rate)
                self.assertLessEqual(measured, rate)
                self.assertGreater(max(sizes), sizes[0])


class FakeAdapter:
    def __init__(self, provider, latencies, runs, discovered=None):
        self.provider = provider
        self.latencies = latencies
        self.runs = runs
        self.probed = []
        self.discovered = discovered or []

    def status(self, settings):
        return {
            "id": self.provider,
            "label": self.provider.title(),
            "enabled": settings.providers[self.provider],
            "available": True,
            "client": "fake",
            "message": "fake",
            "supportsCustomServers": True,
        }

    def discover(self, settings):
        return self.discovered

    def probe(self, server, settings, progress=None):
        self.probed.append(server.server_id)
        latency = self.latencies[server.server_id]
        jitter = 1.0
        return ProbeResult(
            server=server,
            latency=latency,
            jitter=jitter,
            samples=[latency - 1, latency, latency + 1],
            score=latency + 0.25,
        )

    def run(self, server, settings, progress=None):
        self.runs.append((self.provider, server.server_id))
        if progress is not None:
            progress.sample("download", 100.0, 0.5, 50.0)
        return SpeedResult(
            provider=self.provider,
            timestamp="2026-11-26T00:00:00+00:00",
            client_ip="192.0.2.1",
            server=server,
            latency=self.latencies[server.server_id],
            jitter=1.0,
            download=100.0,
            upload=20.0,
        )


class SelectionTests(unittest.TestCase):
    def setUp(self):
        history = mock.patch.object(
            SpeedtestOrchestrator,
            "_history_snapshot",
            return_value=({}, {}, ""),
        )
        history.start()
        self.addCleanup(history.stop)

    def configured_settings(self):
        return Settings(
            default_provider="cloudflare",
            selection_mode="adaptive",
            providers={
                "cloudflare": True,
                "librespeed": True,
                "ookla": True,
                "ndt7": False,
                "iperf3": False,
            },
            ookla_consent=True,
            servers=[
                Server(
                    provider="ookla",
                    name="Ookla custom",
                    server_id="100",
                    uuid="ookla-uuid",
                    source="custom",
                ),
                Server(
                    provider="librespeed",
                    name="Libre custom",
                    server_id="libre",
                    uuid="libre-uuid",
                    base_url="https://speed.example.test",
                    source="custom",
                ),
                Server(
                    provider="cloudflare",
                    name="Cloudflare edge",
                    server_id="edge",
                    uuid="cloudflare-uuid",
                    base_url="https://speed.cloudflare.com",
                    source="custom",
                ),
            ],
            ping_samples=3,
            probe_workers=3,
        )

    def test_auto_chooses_lowest_median_latency_across_providers(self):
        runs = []
        adapters = {
            "ookla": FakeAdapter("ookla", {"100": 40.0}, runs),
            "librespeed": FakeAdapter("librespeed", {"libre": 10.0}, runs),
            "cloudflare": FakeAdapter("cloudflare", {"edge": 20.0}, runs),
        }
        orchestrator = SpeedtestOrchestrator(self.configured_settings(), adapters)
        result = orchestrator.run("auto", "auto")
        self.assertEqual(result["provider"], "librespeed")
        self.assertEqual(runs, [("librespeed", "libre")])
        self.assertEqual(result["selection"]["method"], "adaptive-provider-ranking")
        self.assertEqual(len(result["selection"]["probes"]), 3)

    def test_adaptive_ignores_the_default_network_in_close_calls(self):
        runs = []
        adapters = {
            "ookla": FakeAdapter("ookla", {"100": 40.0}, runs),
            "librespeed": FakeAdapter("librespeed", {"libre": 10.0}, runs),
            "cloudflare": FakeAdapter("cloudflare", {"edge": 12.0}, runs),
        }
        orchestrator = SpeedtestOrchestrator(
            self.configured_settings(),
            adapters,
        )
        with mock.patch.object(
            orchestrator,
            "_history_snapshot",
            return_value=({}, {}, ""),
        ):
            server, selection, probes = orchestrator.select_best("auto")
        self.assertEqual(server.provider, "librespeed")
        self.assertEqual(selection["mode"], "adaptive")
        self.assertNotIn("providerPreference", selection["selectionFactors"]["weights"])
        self.assertEqual(probes[0].server.provider, "librespeed")

    def test_default_network_first_tries_ookla_before_other_networks(self):
        settings = self.configured_settings()
        settings.default_provider = "ookla"
        settings.selection_mode = "preferred"
        runs = []
        adapters = {
            "ookla": FakeAdapter("ookla", {"100": 40.0}, runs),
            "cloudflare": FakeAdapter("cloudflare", {"edge": 20.0}, runs),
            "librespeed": FakeAdapter("librespeed", {"libre": 10.0}, runs),
        }
        result = SpeedtestOrchestrator(settings, adapters).run()
        self.assertEqual(runs, [("ookla", "100")])
        self.assertEqual(result["selection"]["method"], "default-network-first")
        self.assertEqual(result["selection"]["probes"][0]["provider"], "ookla")

    def test_default_network_first_skips_unconsented_ookla(self):
        settings = self.configured_settings()
        settings.default_provider = "ookla"
        settings.selection_mode = "preferred"
        settings.ookla_consent = False
        runs = []
        ookla = OoklaAdapter()
        ookla._client_cache = {"id": "official", "version": "1.2.0.84", "official": True}
        adapters = {
            "ookla": ookla,
            "cloudflare": FakeAdapter("cloudflare", {"edge": 20.0}, runs),
            "librespeed": FakeAdapter("librespeed", {"libre": 10.0}, runs),
        }
        with mock.patch.object(ookla, "_command") as command:
            SpeedtestOrchestrator(settings, adapters).run()
        command.assert_not_called()
        self.assertEqual(runs, [("cloudflare", "edge")])

    def test_default_network_first_can_try_a_permitted_ookla_id_without_a_probe(self):
        settings = self.configured_settings()
        settings.default_provider = "ookla"
        settings.selection_mode = "preferred"
        runs = []

        class NoEndpointAdapter(FakeAdapter):
            def probe(self, server, settings, progress=None):
                return ProbeResult(server, error="No endpoint for a preflight")

            def run(self, server, settings, progress=None):
                runs.append((self.provider, server.server_id))
                raise ProviderUnavailableError("Test transfer failed")

        adapters = {
            "ookla": NoEndpointAdapter("ookla", {"100": 40.0}, runs),
            "cloudflare": FakeAdapter("cloudflare", {"edge": 20.0}, runs),
            "librespeed": FakeAdapter("librespeed", {"libre": 10.0}, runs),
        }
        result = SpeedtestOrchestrator(settings, adapters).run()
        self.assertEqual(runs, [("ookla", "100"), ("cloudflare", "edge")])
        self.assertEqual(result["selection"]["initialTarget"]["provider"], "ookla")
        self.assertEqual(result["selection"]["latency"], 20.0)

    def test_adaptive_selection_can_override_cloudflare_with_history(self):
        runs = []
        adapters = {
            "ookla": FakeAdapter("ookla", {"100": 40.0}, runs),
            "librespeed": FakeAdapter("librespeed", {"libre": 10.0}, runs),
            "cloudflare": FakeAdapter("cloudflare", {"edge": 9.0}, runs),
        }
        orchestrator = SpeedtestOrchestrator(
            self.configured_settings(),
            adapters,
        )
        history = {
            "cloudflare": {
                "throughput": 25.0,
                "latency": 8.0,
                "runs": 5,
                "timestamp": "2026-11-29",
            },
            "librespeed": {
                "throughput": 900.0,
                "latency": 9.0,
                "runs": 5,
                "timestamp": "2026-11-29",
            },
            "ookla": {
                "throughput": 400.0,
                "latency": 30.0,
                "runs": 5,
                "timestamp": "2026-11-29",
            },
        }
        with mock.patch.object(
            orchestrator,
            "_history_snapshot",
            return_value=(history, {}, ""),
        ):
            server, selection, _ = orchestrator.select_best("auto")
        self.assertEqual(server.provider, "librespeed")
        self.assertEqual(selection["selectionFactors"]["historyRuns"], 5)

    def test_adaptive_history_excludes_disabled_providers(self):
        settings = self.configured_settings()
        settings.providers["ookla"] = False
        adapters = {
            "cloudflare": FakeAdapter("cloudflare", {"edge": 11.0}, []),
            "librespeed": FakeAdapter("librespeed", {"libre": 10.0}, []),
        }
        orchestrator = SpeedtestOrchestrator(settings, adapters)
        history = {
            "cloudflare": {
                "throughput": 100.0,
                "latency": 9.0,
                "runs": 5,
                "timestamp": "2026-11-29",
            },
            "librespeed": {
                "throughput": 200.0,
                "latency": 9.0,
                "runs": 5,
                "timestamp": "2026-11-29",
            },
            "ookla": {
                "throughput": 1000.0,
                "latency": 30.0,
                "runs": 5,
                "timestamp": "2026-11-29",
            },
        }
        with mock.patch.object(
            orchestrator,
            "_history_snapshot",
            return_value=(history, {}, ""),
        ):
            server, selection, _ = orchestrator.select_best("auto")
        self.assertEqual(server.provider, "librespeed")
        self.assertEqual(selection["selectionFactors"]["historyRisk"], 0)

    def test_latency_mode_does_not_read_history(self):
        settings = self.configured_settings()
        settings.selection_mode = "latency"
        settings.providers["ookla"] = False
        adapters = {
            "cloudflare": FakeAdapter("cloudflare", {"edge": 20.0}, []),
            "librespeed": FakeAdapter("librespeed", {"libre": 10.0}, []),
        }
        orchestrator = SpeedtestOrchestrator(settings, adapters)
        with mock.patch.object(
            orchestrator,
            "_history_snapshot",
            side_effect=AssertionError("latency mode must not read history"),
        ):
            server, selection, _ = orchestrator.select_best("auto")
        self.assertEqual(server.provider, "librespeed")
        self.assertEqual(selection["method"], "lowest-live-latency")

    def test_disabled_provider_is_not_probed(self):
        settings = self.configured_settings()
        settings.providers["librespeed"] = False
        runs = []
        adapters = {
            "ookla": FakeAdapter("ookla", {"100": 40.0}, runs),
            "librespeed": FakeAdapter("librespeed", {"libre": 1.0}, runs),
            "cloudflare": FakeAdapter("cloudflare", {"edge": 20.0}, runs),
        }
        orchestrator = SpeedtestOrchestrator(settings, adapters)
        result = orchestrator.run("auto", "auto")
        self.assertEqual(result["provider"], "cloudflare")
        self.assertEqual(adapters["librespeed"].probed, [])

    def test_stale_refresh_preserves_disabled_public_server(self):
        disabled = Server(
            provider="librespeed",
            name="Disabled public",
            server_id="disabled",
            base_url="https://disabled.example.test",
            source="public",
            enabled=False,
        )
        enabled = Server(
            provider="librespeed",
            name="New public",
            server_id="new",
            base_url="https://new.example.test",
            source="public",
        )
        moved_disabled = Server(
            provider="librespeed",
            name="Moved disabled public",
            server_id="disabled",
            base_url="https://moved.example.test",
            source="public",
        )
        settings = Settings(
            providers={"ookla": False, "librespeed": True, "cloudflare": False},
            servers=[disabled],
            last_refresh=0,
        )
        adapter = FakeAdapter(
            "librespeed",
            {"new": 12.0},
            [],
            [moved_disabled, enabled],
        )
        orchestrator = SpeedtestOrchestrator(settings, {"librespeed": adapter})
        servers = orchestrator.servers_for_provider("librespeed")[0]
        self.assertEqual([server.server_id for server in servers], ["new"])

    def test_unavailable_public_target_is_not_selectable(self):
        target = Server(
            provider="librespeed",
            name="Offline public",
            server_id="offline",
            base_url="https://offline.example.test",
            source="public",
            enabled=True,
            available=False,
        )
        settings = Settings(
            providers={"ookla": False, "librespeed": True, "cloudflare": False},
            servers=[target],
            last_refresh=int(time.time()),
        )
        orchestrator = SpeedtestOrchestrator(
            settings,
            {"librespeed": FakeAdapter("librespeed", {"offline": 10.0}, [])},
        )
        servers, warnings = orchestrator.servers_for_provider("librespeed")
        self.assertEqual(servers, [])
        self.assertTrue(warnings)

    def test_public_discovery_rejects_invalid_endpoint_records(self):
        valid = Server(
            provider="librespeed",
            name="Valid",
            server_id="valid",
            base_url="https://speed.example.test",
            download_path="backend/garbage.php",
        )
        invalid = Server(
            provider="librespeed",
            name="Unsafe",
            server_id="unsafe",
            base_url="file:///tmp/speedtest",
        )
        invalid_path = Server(
            provider="librespeed",
            name="Invalid path",
            server_id="invalid-path",
            base_url="https://speed.example.test",
            ip_path="other:lookup",
        )
        adapter = FakeAdapter("librespeed", {"valid": 10.0}, [], [valid, invalid, invalid_path])
        orchestrator = SpeedtestOrchestrator(
            Settings(providers={"ookla": False, "librespeed": True, "cloudflare": False}),
            {"librespeed": adapter},
        )
        payload = orchestrator.discover("librespeed")
        self.assertEqual(len(payload["servers"]), 1)
        self.assertTrue(any("invalid public target" in warning for warning in payload["warnings"]))

    def test_auto_retries_next_provider_when_chosen_transfer_fails(self):
        runs = []

        class FailingAdapter(FakeAdapter):
            def run(self, server, settings, progress=None):
                raise ProviderUnavailableError("simulated transfer failure")

        adapters = {
            "ookla": FakeAdapter("ookla", {"100": 80.0}, runs),
            "librespeed": FailingAdapter("librespeed", {"libre": 5.0}, runs),
            "cloudflare": FakeAdapter("cloudflare", {"edge": 20.0}, runs),
        }
        with tempfile.TemporaryDirectory() as directory, mock.patch.dict(
            os.environ, {"OPNSENSE_SPEEDTEST_HISTORY": str(Path(directory) / "speedtest.csv")}
        ):
            result = SpeedtestOrchestrator(self.configured_settings(), adapters).run("auto", "auto")
            append_result(result)
            saved = json.loads(read_log(1)[0][13])["selection"]
        self.assertEqual(result["provider"], "cloudflare")
        self.assertEqual(saved, result["selection"])
        self.assertEqual(saved["method"], "latency-fallback")
        self.assertEqual(saved["mode"], "adaptive")
        self.assertEqual(saved["initialTarget"]["provider"], "librespeed")
        self.assertEqual(saved["latency"], 20)
        self.assertEqual(saved["probes"][0]["latencySamples"], [4, 5, 6])
        self.assertEqual(saved["probes"][0]["sampleCount"], 3)
        endpoints = {probe["provider"]: probe.get("serverUrl") for probe in saved["probes"]}
        self.assertEqual(endpoints["librespeed"], "https://speed.example.test")
        self.assertEqual(endpoints["cloudflare"], "https://speed.cloudflare.com")
        self.assertIsNone(endpoints["ookla"])
        self.assertTrue(saved["fallbackErrors"])

    def test_auto_retries_next_provider_when_output_parsing_fails(self):
        runs = []

        class MalformedAdapter(FakeAdapter):
            def run(self, server, settings, progress=None):
                raise ValueError("malformed provider payload")

        adapters = {
            "ookla": FakeAdapter("ookla", {"100": 80.0}, runs),
            "librespeed": MalformedAdapter("librespeed", {"libre": 5.0}, runs),
            "cloudflare": FakeAdapter("cloudflare", {"edge": 20.0}, runs),
        }
        result = SpeedtestOrchestrator(
            self.configured_settings(), adapters
        ).run("auto", "auto")
        self.assertEqual(result["provider"], "cloudflare")
        self.assertIn("malformed provider payload", result["selection"]["fallbackErrors"][0])

    def test_legacy_numeric_ookla_selection_does_not_discover_servers(self):
        runs = []

        class NoDiscoveryAdapter(FakeAdapter):
            def discover(self, settings):
                raise AssertionError("numeric Ookla selection must not discover servers")

        adapter = NoDiscoveryAdapter("ookla", {"12345": 15.0}, runs)
        settings = Settings(
            providers={"ookla": True, "librespeed": False, "cloudflare": False}
        )
        result = SpeedtestOrchestrator(settings, {"ookla": adapter}).run("ookla", "12345")
        self.assertEqual(runs, [("ookla", "12345")])
        self.assertEqual(result["provider"], "ookla")

    def test_legacy_zero_keeps_provider_automatic_selection(self):
        runs = []
        adapter = FakeAdapter("ookla", {"": 15.0}, runs)
        settings = Settings(
            providers={"ookla": True, "librespeed": False, "cloudflare": False}
        )
        SpeedtestOrchestrator(settings, {"ookla": adapter}).run("ookla", "0")
        self.assertEqual(runs, [("ookla", "")])
        self.assertEqual(adapter.probed, [])

    def test_empty_provider_discovery_is_not_reported_as_refreshed(self):
        empty = FakeAdapter("ookla", {}, [], [])
        cloud = Server(
            provider="cloudflare",
            name="Cloudflare edge",
            server_id="edge",
            base_url="https://speed.cloudflare.com",
        )
        cloudflare = FakeAdapter("cloudflare", {"edge": 10.0}, [], [cloud])
        result = SpeedtestOrchestrator(
            Settings(
                providers={"cloudflare": True, "ookla": True},
                ookla_consent=True,
            ),
            {"ookla": empty, "cloudflare": cloudflare},
        ).discover("all")
        self.assertEqual(result["providers"], ["cloudflare"])
        self.assertTrue(any("no public servers" in warning for warning in result["warnings"]))

    def test_version_response_keeps_legacy_ookla_contract(self):
        adapter = FakeAdapter("ookla", {}, [])
        result = SpeedtestOrchestrator(Settings(), {"ookla": adapter}).legacy_ookla_version()
        self.assertEqual(result, {"version": "cli", "message": "fake"})

    def test_about_reports_package_runtime_and_no_python_dependencies(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "speedtest-version.json"
            path.write_text(
                json.dumps(
                    {
                        "product_version": "1.0_9",
                        "product_hash": "abc123",
                        "product_abi": "26.7",
                        "product_arch": "amd64",
                    }
                ),
                encoding="utf-8",
            )
            with mock.patch.dict(
                os.environ,
                {"OPNSENSE_SPEEDTEST_VERSION": str(path)},
            ):
                about = SpeedtestOrchestrator(Settings()).about()
        self.assertEqual(about["package"]["product_version"], "1.0_9")
        self.assertTrue(about["runtime"]["python"])
        self.assertTrue(about["runtime"]["openssl"])
        self.assertEqual(about["thirdPartyPythonDependencies"], [])

    def test_orchestrator_records_live_progress_for_ui_polling(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "progress.json"
            reporter = ProgressReporter(str(path))
            runs = []
            adapters = {
                "ookla": FakeAdapter("ookla", {"100": 40.0}, runs),
                "librespeed": FakeAdapter("librespeed", {"libre": 10.0}, runs),
                "cloudflare": FakeAdapter("cloudflare", {"edge": 20.0}, runs),
            }
            result = SpeedtestOrchestrator(
                self.configured_settings(),
                adapters,
                progress=reporter,
            ).run("auto", "auto")
            self.assertGreater(len(result["selection"].get("probes", [])), 0)
            self.assertTrue(result["samples"])
            with mock.patch.dict(
                os.environ,
                {"OPNSENSE_SPEEDTEST_PROGRESS": str(path)},
            ):
                state = read_progress()
            self.assertFalse(state["active"])
            self.assertEqual(state["phase"], "complete")
            self.assertEqual(state["result"]["samples"][0]["direction"], "download")


class HistoryTests(unittest.TestCase):
    def test_clear_truncates_active_history_without_replacing_its_inode(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "speedtest.csv"
            with mock.patch.dict(
                os.environ, {"OPNSENSE_SPEEDTEST_HISTORY": str(path)}
            ):
                append_result({"timestamp": "2026-11-30T00:00:00Z"})
                inode = path.stat().st_ino
                clear_history()
                self.assertEqual(path.stat().st_ino, inode)
                self.assertEqual(read_log(), [])
                with path.open("r", encoding="utf-8", newline="") as stream:
                    self.assertEqual(next(csv.reader(stream)), FIELDS)

    def test_history_migrates_to_the_standard_opnsense_data_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "var/db/speedtest/speedtest.csv"
            legacy = Path(directory) / "usr/local/opnsense/speedtest.csv"
            legacy.parent.mkdir(parents=True)
            with legacy.open("w", encoding="utf-8", newline="") as stream:
                csv.writer(stream).writerow(FIELDS)
            with mock.patch.object(history, "DEFAULT_HISTORY_PATH", str(target)), \
                    mock.patch.object(history, "LEGACY_HISTORY_PATH", str(legacy)), \
                    mock.patch.object(history, "history_path", return_value=str(target)):
                history.ensure_history()
                self.assertTrue(target.is_file())
                self.assertEqual(target.read_bytes(), legacy.read_bytes())
                history.clear_history()
                self.assertFalse(legacy.exists())
                self.assertTrue(target.exists())

    def test_legacy_import_keeps_concurrent_appends_and_never_exposes_partial_copy(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "data/speedtest.csv"
            legacy = Path(directory) / "legacy.csv"
            with legacy.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(history.LEGACY_FIELDS)
                writer.writerow([1764115200, "", "1", "Legacy", "", 100, 20, 5, ""])
            copy = history.shutil.copyfileobj
            interleave = True

            def copy_with_concurrent_append(source, destination):
                nonlocal interleave
                if interleave:
                    interleave = False
                    destination.write(source.readline())
                    destination.flush()
                    self.assertFalse(target.exists())
                    append_result(
                        {"timestamp": "2026-11-30T00:00:00Z", "servername": "Concurrent"}
                    )
                copy(source, destination)

            with mock.patch.object(history, "DEFAULT_HISTORY_PATH", str(target)), \
                    mock.patch.object(history, "LEGACY_HISTORY_PATH", str(legacy)), \
                    mock.patch.object(history, "history_path", return_value=str(target)), \
                    mock.patch.object(history.shutil, "copyfileobj", side_effect=copy_with_concurrent_append):
                rows = read_log()
            self.assertEqual([row[3] for row in rows], ["Concurrent", "Legacy"])

    def test_large_adaptive_evidence_survives_history_reads_and_appends(self):
        with tempfile.TemporaryDirectory() as directory, mock.patch.dict(
            os.environ, {"OPNSENSE_SPEEDTEST_HISTORY": str(Path(directory) / "speedtest.csv")}
        ):
            probes = [
                {
                    "provider": provider,
                    "serverId": str(index),
                    "serverUrl": f"https://example.test/{index}/" + "path/" * 300,
                    "latency": 10.25,
                }
                for provider in PROVIDER_LABELS
                for index in range(100)
            ]
            append_result(
                {
                    "timestamp": "2026-11-30T00:00:00Z",
                    "selection": {"mode": "adaptive", "probes": probes},
                }
            )
            append_result({"timestamp": "2026-11-29T00:00:00Z"})
            details = read_log()[0][13]
            self.assertGreater(len(details), 128 * 1024)
            self.assertEqual(json.loads(details)["selection"]["probes"], probes)
            self.assertEqual(history.statistics_result()["samples"], 2)

    def test_oversized_history_evidence_is_rejected_without_writing_a_bad_row(self):
        with tempfile.TemporaryDirectory() as directory, mock.patch.dict(
            os.environ, {"OPNSENSE_SPEEDTEST_HISTORY": str(Path(directory) / "speedtest.csv")}
        ):
            append_result({"timestamp": "2026-11-29T00:00:00Z", "download": 100})
            with self.assertRaisesRegex(SpeedtestError, "DetailsJson"):
                append_result(
                    {
                        "timestamp": "2026-11-30T00:00:00Z",
                        "warnings": ["x" * (8 * 1024 * 1024)],
                    }
                )
            self.assertEqual([row[5] for row in read_log()], ["100"])

    def test_legacy_csv_is_migrated_without_losing_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "speedtest.csv"
            with path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(FIELDS[:12])
                writer.writerow(
                    [1764115200, "192.0.2.1", "1", "Old", "GB", 100, 20, 5, "https://example.test"]
                )
            with mock.patch.dict(os.environ, {"OPNSENSE_SPEEDTEST_HISTORY": str(path)}):
                rows = read_log()
                append_result(
                    {
                        "timestamp": "2026-11-26T00:00:00+00:00",
                        "provider": "librespeed",
                        "clientip": "192.0.2.2",
                        "serverid": "2",
                        "servername": "New",
                        "country": "US",
                        "download": 200,
                        "upload": 40,
                        "latency": 8,
                        "jitter": 1,
                        "link": "",
                        "selection": {"method": "manual"},
                        "engine": "standard-library",
                        "packetLoss": 0.5,
                        "packetLossMethod": "provider",
                        "client": {
                            "ip": "192.0.2.2",
                            "city": "Atlanta",
                            "region": "Georgia",
                            "country": "US",
                            "org": "Example ISP",
                        },
                        "serverDetails": {"id": "2", "name": "New"},
                        "network": {"protocol": "HTTP"},
                        "samples": [{"direction": "download", "mbps": 200, "time": 1}],
                    }
                )
                self.assertEqual(len(read_log()), 2)
                with path.open("r", encoding="utf-8", newline="") as stream:
                    reader = csv.reader(stream)
                    self.assertEqual(next(reader), FIELDS)
                    newest = list(reader)[-1]
                    self.assertEqual(newest[12], "standard-library")
                    self.assertEqual(json.loads(newest[13])["client"]["city"], "Atlanta")
                    self.assertEqual(newest[14], "0.5")
                clear_history()
            self.assertEqual(path.exists(), True)

    def test_progress_file_records_live_samples_and_final_result(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "progress.json"
            reporter = ProgressReporter(str(path))
            reporter.start("librespeed", "53")
            reporter.update("measuring-download", "Measuring download at 500 Mbps", 50)
            reporter.sample("download", 500.0, 1.25, 50.0)
            reporter.complete({"provider": "librespeed", "download": 500.0, "upload": 100.0})
            with mock.patch.dict(os.environ, {"OPNSENSE_SPEEDTEST_PROGRESS": str(path)}):
                payload = read_progress()
            self.assertFalse(payload["active"])
            self.assertEqual(payload["phase"], "complete")
            self.assertEqual(payload["result"]["samples"][0]["direction"], "download")


if __name__ == "__main__":
    unittest.main()
