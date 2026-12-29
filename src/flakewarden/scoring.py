"""Classify tests from their history."""

import math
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
    score: float
    file: str = ""


def wilson_lower_bound(successes: int, total: int, z: float = 1.96) -> float:
    """Lower bound of the Wilson score interval for a proportion.

    Ranking by this instead of the raw ratio stops a test seen twice from
    outranking one with a long, well-established flaky record.
    """
    if total == 0:
        return 0.0
    p = successes / total
    centre = p + z * z / (2 * total)
    margin = z * math.sqrt((p * (1 - p) + z * z / (4 * total)) / total)
    return max(0.0, (centre - margin) / (1 + z * z / total))


def analyze(records: Iterable[Record]) -> list[TestStats]:
    by_test: dict[str, list[Record]] = defaultdict(list)
    for record in records:
        if record.outcome is not Outcome.SKIPPED:
            by_test[record.test_id].append(record)
    stats = [_stats(test_id, history) for test_id, history in by_test.items()]
    return sorted(stats, key=lambda s: (-s.score, s.test_id))


def _stats(test_id: str, history: list[Record]) -> TestStats:
    outcomes: dict[tuple[str, str], set[bool]] = defaultdict(set)
    for record in history:
        # A test that only fails on one platform is broken there, not flaky.
        outcomes[record.commit, record.environment].add(record.outcome.is_failure)
    # Passing and failing on the same code is direct evidence of flakiness.
    flaky_commits = sum(1 for seen in outcomes.values() if len(seen) == 2)
    failures = sum(r.outcome.is_failure for r in history)

    if flaky_commits:
        verdict = Verdict.FLAKY
    elif any(r.outcome.is_failure for r in {r.environment: r for r in history}.values()):
        verdict = Verdict.BROKEN
    else:
        verdict = Verdict.STABLE

    return TestStats(
        test_id=test_id,
        verdict=verdict,
        attempts=len(history),
        failures=failures,
        flaky_commits=flaky_commits,
        score=wilson_lower_bound(flaky_commits, len(outcomes)),
        file=next((r.file for r in reversed(history) if r.file), ""),
    )
