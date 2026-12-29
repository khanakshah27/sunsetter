#!/usr/bin/env bash
# Shows a flaky test being detected, quarantined and gated.
set -euo pipefail

fixtures="$(cd "$(dirname "$0")/../tests/fixtures" && pwd)"
cd "$(mktemp -d)"

flakewarden ingest "$fixtures/pass.xml" --commit 1111111
flakewarden ingest "$fixtures/fail.xml" --commit 1111111
flakewarden report

flakewarden gate "$fixtures/fail.xml" || echo "-> gate blocks the unknown failure"
flakewarden quarantine add "shop.Checkout::test_payment" --owner "@payments" --reason "gateway timeout"
flakewarden gate "$fixtures/fail.xml" && echo "-> gate passes while quarantined"
