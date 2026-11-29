# Speedtest for OPNsense

Speedtest measures WAN download, upload, latency, jitter, and target quality
through interchangeable public and custom measurement networks. The interface
provides provider-first labels:

- Ookla
- LibreSpeed
- Cloudflare

Technical connection and client details are shown in **Sources and targets >
About Speedtest**, where they can be viewed without cluttering the normal
network selection controls. The package follows the native OPNsense
`os-<service>` convention and is named `os-speedtest`.

Target lists are refreshed automatically when the page first opens, when an
enabled network has no saved targets, or when the configured refresh interval
expires. Public target on/off choices survive refreshes, and custom targets are
not removed.

## User interface

- **Measure** runs an automatic or explicitly selected test, reports live
  status, updates the gauges with available transfer samples, and retains the
  run timeline after completion.
- **Results** lists saved measurements, supports text filtering, and exposes
  provider-supplied client, ISP, network, target, selection, and geo data.
- **Sources and targets** controls enabled networks, selection behavior, public
  list URLs, and two separate target catalogs:
  - **Public targets** are provider-managed, sanitized on refresh, and cannot
    be edited or deleted. Operators can only include or exclude them. A target's
    availability and inclusion preference are preserved separately, so a
    temporarily missing target cannot silently become included again.
  - **Custom targets** are operator-managed and retain normal add/edit/delete
    controls after provider-specific validation. Base URLs are normalized to
    HTTP(S) origin/path form and reject embedded credentials, query strings,
    fragments, control characters, and backslashes; endpoint paths stay relative.

Providers that expose only final totals show a truthful status/elapsed-time view
until completion. Providers that expose streamed progress drive the live
throughput graph and gauges in real time.

Measurement engines are implementation details. The plugin uses a compatible
native engine when available and otherwise uses its standard-library fallback.
Core UI, configuration, model validation, configd APIs, ACL, history, and
dashboard behavior remain native OPNsense PHP/Python components. A native
helper engine is used only where its protocol requires sustained high-throughput
I/O or access to kernel TCP metrics.

Rust is therefore an implementation choice for a standalone measurement
helper, not an alternative OPNsense framework. Keeping the MVC, models,
configd actions, ACL, syslog integration, and package lifecycle native makes
the plugin easy to move into the OPNsense core tree later. A helper should be a
separate, versioned executable with a documented BSD/Apache-compatible output
contract; it should not own configuration or OPNsense UI state.

Runtime history is stored under `/var/db/speedtest`. Installing `os-speedtest`
from the former `os-speedtest-community` package migrates that history while
the existing OPNsense `speedtest` configuration section remains unchanged.
Start, completion, and failure events use the OPNsense `speedtest` syslog
facility and are available through **Reporting > Speedtest > Log File**.

### Provider architecture

| Provider | Discovery | Engine | Measured outputs | Default |
| --- | --- | --- | --- | --- |
| Ookla | Official native CLI | Official external CLI | Download, upload, latency, jitter; packet loss when supplied | Enabled |
| LibreSpeed | Public JSON or custom endpoints | Standard library or optional Rust CLI | HTTP download, upload, latency, jitter | Enabled |
| Cloudflare | Automatic edge target | Standard library; optional Rust UDP diagnostic | HTTP download/upload; latency; optional UDP/STUN loss | Enabled |
| M-Lab NDT7 | Locate v2 | Optional official/compatible native NDT7 client | TCP download/upload and minimum RTT; retransmit metadata | Disabled; consent required |
| iperf3 | Operator-managed only | OPNsense `iperf3` package | TCP download/upload; UDP offered-rate throughput, jitter, packet loss | Disabled |

Each adapter implements the same `status`, `discover`, `probe`, and `run`
contract and returns the same normalized result fields. The orchestrator owns
cross-provider probing, target preference, fallback, history, and live progress;
provider code owns only its wire protocol and output parser.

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
providers. The adapter accepts the official M-Lab Go client's JSON or the
Apache-licensed Rust `ndt7-client` JSON. The optional installer pins the Rust
helper, but an upstream distribution can instead package the official Go
client without changing the adapter. The recommended integration rate is no
more than four NDT7 runs per day.

**iperf3 has no official public-server catalog.** Its servers are intentionally
custom targets. TCP mode estimates bidirectional capacity; UDP mode reports
loss/jitter at the explicitly configured offered rate and is not presented as
link capacity. The standard OPNsense `iperf3` package supplies the client.

OpenSpeedTest is deliberately not enabled as a public network because it has no
official CLI/result contract or public discovery API. Its self-hosted HTTP
layout can be represented as a custom endpoint once a provider-specific
adapter is desired. Fast.com, Apple responsiveness, and other token-gated,
browser-dependent, or unmaintained interfaces are not reverse engineered.

### Cloudflare and Rust

Cloudflare's official `@cloudflare/speedtest` engine is browser-only: its
throughput timings depend on `PerformanceResourceTiming`, and its official
packet-loss path uses WebRTC/TURN. Running that JavaScript on the firewall would
measure the browser's route instead of OPNsense's route, so the browser engine
is not bundled.

Speedtest therefore uses an independent standard-library HTTP adapter for live
Cloudflare download/upload graphs. When an external `cloudflare-speed-cli`
binary is present, the plugin may additionally run its UDP/STUN diagnostic with
zero-byte transfer durations. Results are explicitly labeled `udp-stun`; this
is a useful native approximation, not a claim of Cloudflare's browser/TURN
measurement.

`cloudflare-speed-cli` is a separate GPL-3.0 program and is not linked into or
copied into the BSD-licensed plugin. The optional Rust engine build installs it
as an external executable, and About Speedtest identifies the version, role,
and license. If unavailable, the normal Cloudflare HTTP test remains fully
functional but reports packet loss as not supplied.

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
opn_speedtest.py                 # Native Ookla automatic selection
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
configctl speedtest install-rust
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

The repository uses the OPNsense BSD make plugin framework:

```sh
bmake -C net-mgmt/speedtest package
pkg delete -fy os-speedtest os-speedtest-community
pkg add work/pkg/os-speedtest-*.pkg
```

Focused Python tests run with:

```sh
python3 -m unittest discover \
  -s net-mgmt/speedtest/tests -p 'test_*.py'
```
