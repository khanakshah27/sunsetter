"""Decide whether a CI run should pass."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from .model import TestResult
from .quarantine import Entry, Quarantine


@dataclass(frozen=True)
class Decision:
    blocking: tuple[str, ...]
    quarantined: tuple[str, ...]
    expired: tuple[Entry, ...]

    @property
    def passed(self) -> bool:
        return not self.blocking and not self.expired


def evaluate(
    reports: Iterable[Iterable[TestResult]], quarantine: Quarantine, today: date
) -> Decision:
    # Within one report a retried test is judged by its final attempt. Across
    # reports (shards, platforms) a pass must not hide another job's failure.
    failed: set[str] = set()
    for results in reports:
        final = {r.test_id: r.outcome for r in results}
        failed.update(test_id for test_id, outcome in final.items() if outcome.is_failure)

    blocking, quarantined = [], []
    for test_id in sorted(failed):
        entry = quarantine.entries.get(test_id)
        if entry and not entry.is_expired(today):
            quarantined.append(test_id)
        else:
            blocking.append(test_id)
    return Decision(tuple(blocking), tuple(quarantined), tuple(quarantine.expired(today)))
