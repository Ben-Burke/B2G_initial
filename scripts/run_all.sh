#!/usr/bin/env bash
set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

PYTHON="${REPO_ROOT}/.venv/bin/python3"
[[ -x "$PYTHON" ]] || PYTHON="python3"

tmp_log="$(mktemp)"
trap 'rm -f "$tmp_log"' EXIT

total=0
failed_suites=()

for script in scripts/run_*.py; do
    [[ -f "$script" ]] || continue
    ((total++))

    echo "============================================================"
    echo "Running: $script"
    echo "============================================================"

    "$PYTHON" "$script" 2>&1 | tee "$tmp_log"
    rc=${PIPESTATUS[0]}

    if (( rc != 0 )); then
        failed_suites+=("$script (exit $rc)")
    elif grep -q '^\[FAIL\]' "$tmp_log"; then
        failed_suites+=("$script (test failures)")
    fi
    echo
    sleep "${SUITE_DELAY:-0}"
done

echo "============================================================"
echo "Suites run: $total | Failed suites: ${#failed_suites[@]}"
if (( ${#failed_suites[@]} > 0 )); then
    printf '  - %s\n' "${failed_suites[@]}"
    exit 1
fi
echo "All suites passed."
