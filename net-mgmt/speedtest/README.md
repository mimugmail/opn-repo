# Speedtest for OPNsense

Speedtest measures WAN throughput, latency, and jitter using public and custom
targets. This source builds `os-speedtest`, a replacement for
`os-speedtest-community` in [mimugmail/opn-repo](https://github.com/mimugmail/opn-repo).
The plugin is distinct from the optional `speedtest` command-line client.

## Installation

When `os-speedtest` is available for your OPNsense release in the enabled
community repository, install it from **System > Firmware > Plugins**, or run
`pkg install -r mimugmail os-speedtest`. To try the source before it is
published, use the [local package build](#package-build) below.

Open **Reporting > Speedtest > Measurement** to run a test. Cloudflare and
LibreSpeed work without installing another client. Speedtest.net is the
configured default on new installations but does not run until explicitly
acknowledged, enabled, and usable. Review each provider's terms and data
handling under **Advanced** before enabling it.

### Replace `os-speedtest-community`

The package rename is a one-time manual switch, not an automatic package
upgrade. The old and new packages share files and should not be installed
together.

1. Confirm the new package is available in the repository or have the built
   package ready locally. Back up the OPNsense configuration. If present,
   save a separate copy of the old history at
   `/usr/local/opnsense/scripts/OPNsense/speedtest/speedtest.csv` and any
   existing `/var/db/speedtest/speedtest.csv`.
2. Remove only the legacy plugin with `pkg delete os-speedtest-community`,
   then install `os-speedtest` as described above. Do not remove the
   standalone `speedtest` or `speedtest-cli` client just to switch plugins.
3. Check `pkg info -e os-speedtest`, `configctl speedtest providers`, and
   `configctl speedtest showrecent`. If there is no new history file, the
   first history read imports the old CSV. Existing new history is not
   overwritten. The model retains the Speedtest configuration and turns off
   legacy provider flags that lack required consent.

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
  details** to inspect the timeline, target, route, and target checks.
- **Results** shows recent throughput and averages, lists saved measurements,
  supports text filtering, and exposes provider-supplied client, ISP, network,
  target, selection, and geo data. For Adaptive runs, **View** opens the same
  selection evidence shown in the live result. Expand **Target checks by
  provider** for an alphabetical list of providers and their servers, with
  links to provider sites and known web endpoints. Older records can use a
  matched endpoint from the current catalog, labeled as such.
- **Advanced** can run a one-off test against a chosen network or target,
  configure automatic selection, manage providers and their prerequisites,
  and open the OPNsense scheduler. It links to each provider's data policy and
  terms and includes two separate target catalogs:
  - **Public targets** are provider-managed, sanitized on refresh, and cannot
    be edited or deleted. Operators can only include or exclude them. A target's
    availability and inclusion preference are preserved separately, so a
    temporarily missing target cannot silently become included again.
  - **Custom targets** are operator-managed and retain normal add/edit/delete
    controls after provider-specific validation. Base URLs are normalized to
    HTTP(S) origin/path form and reject embedded credentials, query strings,
    fragments, control characters, and backslashes; endpoint paths stay relative.

Providers that expose only final totals show status and elapsed time until
completion, without placeholder speeds. Motion follows the browser's
reduced-motion preference.

The UI, MVC controllers, configuration model, validation, configd actions, ACL,
syslog integration, history, scheduling, and orchestration use OPNsense-standard
PHP and Python code. HTTP/WebSocket adapters use the Python standard library.
The only external measurement executables are optional provider packages:
the Speedtest.net/Ookla CLI and OPNsense's `iperf3` package. Neither is
required to install `os-speedtest`. A compatible pre-existing `speedtest` or
`speedtest-cli` is reused without changing its ownership; the adapter
selects the official or legacy command/JSON format from `--version` output.
If an existing client cannot start, Speedtest reports the error and leaves
that installation untouched.
Packages installed through Speedtest are marked in the plugin's private data
directory. Enabling a provider with a missing native client installs its
declared provider dependency automatically; disabling it removes that package
only when Speedtest installed it and no enabled provider uses it. The manual
install/remove controls remain available for retry and recovery. Disable the
provider before uninstalling the plugin if its package is no longer wanted.

Runtime history is stored under `/var/db/speedtest`.
Start, completion, and failure events use the OPNsense `speedtest` syslog
facility and are available through **Reporting > Speedtest > Log File**.
Following OPNsense package behavior, operator configuration, history, and
logs survive upgrades or a normal uninstall so reinstalling does not erase
measurements. Ephemeral progress/lock files are removed during deinstall, and
the existing **Clear history** action provides an explicit data purge. Provider
packages use the normal OPNsense package lifecycle; pre-existing packages remain
operator-owned, while plugin-owned packages are reconciled before uninstall.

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
  requires consent; schedule no more than four automated tests per day, as
  recommended by M-Lab.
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

Only data supplied by the selected measurement network is recorded. The plugin
does not call a separate geolocation service. History stays local to the
OPNsense host and is removable from the Results tab or with the `clear`
command.

## Package build

Build from the checkout root on OPNsense or a FreeBSD build host that matches
the target OPNsense ABI and architecture. The build uses the OPNsense BSD
make plugin framework:

```sh
bmake -C net-mgmt/speedtest package
```

The package is written to `net-mgmt/speedtest/work/pkg/`. Install the exact
`os-speedtest-<version>.pkg` you built with `pkg add`. If the legacy plugin is
installed, follow the replacement steps above first. For an existing
`os-speedtest` installation, upgrade in place; do not delete it first.

Run the focused Python and JavaScript tests with:

```sh
python3 -m unittest discover \
  -s net-mgmt/speedtest/tests -p 'test_*.py'
node --test net-mgmt/speedtest/tests/test_speedtest_view.js
```
