#!/bin/sh
# Copyright (C) 2021 Miha Kralj
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
#
# 1. Redistributions of source code must retain the above copyright notice,
#    this list of conditions and the following disclaimer.
#
# 2. Redistributions in binary form must reproduce the above copyright
#    notice, this list of conditions and the following disclaimer in the
#    documentation and/or other materials provided with the distribution.
#
# THIS SOFTWARE IS PROVIDED ``AS IS'' AND ANY EXPRESS OR IMPLIED WARRANTIES,
# INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY
# AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE
# AUTHOR BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY,
# OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
# SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
# INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN
# CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE)
# ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
# POSSIBILITY OF SUCH DAMAGE.

set -eu

MANAGED_PACKAGE_DIR=${OPNSENSE_SPEEDTEST_MANAGED_PACKAGES:-/var/db/speedtest/managed-packages}

mark_managed_package() {
  mkdir -p "${MANAGED_PACKAGE_DIR}"
  touch "${MANAGED_PACKAGE_DIR}/$1"
}

reverse_dependency_count() {
  pkg query -e "%n = \"$1\"" '%#r'
}

remove_managed_package() {
  marker="${MANAGED_PACKAGE_DIR}/$1"
  if [ ! -f "${marker}" ]; then
    echo "$1 was not installed by Speedtest; preserving the existing package."
    return 0
  fi
  if ! dependent_count=$(reverse_dependency_count "$1"); then
    echo "Unable to check whether $1 is required; preserving the package." >&2
    return 1
  fi
  case "${dependent_count}" in
    '') ;; # Package is already absent.
    0) pkg -o AUTOREMOVE=no delete -y "$1" ;;
    *[!0-9]*)
      echo "Unable to verify the dependency count for $1; preserving the package." >&2
      return 1
      ;;
    *)
      printf '%s is still required by %s installed package(s); leaving it in place.\n' "$1" "${dependent_count}"
      return 0
      ;;
  esac
  rm -f "${marker}"
  rmdir "${MANAGED_PACKAGE_DIR}" 2>/dev/null || true
}

install_native_client() {
  existing_client=$(
    command -v speedtest 2>/dev/null ||
      command -v speedtest-cli 2>/dev/null ||
      true
  )
  if [ -n "${existing_client}" ]; then
    if ! "${existing_client}" --version >/dev/null 2>&1; then
      echo "The existing Speedtest.net client could not start and was left untouched. Repair that installation before retrying." >&2
      return 1
    fi
    echo "A compatible Speedtest.net client is already installed; preserving it."
    return 0
  fi
  if pkg info -e speedtest >/dev/null 2>&1; then
    echo "The speedtest package is already installed but no client was found. Repair that installation before retrying." >&2
    return 1
  fi
  OOKLA_URL=$(
    curl -fsSL "https://www.speedtest.net/apps/cli" |
      xmllint --html --xpath "string(//*[@id='freebsd']/pre/code[7]/text())" - 2>/dev/null |
      awk -F'"' '{print $2}'
  )
  case "${OOKLA_URL}" in
    https://install.speedtest.net/*.pkg) ;;
    *)
      echo "Unable to determine the current FreeBSD Speedtest package URL." >&2
      exit 1
      ;;
  esac
  if ! pkg info -e libidn2 >/dev/null 2>&1; then
    pkg install -y libidn2
    mark_managed_package libidn2
  fi
  pkg add "${OOKLA_URL}"
  mark_managed_package speedtest
  echo "Installed the official Speedtest CLI as an optional package."
}

install_iperf3() {
  if pkg info -e iperf3 >/dev/null 2>&1; then
    echo "iperf3 is already installed."
    return 0
  fi
  pkg install -y iperf3
  mark_managed_package iperf3
  echo "Installed iperf3 as an optional package."
}

case "${1-}" in
  http|socket|native|ookla)
    install_native_client
    ;;
  iperf3)
    install_iperf3
    ;;
  remove-ookla)
    remove_managed_package speedtest
    if [ -f "${MANAGED_PACKAGE_DIR}/libidn2" ]; then
      if ! speedtest_dependencies=$(reverse_dependency_count speedtest); then
        echo "Unable to verify that the Speedtest.net client is absent; preserving libidn2." >&2
        exit 1
      fi
      # Some Ookla packages do not declare their libidn2 dependency.
      if [ -n "${speedtest_dependencies}" ] || command -v speedtest >/dev/null 2>&1; then
        echo "Preserving libidn2 for the installed Speedtest.net client."
      else
        remove_managed_package libidn2
      fi
    fi
    ;;
  remove-iperf3)
    remove_managed_package iperf3
    ;;
  *)
    echo "Usage: $0 {native|iperf3|remove-ookla|remove-iperf3}" >&2
    exit 64
    ;;
esac

