#!/bin/sh

set -eu

SCRIPTSDIR=$(CDPATH='' cd -- "$(dirname "$0")" && pwd)
PLUGINSDIR=$(CDPATH='' cd -- "${SCRIPTSDIR}/.." && pwd)
MAKE=${MAKE:-make}

usage()
{
	echo "Usage:" >&2
	echo "  $0 list --scope full" >&2
	echo "  $0 list --scope changed --base <commit> [--head <commit>]" >&2
	echo "  $0 run" >&2
	exit 2
}

package_roots()
{
	(
		cd "${PLUGINSDIR}"
		find . \
		    \( -path './.git' -o -path '*/work' \) -prune -o \
		    -type f -name Makefile -print |
		    sed 's|^\./||' |
		    awk -F/ 'NF == 3 { print $1 "/" $2 }' |
		    LC_ALL=C sort -u
	)
}

changed_packages()
{
	base=$1
	head=$2

	git -C "${PLUGINSDIR}" rev-parse --verify "${base}^{commit}" >/dev/null
	git -C "${PLUGINSDIR}" rev-parse --verify "${head}^{commit}" >/dev/null
	base=$(git -C "${PLUGINSDIR}" merge-base "${base}" "${head}")

	changed=$("${SCRIPTSDIR}/ci-git.sh" paths "${base}" "${head}" --)

	while IFS= read -r path; do
		case "${path}" in
		Makefile|Mk/*|Scripts/*|Templates/*|Keywords/*|ruleset.xml|\
		.github/workflows/opnsense.yml|.github/ci/*)
			package_roots
			return
			;;
		esac
	done <<EOF
${changed}
EOF

	while IFS= read -r path; do
		package=$(printf '%s\n' "${path}" |
		    awk -F/ 'NF >= 2 { print $1 "/" $2 }')
		if [ -n "${package}" ] &&
		    [ -f "${PLUGINSDIR}/${package}/Makefile" ]; then
			printf '%s\n' "${package}"
		fi
	done <<EOF | LC_ALL=C sort -u
${changed}
EOF
}

select_packages()
{
	scope=
	base=
	head=HEAD

	while [ "$#" -gt 0 ]; do
		case "$1" in
		--scope)
			[ "$#" -ge 2 ] || usage
			scope=$2
			shift 2
			;;
		--base)
			[ "$#" -ge 2 ] || usage
			base=$2
			shift 2
			;;
		--head)
			[ "$#" -ge 2 ] || usage
			head=$2
			shift 2
			;;
		*)
			usage
			;;
		esac
	done

	case "${scope}" in
	full)
		package_roots
		;;
	changed)
		[ -n "${base}" ] || usage
		changed_packages "${base}" "${head}"
		;;
	*)
		usage
		;;
	esac
}

cleanup_test_fixture()
{
	rm -f "${fixture_dir}/bin/phpunit" \
	    "${fixture_dir}/tests/.phpunit.result.cache"
	rmdir "${fixture_dir}/bin" "${fixture_dir}/tests" "${fixture_dir}"
}

verify_test_failure_propagates()
{
	package=$1
	fixture_dir=$(mktemp -d "${TMPDIR:-/tmp}/opn-repo-ci.XXXXXX")
	trap cleanup_test_fixture EXIT HUP INT TERM

	mkdir -p "${fixture_dir}/bin" "${fixture_dir}/tests"
	cat > "${fixture_dir}/bin/phpunit" <<-'EOF'
#!/bin/sh
touch .phpunit.result.cache
exit 23
EOF
	chmod 755 "${fixture_dir}/bin/phpunit"

	if PATH="${fixture_dir}/bin:${PATH}" \
	    "${MAKE}" -C "${PLUGINSDIR}/${package}" \
	    TESTDIR="${fixture_dir}/tests" test; then
		echo ">>> The test target unexpectedly hid a phpunit failure." >&2
		exit 1
	fi

	if [ -e "${fixture_dir}/tests/.phpunit.result.cache" ]; then
		echo ">>> The test target did not remove its phpunit cache." >&2
		exit 1
	fi

	cleanup_test_fixture
	trap - EXIT HUP INT TERM
}

changed_file()
{
	grep -Fxq -e "$1" <<EOF
${changed_files}
EOF
}

changed_package()
{
	expected=$1

	while IFS= read -r candidate; do
		case "${candidate}" in
		"${expected}"/*)
			return 0
			;;
		esac
	done <<EOF
${changed_files}
EOF

	return 1
}

check_changed_style()
{
	while IFS= read -r changed_source; do
		[ -f "${PLUGINSDIR}/${changed_source}" ] || continue
		case "${changed_source}" in
		*/src/etc/inc/*.php|*/src/etc/inc/*.inc|*/src/opnsense/*.php)
			/usr/local/bin/phpcs \
			    --standard="${PLUGINSDIR}/../core/ruleset.xml" \
			    "${PLUGINSDIR}/${changed_source}"
			;;
		*/src/*.py)
			/usr/local/bin/pycodestyle-3.13 --ignore=E501 \
			    "${PLUGINSDIR}/${changed_source}"
			;;
		esac
	done <<EOF
${changed_files}
EOF
}

check_sweep_diff()
{
	baseline="${PLUGINSDIR}/.github/ci/sweep-baseline.txt"
	[ -f "${baseline}" ] || {
		echo ">>> Missing sweep baseline: ${baseline}" >&2
		exit 1
	}

	changes=$("${SCRIPTSDIR}/ci-git.sh" paths --)
	failed=
	while IFS= read -r sweep_file; do
		[ -n "${sweep_file}" ] || continue
		if changed_file "${sweep_file}"; then
			echo ">>> Sweep changed a file modified by this change: ${sweep_file}" >&2
			git --literal-pathspecs -C "${PLUGINSDIR}" diff -- "${sweep_file}" >&2
			failed=yes
		elif ! grep -Fxq -e "${sweep_file}" "${baseline}"; then
			echo ">>> Sweep changed a file outside the known baseline: ${sweep_file}" >&2
			git --literal-pathspecs -C "${PLUGINSDIR}" diff -- "${sweep_file}" >&2
			failed=yes
		else
			echo ">>> Known sweep baseline: ${sweep_file}"
		fi
	done <<EOF
${changes}
EOF

	[ -z "${failed}" ] || exit 1

	git -C "${PLUGINSDIR}" restore --worktree -- .
	if ! git -C "${PLUGINSDIR}" diff --quiet; then
		echo ">>> Could not restore sweep changes before packaging." >&2
		exit 1
	fi
}

run_packages()
{
	packages=${CI_PACKAGES-}

	[ -n "${packages}" ] || {
		echo ">>> CI_PACKAGES is not set." >&2
		exit 2
	}
	[ -n "${CI_BASE_SHA-}" ] && [ -n "${CI_HEAD_SHA-}" ] || {
		echo ">>> CI_BASE_SHA and CI_HEAD_SHA are required for package checks." >&2
		exit 2
	}
	changed_files=$("${SCRIPTSDIR}/ci-git.sh" paths "${CI_BASE_SHA}" "${CI_HEAD_SHA}" --)

	if ! git -C "${PLUGINSDIR}" diff --quiet ||
	    ! git -C "${PLUGINSDIR}" diff --cached --quiet; then
		echo ">>> The package repository must be clean before CI." >&2
		exit 1
	fi

	verified_roots=$(package_roots)
	first_package=$(printf '%s\n' "${verified_roots}" | sed -n '1p')
	[ -n "${first_package}" ] || {
		echo ">>> No package Makefiles found." >&2
		exit 1
	}
	verify_test_failure_propagates "${first_package}"

	if [ "${packages}" = __NONE__ ]; then
		echo ">>> No tracked package roots need source checks for this change."
		exit 0
	fi

	for package in ${packages}; do
		case "${package}" in
		[a-z0-9]*/*)
			;;
		*)
			echo ">>> Invalid package root: ${package}" >&2
			exit 2
			;;
		esac
		[ -f "${PLUGINSDIR}/${package}/Makefile" ] || {
			echo ">>> Package root does not exist: ${package}" >&2
			exit 2
		}
	done

	echo ">>> Checking package metadata, lint, tests, and style:"
	for package in ${packages}; do
		printf '    %s\n' "${package}"
	done
	for package in ${packages}; do
		echo ">>> Entering ${package}"
		"${MAKE}" -C "${PLUGINSDIR}/${package}" check
		"${MAKE}" -C "${PLUGINSDIR}/${package}" lint
		"${MAKE}" -C "${PLUGINSDIR}/${package}" test
		"${MAKE}" -C "${PLUGINSDIR}/${package}" style
	done

	check_changed_style

	for package in ${packages}; do
		"${MAKE}" -C "${PLUGINSDIR}/${package}" sweep
	done

	echo ">>> Checking sweep drift while preserving the documented baseline."
	check_sweep_diff

	echo ">>> Building and validating package archives:"
	package_baseline="${PLUGINSDIR}/.github/ci/package-baseline.txt"
	[ -f "${package_baseline}" ] || {
		echo ">>> Missing package build baseline: ${package_baseline}" >&2
		exit 1
	}
	for package in ${packages}; do
		if grep -Fxq "${package}" "${package_baseline}" &&
		    ! changed_package "${package}"; then
			echo ">>> Skipping unchanged package build baseline: ${package}"
			continue
		fi

		for stale in "${PLUGINSDIR}/${package}"/work/pkg/*.pkg; do
			[ -f "${stale}" ] || continue
			rm -f "${stale}"
		done

		echo ">>> Packaging ${package}"
		"${MAKE}" -C "${PLUGINSDIR}/${package}" package

		artifact=
		for candidate in "${PLUGINSDIR}/${package}"/work/pkg/*.pkg; do
			[ -f "${candidate}" ] || continue
			[ -z "${artifact}" ] || {
				echo ">>> Multiple package artifacts in ${package}/work/pkg." >&2
				exit 1
			}
			artifact=${candidate}
		done
		[ -n "${artifact}" ] || {
			echo ">>> Package target produced no archive for ${package}." >&2
			exit 1
		}

		/usr/local/sbin/pkg info -F "${artifact}" >/dev/null
		/usr/local/sbin/pkg install -n -y -l "${artifact}"
		echo ">>> Package archive verified: ${artifact}"
	done

	git -C "${PLUGINSDIR}" diff --exit-code
}

[ "$#" -gt 0 ] || usage
command=$1
shift

case "${command}" in
list)
	select_packages "$@"
	;;
run)
	[ "$#" -eq 0 ] || usage
	run_packages
	;;
*)
	usage
	;;
esac
