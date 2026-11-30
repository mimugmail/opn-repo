#!/bin/sh

set -eu

SCRIPTSDIR=$(CDPATH='' cd -- "$(dirname "$0")" && pwd)
cd "${SCRIPTSDIR}/.."

comparison_base()
{
	[ "$#" -eq 3 ] || usage
	event=$1
	base=$2
	head=$3

	case "${event}" in
	workflow_dispatch)
		case "${base}" in
		*[!0-9a-fA-F]*) usage ;;
		esac
		[ "${#base}" -eq 40 ] || usage
		;;
	push)
		case "${base}" in
		''|0000000000000000000000000000000000000000)
			base="${head}^"
			;;
		esac
		;;
	pull_request)
		;;
	*)
		usage
		;;
	esac

	git merge-base -- "${base}" "${head}" || {
		echo ">>> No comparison merge base for ${base} and ${head}." >&2
		exit 1
	}
}

diff_paths()
{
	paths=$(git -c core.quotePath=false diff --no-renames --name-only "$@")
	# C-quoted paths cannot be consumed as literal line-delimited records.
	while IFS= read -r path; do
		case "${path}" in
		\"*)
			printf '>>> Unsupported Git-quoted pathname: %s\n' "${path}" >&2
			exit 1
			;;
		'')
			;;
		*)
			printf '%s\n' "${path}"
			;;
		esac
	done <<EOF
${paths}
EOF
}

usage()
{
	echo "Usage: $0 base <event> <base-sha> <head-sha>" >&2
	echo "       $0 paths [<git diff options>]" >&2
	echo "Manual runs require a full comparison base commit SHA." >&2
	exit 2
}

case "${1-}" in
base)
	shift
	comparison_base "$@"
	;;
paths)
	shift
	diff_paths "$@"
	;;
*)
	usage
	;;
esac
