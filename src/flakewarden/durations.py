"""Spot tests that have become much slower."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from statistics import median

from .model import Outcome
from .store import Record


@dataclass(frozen=True)
class Slowdown:
    test_id: str
    before: float
    after: float


def find_slowdowns(
    records: Iterable[Record],
    window: int = 5,
    ratio: float = 2.0,
    min_seconds: float = 1.0,
) -> list[Slowdown]:
    """Compare the median of the last `window` passes with all earlier passes.

    `min_seconds` ignores tests whose absolute change is too small to matter.
    """
    times: dict[str, list[float]] = defaultdict(list)
    for record in records:
        # Failed runs often end early or time out, which would skew the median.
        if record.outcome is Outcome.PASSED:
            times[record.test_id].append(record.duration)

    found = []
    for test_id, samples in times.items():
        if len(samples) < window * 2:
            continue
        before, after = median(samples[:-window]), median(samples[-window:])
        if after >= before * ratio and after - before >= min_seconds:
            found.append(Slowdown(test_id, before, after))
    return sorted(found, key=lambda s: (s.before - s.after, s.test_id))
