#!/bin/sh

set -eu

SCRIPTSDIR=$(CDPATH='' cd -- "$(dirname "$0")" && pwd)
PLUGINSDIR=$(CDPATH='' cd -- "${SCRIPTSDIR}/.." && pwd)
TMPDIR_BASE=$(mktemp -d "${TMPDIR:-/tmp}/opn-ci-tests.XXXXXX")

cleanup()
{
	[ -d "${TMPDIR_BASE}" ] || return 0
	rm -rf "${TMPDIR_BASE}"
}
trap cleanup EXIT HUP INT TERM

fail()
{
	echo ">>> $*" >&2
	exit 1
}

assert_equal()
{
	expected=$1
	actual=$2
	message=$3

	[ "${actual}" = "${expected}" ] || {
		echo ">>> ${message}" >&2
		echo "expected: ${expected}" >&2
		echo "actual:   ${actual}" >&2
		exit 1
	}
}

selection_repo="${TMPDIR_BASE}/selection"
git init -q -b main "${selection_repo}"
git -C "${selection_repo}" config user.name "CI self-test"
git -C "${selection_repo}" config user.email "ci@example.invalid"
git -C "${selection_repo}" config core.quotePath true
unicode_stem=$(printf 'caf\303\251')
sweep_path="src/${unicode_stem} with spaces.txt"
mkdir -p \
    "${selection_repo}/.github/ci" \
    "${selection_repo}/Scripts" \
    "${selection_repo}/dns/a/src" \
    "${selection_repo}/net/b/src"
cp "${PLUGINSDIR}/Scripts/ci-git.sh" "${PLUGINSDIR}/Scripts/ci-packages.sh" \
    "${selection_repo}/Scripts/"
printf 'PLUGIN_NAME=a\n' > "${selection_repo}/dns/a/Makefile"
printf 'PLUGIN_NAME=b\n' > "${selection_repo}/net/b/Makefile"
printf 'base\n' > "${selection_repo}/dns/a/src/moved"
printf 'net/b\n' > "${selection_repo}/.github/ci/package-baseline.txt"
printf 'net/b/%s\n' "${sweep_path}" > "${selection_repo}/.github/ci/sweep-baseline.txt"
git -C "${selection_repo}" add .
git -C "${selection_repo}" commit -q -m base
base=$(git -C "${selection_repo}" rev-parse HEAD)
full=$(printf 'dns/a\nnet/b')

git -C "${selection_repo}" switch -q -c feature-merge "${base}"
printf 'feature\n' > "${selection_repo}/dns/a/src/${unicode_stem}.py"
git -C "${selection_repo}" add .
git -C "${selection_repo}" commit -q -m feature
feature=$(git -C "${selection_repo}" rev-parse HEAD)

git -C "${selection_repo}" switch -q main
printf 'base branch\n' > "${selection_repo}/net/b/src/base-only"
git -C "${selection_repo}" add .
git -C "${selection_repo}" commit -q -m "move base"
new_base=$(git -C "${selection_repo}" rev-parse HEAD)

actual=$(
	"${selection_repo}/Scripts/ci-packages.sh" list \
	    --scope changed --base "${new_base}" --head "${feature}"
)
assert_equal "dns/a" "${actual}" \
    "changed-package selection missed a Unicode path in the PR range"

git -C "${selection_repo}" switch -q -c feature-rename "${base}"
mkdir -p "${selection_repo}/net/b/src"
git -C "${selection_repo}" mv \
    dns/a/src/moved net/b/src/moved
git -C "${selection_repo}" commit -q -m rename
renamed=$(git -C "${selection_repo}" rev-parse HEAD)
actual=$(
	"${selection_repo}/Scripts/ci-packages.sh" list \
	    --scope changed --base "${base}" --head "${renamed}"
)
assert_equal "${full}" "${actual}" \
    "renamed paths did not select their old and new package roots"

for gate_path in \
    .github/workflows/opnsense.yml \
    .github/ci/package-baseline.txt
