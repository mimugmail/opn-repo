# Hardware Health package proposal

This proposal accompanies [mimugmail/opn-repo#331](https://github.com/mimugmail/opn-repo/issues/331), which has the feature summary and screenshots. This change documents what to review before adding the package. It does not add a build target, install a package, or change the repository catalog.

## Candidate package

| Item | Proposed requirement |
| --- | --- |
| Package | `os-hardware-health` 0.3.0, Apache-2.0 |
| Initial target | `FreeBSD:15:amd64`; the candidate was exercised on OPNsense 26.7.10 / FreeBSD 15.1. No older-release or arm64 support is implied. |
| Runtime dependencies | `sqlite3` from the target package repositories. Rust is a build-time tool, not a firewall runtime dependency. |
| Optional tools | `smartmontools`, `dmidecode`, `curl`, and `x86info` remain optional. Feature toggles do not install or remove packages. |
| Installation behavior | One local sampler schedule. Package hooks do not restart configd, the WebGUI, or networking. Removal leaves administrator settings, local history, and native logs and RRD data intact. |

Hardware Health adds **Reporting → Hardware** and the **Hardware Vitals** widget. Its scope is physical hardware evidence, not system capacity, gateway reachability, or failover control. There is some overlap with the narrower NVMe widget request in [mimugmail/opn-repo#297](https://github.com/mimugmail/opn-repo/issues/297); neither proposal needs to replace the other.

## Source and build requirements

The candidate does not yet have a public source release. Before accepting a package, use a publicly readable, immutable release with license notices and a recorded checksum. Verify the archive can be fetched without private credentials. Keep a reproducible build tied to the exact source revision and target ABI; do not treat an opaque `.pkg` as the only reviewable input.

If tracked source is preferred, `sysutils/hardware-health` would follow the source layout used by [mimugmail/opn-repo#192](https://github.com/mimugmail/opn-repo/pull/192). If the build is handled separately, record the source and build provenance with that package. This proposal does not choose between those workflows for the maintainer.

## Publication checks

1. **Check the archive on a matching builder.** Confirm the name, version, origin, `FreeBSD:15:amd64` ABI, file ownership, and dependency list with `pkg info -F`. Record the SHA-256. Make sure the plugin does not list itself in its generated conflicts; [mimugmail/opn-repo#318](https://github.com/mimugmail/opn-repo/pull/318) documents that registration failure.
2. **Exercise the lifecycle in a disposable OPNsense 26.7 VM.** Run fresh install, same-name replacement, and removal. Verify native registration, the report and widget permissions, a fresh sample, and a single cron entry. Check that replacement preserves existing settings and SQLite history, including disabled optional readers, and that an ordinary browser reload shows the installed assets.
3. **Check the staged catalog separately.** Confirm the package is listed for the target ABI and that a native package-manager dry run resolves SQLite without replacing unrelated packages. A successful build alone does not establish catalog availability; see [mimugmail/opn-repo#300](https://github.com/mimugmail/opn-repo/issues/300) and [mimugmail/opn-repo#326](https://github.com/mimugmail/opn-repo/pull/326).

Publish only after the exact release passes these checks. This proposal can be reviewed without changing the existing package set.
