#!/usr/bin/env bash
# Shows a flaky test being detected, quarantined and gated.
set -euo pipefail

fixtures="$(cd "$(dirname "$0")/../tests/fixtures" && pwd)"
cd "$(mktemp -d)"

sunsetter ingest "$fixtures/pass.xml" --commit 1111111
sunsetter ingest "$fixtures/fail.xml" --commit 1111111
sunsetter report

sunsetter gate "$fixtures/fail.xml" || echo "-> gate blocks the unknown failure"
sunsetter quarantine add "shop.Checkout::test_payment" --owner "@payments" --reason "gateway timeout"
sunsetter gate "$fixtures/fail.xml" && echo "-> gate passes while quarantined"