do
	git -C "${selection_repo}" switch -q main
	branch="gate-$(
		printf '%s\n' "${gate_path}" | tr '/.' '--'
	)"
	git -C "${selection_repo}" switch -q -c "${branch}" "${base}"
	mkdir -p "${selection_repo}/$(dirname "${gate_path}")"
	printf 'gate\n' > "${selection_repo}/${gate_path}"
	git -C "${selection_repo}" add .
	git -C "${selection_repo}" commit -q -m gate
	gate_head=$(git -C "${selection_repo}" rev-parse HEAD)
	actual=$(
		"${selection_repo}/Scripts/ci-packages.sh" list \
		    --scope changed --base "${base}" --head "${gate_head}"
	)
	assert_equal "${full}" "${actual}" \
	    "gate change did not select every package: ${gate_path}"
done

git -C "${selection_repo}" switch -q -c feature-dispatch "${base}"
mkdir -p "${selection_repo}/net/b/src"
printf 'feature\n' > "${selection_repo}/net/b/${sweep_path}"
git -C "${selection_repo}" add .
git -C "${selection_repo}" commit -q -m "change package source"
printf 'notes\n' > "${selection_repo}/notes.md"
git -C "${selection_repo}" add notes.md
git -C "${selection_repo}" commit -q -m "add documentation"
dispatch_head=$(git -C "${selection_repo}" rev-parse HEAD)
dispatch_base=$(
	"${selection_repo}/Scripts/ci-git.sh" base \
	    workflow_dispatch "${new_base}" "${dispatch_head}"
)
assert_equal "${base}" "${dispatch_base}" \
	    "manual selection did not use the target branch merge base"
for invalid_base in '' HEAD^; do
	if "${selection_repo}/Scripts/ci-git.sh" base \
	    workflow_dispatch "${invalid_base}" "${dispatch_head}" \
	    >/dev/null 2>&1
	then
		fail "manual selection accepted a missing or invalid comparison SHA"
	fi
done

mock_make="${TMPDIR_BASE}/fixture-make"
cat > "${mock_make}" <<-'EOF'
#!/bin/sh
set -eu
case "$3" in
TESTDIR=*)
	exit 23
	;;
sweep)
	if [ -n "${CI_TEST_SWEEP_PATH-}" ]; then
		printf 'swept\n' >> "$2/${CI_TEST_SWEEP_PATH}"
	fi
	;;
package)
	echo ">>> Reached mock package target." >&2
	exit 24
	;;
esac
EOF
chmod 755 "${mock_make}"
if output=$(
	MAKE="${mock_make}" CI_PACKAGES=net/b \
	    CI_BASE_SHA="${dispatch_base}" CI_HEAD_SHA="${dispatch_head}" \
	    "${selection_repo}/Scripts/ci-packages.sh" run 2>&1
); then
	fail "the earlier package change used the unchanged-package exception"
fi
case "${output}" in
*"Reached mock package target."*) ;;
*) fail "the changed package did not reach the package target: ${output}" ;;
esac

if output=$(
	MAKE="${mock_make}" CI_PACKAGES=net/b CI_TEST_SWEEP_PATH="${sweep_path}" \
	    CI_BASE_SHA="${dispatch_base}" CI_HEAD_SHA="${dispatch_head}" \
	    "${selection_repo}/Scripts/ci-packages.sh" run 2>&1
); then
	fail "sweep accepted changes to a modified path with Unicode and spaces"
fi
case "${output}" in
*"Sweep changed a file modified by this change: net/b/${sweep_path}"*) ;;
*) fail "sweep did not match the exact modified path: ${output}" ;;
esac

unsupported_path=$(printf 'dns/a/src/line\nbreak.txt')
printf 'unsupported\n' > "${selection_repo}/${unsupported_path}"
git -C "${selection_repo}" add -- "${unsupported_path}"
git -C "${selection_repo}" commit -q -m "add unsupported pathname"
if output=$(
	"${selection_repo}/Scripts/ci-packages.sh" list \
	    --scope changed --base "${dispatch_head}" --head HEAD 2>&1
); then
	fail "changed-package selection silently accepted a Git-quoted pathname"
