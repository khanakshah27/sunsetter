"""Group failures that share a root cause."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

from .store import Record


@dataclass(frozen=True)
class Cluster:
    fingerprint: str
    sample: str
    count: int
    tests: tuple[str, ...]


def cluster_failures(records: Iterable[Record], min_tests: int = 2) -> list[Cluster]:
    """Failures hitting several tests usually point at shared infrastructure."""
    groups: dict[str, list[Record]] = defaultdict(list)
    for record in records:
        if record.outcome.is_failure and record.message:
            groups[record.fingerprint].append(record)

    clusters = []
    for key, members in groups.items():
        tests = tuple(sorted({m.test_id for m in members}))
        if len(tests) >= min_tests:
            clusters.append(Cluster(key, members[-1].message, len(members), tests))
    return sorted(clusters, key=lambda c: (-len(c.tests), -c.count, c.fingerprint))
