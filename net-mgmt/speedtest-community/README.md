# Speedtest for OPNsense

Speedtest measures WAN throughput, latency, and jitter using public and custom
targets. This update keeps the existing `os-speedtest-community` package in
[mimugmail/opn-repo](https://github.com/mimugmail/opn-repo). The plugin is
distinct from the optional `speedtest` command-line client.

## Installation

When `os-speedtest-community` is available for your OPNsense release in the enabled
community repository, install it from **System > Firmware > Plugins**, or run
`pkg install -r mimugmail os-speedtest-community`. To try the source before it is
published, use the [local package build](#package-build) below.

Open **Reporting > Speedtest** to run a test. Cloudflare and
LibreSpeed work without installing another client. Speedtest.net is the
configured default on new installations but does not run until explicitly
acknowledged, enabled, and usable. Review each provider's terms and data
handling under **Advanced** before enabling it.

### Upgrade `os-speedtest-community`

An existing `os-speedtest-community` installation can upgrade in place when
the update is published. Do not remove the plugin or its standalone clients
before upgrading.

1. Back up the OPNsense configuration. If present, save a separate copy of
   the legacy history at
   `/usr/local/opnsense/scripts/OPNsense/speedtest/speedtest.csv` and any
   existing `/var/db/speedtest/speedtest.csv`.
2. Upgrade through **System > Firmware**, or run
   `pkg upgrade -r mimugmail os-speedtest-community`. If testing locally,
   add the built package in place.
3. Check `pkg info -e os-speedtest-community`, `configctl speedtest providers`, and
   `configctl speedtest showrecent`. If there is no new history file, the
   first history read imports the old CSV. Existing new history is not
   overwritten. The model retains the Speedtest configuration and turns off
   legacy provider flags that lack required consent.

If you installed an earlier preview named `os-speedtest`, back up your data
and remove that preview before installing `os-speedtest-community`. The two
names share files and cannot be installed side by side. This extra step does
not apply to upstream installations of `os-speedtest-community`.

The `speedtest` configd namespace and `/ui/speedtest` location are unchanged.
Numeric legacy tests such as `configctl speedtest run 0` still select Ookla
and now require acknowledgement. For scheduled tests that use the configured
automatic network policy, use `configctl speedtest run-provider auto auto`.

Target lists are refreshed automatically when the page first opens, when an
enabled network has no saved targets, or when the configured refresh interval
expires. Public target on/off choices survive refreshes, and custom targets are
not removed.

## User interface

- **Overview** starts an automatic test in one click. The three meters update
  from live readings, then show the final measurements. Open **Measurement
  details** to see the transfer timeline, selected target, reported packet
  loss, route lookup, and target checks. One measurement runs at a time.
- **Results** charts the last 20 measurements and shows aggregate download,
  upload, and latency statistics. It lists up to 5,000 results and lets you
  filter by network, server, or other saved details. Times are rendered in the
  browser's local timezone while UTC values remain available in tooltips and
  stored history. **Export CSV** downloads the complete local history.
  **Clear history** deletes both the current history and any remaining legacy
  CSV.
- **Traffic shaping** manages opt-in scheduled measurements and automatic WAN
  pipe updates from recent successful results. Existing shaper rules are
  detected by interface and direction; pipe creation requires a separate
  confirmed action. The update history records why each pipe changed or was
  kept.
- **Advanced** controls automatic selection, providers, and target catalogs. To
  run one test without changing your defaults, select
  **Network source** and **Measurement target**, then click **Run with these
  options**. Provider settings list capabilities and link to provider policies
  and terms. **About Speedtest** shows the installed package, build hash, ABI,
  architecture, and any separately supplied measurement clients.
- Add the **Speedtest** widget to the OPNsense dashboard for the latest
  measurement and average latency, download, and upload.

Providers that expose only final totals show status and elapsed time until
completion, without placeholder speeds. Motion follows the browser's
reduced-motion preference.

### Selection details and saved evidence

In **Results**, click **View** on a row to see the completed measurements,
transfer timeline, and the same selection evidence as the live view. For an
Adaptive run, the explanation shows why the winning target ranked first and
plots recorded latency probes for comparison. Attempts that failed during
transfer are distinguished from the original ranking.

Expand **Target checks by provider** for alphabetical provider and server lists.
Each item shows measured latency, jitter, sample count, and any Adaptive score
inputs that were recorded, or the probe error. Provider names link to their
sites and eligible targets link to their HTTP(S) endpoints. A matching current
catalog endpoint may be linked for older results and is labeled accordingly.
The list order does not change the selection ranking.

<details>
<summary>Screenshots</summary>

The Overview during a measurement:

![Download, upload, and latency gauges with upload in progress](docs/screenshots/overview.png)

The Adaptive explanation in a saved result. Server names are redacted; the
probe measurements and scores are unchanged.

![Adaptive target score, latency samples, and target checks in a saved result](docs/screenshots/adaptive.png)

</details>

### Configure providers and targets

**Public targets** come from the enabled providers' catalogs and cannot be
edited or deleted. Use **Check updates** for one provider or **Check provider
catalog updates** for all of them. Automatic checks use the configured
interval and also look for missing catalogs. **Included** is the operator's
choice; **Available** reflects catalog presence. A refresh updates provider
data without resetting exclusions or deleting custom targets. Reachability is
checked during selection, so catalog presence alone does not guarantee success.

**Custom targets** can be added, edited, removed, or disabled. Use a target
compatible with the selected provider:

| Provider | Custom target fields |
| --- | --- |
| Cloudflare / LibreSpeed | HTTP(S) **Base URL** and optional relative download, upload, latency, and IP paths for the compatible backend. |
| Speedtest.net (Ookla) | Numeric **Network target id** and, if known, a host/port for the latency preflight. |
| iperf3 | Server **Host**, optional **Port**, **Transport** (TCP or UDP), and the offered rate for a UDP test. |
| M-Lab NDT7 | No custom targets; use the configured Locate API. |

HTTP providers use only HTTP(S) requests, with backend paths relative to the
target's base URL. Target base URLs must not contain credentials, query strings,
fragments, control characters, or backslashes. Change the **Edge endpoint**, **Public catalog
URL**, or **Locate API URL** in the respective provider settings only if you
intend to use another compatible service. Advanced automatic settings also
control the candidate limit per provider, latency samples, probe timeout and
concurrency, transfer duration, and parallel streams. Transfer settings apply
only to engines that support them.

### Schedule, shape, and troubleshoot

Use **Traffic shaping > Scheduled measurements** to create one to six evenly
spaced overnight intervals. Each interval runs the configured number of
automatic tests through the same provider and target selection policy as a
one-click test. The plugin does not create cron jobs until the operator saves
and applies the schedule. Automatic shaping can be enabled separately; it runs
35 minutes after the last scheduled interval, which exceeds the scheduler's
worst-case five-test timeout and prevents it from reading an incomplete batch.

Shaping uses the best valid result of each hour and then each day to reduce the
effect of busy periods and slow targets. Lowering is immediate once the result
is below the configured change threshold. Raising waits for repeated healthy
days and a conservative raise window. The selected interface's shaper pipes
are discovered through enabled rules; ambiguous or missing pipes stop the
update without changing configuration. **Create shaper** creates default
FQ-CoDel pipes, queues, and rules for directions that do not have one, with the
firewall address excluded so the Speedtest does not measure an already shaped
path. On WAN-address changes, that exclusion is refreshed by the plugin hook.
MSS clamping and every pipe update remain explicit, logged operations.

With OPNsense local logging enabled, use **System > Log Files > Speedtest**
to inspect start, completion, and failure messages. Select **Informational**
to see normal starts and completions; **Warning** filters those out.
Provider state, failed probes, and transfer warnings also help explain missing
targets or results. The route details record the firewall's resolved route
when available; measurements do not bind traffic to a specific WAN or address
family or change routing. Traffic-shaper writes are made only through the
opt-in controls described above.

The UI, MVC controllers, configuration model, validation, configd actions, ACL,
syslog integration, history, scheduling, and orchestration use OPNsense-standard
PHP and Python code. HTTP/WebSocket adapters use the Python standard library.
The only external measurement executables are optional provider packages:
the Speedtest.net/Ookla CLI and OPNsense's `iperf3` package. Neither is
required to install `os-speedtest-community`. A compatible pre-existing `speedtest` or
`speedtest-cli` is reused without changing its ownership; the adapter
selects the official or legacy command/JSON format from `--version` output. The
legacy client is run without its optional result-sharing upload so a share
service outage does not fail an otherwise completed measurement.
If an existing client cannot start, Speedtest reports the error and leaves
that installation untouched.
Packages installed through Speedtest are marked in the plugin's private data
directory. Enabling a provider with a missing native client installs its
declared provider dependency automatically; disabling it removes that package
only when Speedtest installed it, no enabled provider uses it, and no other
installed package depends on it. The manual install/remove controls remain
available for retry and recovery. Disable the provider before uninstalling the
plugin if its package is no longer wanted.

Runtime history is stored under `/var/db/speedtest`.
Following OPNsense package behavior, operator configuration, history, and
logs survive upgrades or a normal uninstall so reinstalling does not erase
measurements. Ephemeral progress/lock files are removed during deinstall, and
the existing **Clear history** action provides an explicit data purge. Provider
packages use the normal OPNsense package lifecycle; pre-existing packages remain
operator-owned. Packages installed by Speedtest, and their ownership markers,
remain installed across a normal plugin uninstall/reinstall so later removal
does not mistake them for operator-owned packages.

### Provider architecture

| Provider | Discovery | Engine | Measured outputs | Default |
| --- | --- | --- | --- | --- |
| Speedtest.net (Ookla) | Official or compatible legacy CLI | Optional CLI, installed on demand | Download, upload, latency, jitter; packet loss when supplied | Default network after acknowledgement; inactive until then |
| LibreSpeed | Public JSON or custom endpoints | OPNsense Python standard library | HTTP download, upload, latency, jitter | Enabled |
| Cloudflare | Automatic edge target | OPNsense Python standard library | HTTP download/upload; latency; packet loss not supplied | Enabled |
| M-Lab NDT7 | Locate v2 | OPNsense Python TLS/WebSocket client | TCP download/upload and minimum RTT; retransmit metadata | Disabled; consent required |
| iperf3 | Operator-managed only | Optional OPNsense `iperf3` package, installed on demand | TCP download/upload; UDP offered-rate throughput, jitter, packet loss | Disabled |

Provider cards link to each operator's site, source, policy, and terms. The
plugin deliberately surfaces trust and data-flow differences:

- Speedtest.net/Ookla's proprietary CLI EULA is personal/non-commercial and
  restricts use on routers or other non-personal network devices. Saving an
  explicit acknowledgement enables the provider; clearing it disables the
  provider. Only acknowledge if the terms allow use on your appliance. An
  already installed, compatible FreeBSD `speedtest-cli` can be reused.
- LibreSpeed is LGPL software, but public servers are independently operated;
  the plugin does not enable telemetry or result sharing.
- Cloudflare's service page documents IP truncation and anonymized measurement
  sharing. Its `/__down`/`/__up` endpoints are not a versioned CLI contract.
- M-Lab publishes NDT results and client/router IP data under CC0. The plugin
  requires explicit consent.
- iperf3 is an operator-managed peer-to-peer test with no public service and no
  automatic publication by the adapter.

Each adapter implements the same `status`, `discover`, `probe`, and `run`
contract and returns the same normalized result fields. The orchestrator owns
cross-provider probing, target preference, fallback, history, and live progress;
provider code owns only its wire protocol and output parser.

**Default network first** is the initial policy. It tries the configured
network (Speedtest.net by default) when usable, then Cloudflare and LibreSpeed
if enabled. The installed model preserves an operator's saved selection
settings during upgrades. A usable target is ranked by latency and jitter
within its provider, and failed transfers can be retried on another network.

**Adaptive** does not favor any provider. It compares median probe latency
(60%), jitter (15%), and recent balanced download/upload throughput (25%),
giving sparse history less influence. Lower scores rank higher. The saved
result includes the target checks and a few ranked candidates' latency
traces, without duplicating transfer history or inventing samples for older
runs. A failed transfer is shown separately from the original ranking.
**Lowest live latency** compares latency and jitter without using history.
The CLI direct-run command honors the configured policy; numeric legacy
Ookla commands remain available for compatibility.

Adding a provider is intentionally small:

1. Register one `ProviderAdapter` implementation and label.
2. Declare capabilities and public/custom discovery support.
3. Add the provider option and only the provider-specific settings needed in the
   OPNsense model/form.
4. Parse live/final engine output into `SpeedResult`; do not add a parallel UI or
   history format.
5. Add fixtures for discovery, failure, consent, progress, and final output.

The API controllers validate provider tokens and discover enabled adapters from
configd rather than maintaining duplicate allowlists.

**M-Lab NDT7 is opt-in.** Enabling it requires the explicit acknowledgement
that M-Lab publishes measurement data and the client IP under its CC0 policy.
NDT7 target URLs contain short-lived Locate tokens; the plugin persists only
the hostname/location metadata and obtains fresh tokens for each test. It uses
one TCP stream, so multi-gigabit results can be lower than multi-stream
providers. The built-in WebSocket client verifies TLS, speaks the documented
NDT7 subprotocol, and has no third-party Python dependency. The recommended
integration rate is no more than four NDT7 runs per day.

**iperf3 has no official public-server catalog.** Its servers are intentionally
custom targets. TCP mode estimates bidirectional capacity; UDP mode reports
loss/jitter at the explicitly configured offered rate and is not presented as
link capacity. The native `iperf3` package supplies the client. Speedtest uses
an existing installation or installs the package when the provider is enabled.

OpenSpeedTest is deliberately not enabled as a public network because it has no
official CLI/result contract or public discovery API. Its self-hosted HTTP
layout can be represented as a custom endpoint once a provider-specific
adapter is desired. Fast.com, Apple responsiveness, and other token-gated,
browser-dependent, or unmaintained interfaces are not reverse engineered.

### Cloudflare

Cloudflare's official `@cloudflare/speedtest` engine is browser-only: its
throughput timings depend on `PerformanceResourceTiming`, and its official
packet-loss path uses WebRTC/TURN. Running that JavaScript on the firewall would
measure the browser's route instead of OPNsense's route, so the browser engine
is not bundled.

Speedtest therefore uses an OPNsense standard-library HTTP adapter for live
Cloudflare download/upload graphs. It does not claim a browser/TURN packet-loss
measurement: packet loss is recorded as not supplied.

## Direct CLI

The installed command-line wrapper is:

```sh
/usr/local/bin/python3 \
  /usr/local/opnsense/scripts/OPNsense/speedtest/opn_speedtest.py
```

Supported commands:

| Command | Purpose |
| --- | --- |
| `about` | Return package, runtime, engine, and dependency versions. |
| `version` | Return the legacy native CLI version response. |
| `providers` | Return enabled/available networks and capabilities. |
| `list [network]` | List targets. `network` is `all` or a provider id such as `ookla`, `librespeed`, `cloudflare`, `ndt7`, or `iperf3`. |
| `discover [network]` | Fetch public targets without running a transfer test. |
| `run [network] [target]` | Run a test. Omitting both starts automatic cross-network selection. |
| `progress` | Return current phase, elapsed time, percentage, and available live samples. |
| `results [limit]` | Return saved results as JSON-compatible row data; default 1000, maximum 10000. |
| `log [limit]` | Return recent saved results; default 50, maximum 5000. |
| `stat` | Return aggregate download, upload, latency, and sample counts. |
| `recent` | Return the newest result. |
| `clear` | Clear saved history. |

Legacy compatibility is retained:

```sh
opn_speedtest.py                 # Use the configured automatic selection policy
opn_speedtest.py 63762            # Specific numeric Ookla target
opn_speedtest.py run auto auto   # Cross-network automatic selection
```

## Configd / automation

The same commands are exposed through OPNsense `configctl`:

```sh
configctl speedtest version
configctl speedtest about
configctl speedtest providers
configctl speedtest serverlist-provider all
configctl speedtest discover all
configctl speedtest install-provider iperf3
configctl speedtest remove-provider remove-iperf3
configctl speedtest run-provider auto auto
configctl speedtest progress
configctl speedtest results 1000
configctl speedtest showstat
configctl speedtest showrecent
```

Legacy actions remain available for existing cron jobs:

```sh
configctl speedtest run 0
configctl speedtest run 63762
configctl speedtest serverlist
```

### HTTP API

Use OPNsense [API authentication](https://docs.opnsense.org/development/api.html)
with an account authorized for **Reporting: Speedtest**. That privilege grants
access to test and settings actions as well as result reads. Use `POST` to
start a test, clear history, manage optional clients, or change settings and catalogs.

| Path under `/api/speedtest/` | Purpose |
| --- | --- |
| `service/providerlist`, `service/serverlist/all`, `service/about` | Discover enabled providers, eligible targets, and installed components. |
| `service/run/auto/auto`, `service/progress` | Start an automatic test and check its live phase and samples. Substitute an enabled provider and an eligible target ID or UUID for a one-off test. |
| `service/showstat` (alias `service/stat`), `service/showrecent`, `service/results/100` | Read aggregate stats, the latest measurement, or the 100 latest results. |
| `download/csv` | Download the full measurement history. |
| `settings/get`, `settings/set`, `settings/toggle_provider/<provider>/<0-or-1>` | Read or change Speedtest options and provider state. Writes require authorization and do not bypass provider consent. |
| `settings/refresh_servers/<provider-or-all>/0` | Refresh stored catalog entries without running a transfer test. |
| `settings/search_public_server`, `settings/toggle_public_server/<uuid>` | List public targets or change their inclusion preference. |
| `settings/search_custom_server`, `settings/get_server/<uuid>`, `settings/add_server`, `settings/set_server/<uuid>`, `settings/del_server/<uuid>`, `settings/toggle_server/<uuid>` | List and manage custom measurement targets. |
| `service/installprovider/<provider>`, `service/removeprovider/<provider>` | Manage an eligible external client without touching unowned packages. |

## Results and privacy

The original CSV columns remain stable. New columns append the transfer
engine and a `DetailsJson` object containing:

- client IP and any provider-supplied hostname, ISP/network, city, region,
  country, coordinates, VPN status, and timezone;
- target ID, name, URL/host, location, country, sponsor, and edge information;
- selection candidates, live transfer samples, warnings, and provider-specific
  protocol/byte/TLS details.
- Packet loss is appended as a measured percentage plus method. It remains
  blank for providers that do not report packet loss.

History fields support up to 8,388,608 characters (8 MiB for serialized
evidence). Oversized results report a storage error without changing saved history.

History combines local probe and route observations with metadata returned by
the measurement provider. The plugin does not call a separate geolocation
service. Automatic selection can contact several enabled providers for
preflights before choosing one for the transfer. Each contacted provider can
see the connection as described in its policy.

History stays on the firewall unless you export or share it. A provider's
shareable URL is shown only when supplied; provider-side data and publication
are governed by that provider and are not deleted by **Clear history**.

## Package build

Build from the checkout root on OPNsense or a FreeBSD build host that matches
the target OPNsense ABI and architecture. The build uses the OPNsense BSD
make plugin framework:

```sh
bmake -C net-mgmt/speedtest-community package
```

The package is written to `net-mgmt/speedtest-community/work/pkg/`. Install the
exact `os-speedtest-community-<version>.pkg` you built with `pkg add`. For an
existing `os-speedtest-community` installation, upgrade in place. Remove an
`os-speedtest` preview first if you installed one.

Run the focused Python and JavaScript tests with:

```sh
python3 -m unittest discover \
  -s net-mgmt/speedtest-community/tests -p 'test_*.py'
node --test net-mgmt/speedtest-community/tests/test_speedtest_view.js
```