fi
case "${output}" in
*"Unsupported Git-quoted pathname:"*) ;;
*) fail "expected an explicit pathname error: ${output}" ;;
esac

host_repo="${TMPDIR_BASE}/host"
git clone -q "${PLUGINSDIR}" "${host_repo}"
git -C "${host_repo}" config user.name "CI self-test"
git -C "${host_repo}" config user.email "ci@example.invalid"
git -C "${host_repo}" config core.quotePath true
cp "${PLUGINSDIR}/Scripts/ci-git.sh" "${host_repo}/Scripts/"
cp "${PLUGINSDIR}/Scripts/ci-host-checks.sh" "${host_repo}/Scripts/"
cp "${PLUGINSDIR}/Scripts/ci-self-tests.sh" "${host_repo}/Scripts/"
chmod 755 \
    "${host_repo}/Scripts/ci-git.sh" \
    "${host_repo}/Scripts/ci-host-checks.sh" \
    "${host_repo}/Scripts/ci-self-tests.sh"
git -C "${host_repo}" add Scripts/ci-git.sh Scripts/ci-host-checks.sh \
    Scripts/ci-self-tests.sh
if ! git -C "${host_repo}" diff --cached --quiet; then
	git -C "${host_repo}" commit -q -m "use working CI checks"
fi
range_base=$(git -C "${host_repo}" rev-parse HEAD)

CI_SKIP_SELF_TESTS=1 \
    "${host_repo}/Scripts/ci-host-checks.sh" \
    --base "${range_base}" --head "${range_base}"

printf 'trailing whitespace \n' > "${host_repo}/range-fixture.txt"
git -C "${host_repo}" add range-fixture.txt
git -C "${host_repo}" commit -q -m "bad whitespace"
bad_range=$(git -C "${host_repo}" rev-parse HEAD)
if CI_SKIP_SELF_TESTS=1 \
    "${host_repo}/Scripts/ci-host-checks.sh" \
    --base "${range_base}" --head "${bad_range}" \
    >/dev/null 2>&1
then
	fail "committed-range whitespace validation unexpectedly passed"
fi

printf 'clean\n' > "${host_repo}/range-fixture.txt"
git -C "${host_repo}" add range-fixture.txt
git -C "${host_repo}" commit -q -m "clean whitespace"
good_range=$(git -C "${host_repo}" rev-parse HEAD)
CI_SKIP_SELF_TESTS=1 \
    "${host_repo}/Scripts/ci-host-checks.sh" \
    --base "${range_base}" --head "${good_range}"

mkdir -p "${host_repo}/Scripts/zzz-ci-test"
printf 'if\n' > "${host_repo}/Scripts/zzz-ci-test/invalid.sh"
git -C "${host_repo}" add Scripts/zzz-ci-test/invalid.sh
git -C "${host_repo}" commit -q -m "bad shell"
bad_shell=$(git -C "${host_repo}" rev-parse HEAD)
if CI_SKIP_SELF_TESTS=1 \
    "${host_repo}/Scripts/ci-host-checks.sh" \
    --base "${good_range}" --head "${bad_shell}" \
    >/dev/null 2>&1
then
	fail "shell validation did not check every pathname"
fi

git -C "${host_repo}" rm -q Scripts/zzz-ci-test/invalid.sh
git -C "${host_repo}" commit -q -m "remove bad shell"
clean_shell=$(git -C "${host_repo}" rev-parse HEAD)
CI_SKIP_SELF_TESTS=1 \
    "${host_repo}/Scripts/ci-host-checks.sh" \
    --base "${bad_shell}" --head "${clean_shell}"

mkdir -p "${host_repo}/Scripts/zzz-ci-test"
mode_path="Scripts/zzz-ci-test/${unicode_stem} without mode.sh"
printf '#!/bin/sh\nexit 0\n' \
    > "${host_repo}/${mode_path}"
