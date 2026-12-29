"""Classify tests from their history."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum

from .model import Outcome
from .store import Record


class Verdict(StrEnum):
    STABLE = "stable"
    FLAKY = "flaky"
    BROKEN = "broken"


@dataclass(frozen=True)
class TestStats:
    test_id: str
    verdict: Verdict
    attempts: int
    failures: int
    flaky_commits: int
    file: str = ""


def analyze(records: Iterable[Record]) -> list[TestStats]:
    by_test: dict[str, list[Record]] = defaultdict(list)
    for record in records:
        if record.outcome is not Outcome.SKIPPED:
            by_test[record.test_id].append(record)
    return [_stats(test_id, history) for test_id, history in sorted(by_test.items())]


def _stats(test_id: str, history: list[Record]) -> TestStats:
    outcomes: dict[str, set[bool]] = defaultdict(set)
    for record in history:
        outcomes[record.commit].add(record.outcome.is_failure)
    # Passing and failing on the same code is direct evidence of flakiness.
    flaky_commits = sum(1 for seen in outcomes.values() if len(seen) == 2)
    failures = sum(r.outcome.is_failure for r in history)

    if flaky_commits:
        verdict = Verdict.FLAKY
    elif history[-1].outcome.is_failure:
        verdict = Verdict.BROKEN
    else:
        verdict = Verdict.STABLE

    return TestStats(
        test_id=test_id,
        verdict=verdict,
        attempts=len(history),
        failures=failures,
        flaky_commits=flaky_commits,
        file=next((r.file for r in reversed(history) if r.file), ""),
    )
