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


def evaluate(results: Iterable[TestResult], quarantine: Quarantine, today: date) -> Decision:
    # A test that failed and then passed on retry is judged by its final attempt.
    final = {r.test_id: r.outcome for r in results}
    blocking, quarantined = [], []
    for test_id, outcome in sorted(final.items()):
        if not outcome.is_failure:
            continue
        entry = quarantine.entries.get(test_id)
        if entry and not entry.is_expired(today):
            quarantined.append(test_id)
        else:
            blocking.append(test_id)
    return Decision(tuple(blocking), tuple(quarantined), tuple(quarantine.expired(today)))