git -C "${host_repo}" add -- "${mode_path}"
git -C "${host_repo}" commit -q -m "add non-executable script"
nonexec_script=$(git -C "${host_repo}" rev-parse HEAD)
if output=$(
	CI_SKIP_SELF_TESTS=1 "${host_repo}/Scripts/ci-host-checks.sh" \
	    --base "${clean_shell}" --head "${nonexec_script}" 2>&1
); then
	fail "shell executable-mode validation unexpectedly passed"
fi
case "${output}" in
*"Executable script lost its mode: ${mode_path}"*) ;;
*) fail "host validation did not check the exact script path: ${output}" ;;
esac

chmod 755 "${host_repo}/${mode_path}"
git -C "${host_repo}" add -- "${mode_path}"
git -C "${host_repo}" commit -q -m "fix script mode"
exec_script=$(git -C "${host_repo}" rev-parse HEAD)
CI_SKIP_SELF_TESTS=1 \
    "${host_repo}/Scripts/ci-host-checks.sh" \
    --base "${nonexec_script}" --head "${exec_script}"

printf 'not-a-package\n' > "${host_repo}/new-artifact.pkg"
git -C "${host_repo}" add -f new-artifact.pkg
git -C "${host_repo}" commit -q -m "add binary package"
binary_package=$(git -C "${host_repo}" rev-parse HEAD)
if CI_SKIP_SELF_TESTS=1 \
    "${host_repo}/Scripts/ci-host-checks.sh" \
    --base "${exec_script}" --head "${binary_package}" \
    >/dev/null 2>&1
then
	fail "precompiled package unexpectedly passed without an exception"
fi

printf 'new-artifact.pkg\n' \
    >> "${host_repo}/.github/ci/binary-exceptions.txt"
git -C "${host_repo}" add .github/ci/binary-exceptions.txt
git -C "${host_repo}" commit -q -m "approve binary exception"
approved_binary=$(git -C "${host_repo}" rev-parse HEAD)
CI_SKIP_SELF_TESTS=1 \
    "${host_repo}/Scripts/ci-host-checks.sh" \
    --base "${exec_script}" --head "${approved_binary}"

baseline_number=0
for baseline in \
    .github/ci/package-baseline.txt \
    .github/ci/shellcheck-baseline.txt \
    .github/ci/sweep-baseline.txt
do
	baseline_number=$((baseline_number + 1))
	git -C "${host_repo}" switch -q -C \
	    "baseline-test-${baseline_number}" "${approved_binary}"
	printf 'new/exception-%s\n' "${baseline_number}" \
	    >> "${host_repo}/${baseline}"
	git -C "${host_repo}" add "${baseline}"
	git -C "${host_repo}" commit -q -m "grow source-gate baseline"
	grown_baseline=$(git -C "${host_repo}" rev-parse HEAD)
	if CI_SKIP_SELF_TESTS=1 \
	    "${host_repo}/Scripts/ci-host-checks.sh" \
	    --base "${approved_binary}" --head "${grown_baseline}" \
	    >/dev/null 2>&1
	then
		fail "source-gate baseline accepted a new exception: ${baseline}"
	fi
done

printf 'notes\n' > "${host_repo}/dispatch-notes.md"
git -C "${host_repo}" add dispatch-notes.md
git -C "${host_repo}" commit -q -m "add dispatch documentation"
dispatch_head=$(git -C "${host_repo}" rev-parse HEAD)
dispatch_base=$(
	"${host_repo}/Scripts/ci-git.sh" base \
	    workflow_dispatch "${approved_binary}" "${dispatch_head}"
)
CI_SKIP_SELF_TESTS=1 "${host_repo}/Scripts/ci-host-checks.sh" \
    --base "${grown_baseline}" --head "${dispatch_head}"
if output=$(
	CI_SKIP_SELF_TESTS=1 "${host_repo}/Scripts/ci-host-checks.sh" \
	    --base "${dispatch_base}" --head "${dispatch_head}" 2>&1
); then
	fail "manual range missed baseline growth before the documentation tip"
fi
case "${output}" in
*"Source-gate baselines cannot gain exceptions: ${baseline}"*) ;;
*) fail "host did not reject baseline growth in the full range: ${output}" ;;
esac

echo ">>> CI selection and committed-range self-tests passed."
