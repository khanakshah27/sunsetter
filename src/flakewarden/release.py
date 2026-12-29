"""Find quarantined tests that look healthy again."""

from collections.abc import Iterable

from .quarantine import Quarantine
from .store import Record


def ready_to_release(
    records: Iterable[Record], quarantine: Quarantine, streak: int = 20
) -> list[str]:
    """Quarantined tests whose last `streak` attempts all passed."""
    recent: dict[str, int] = {}
    for record in records:
        if record.test_id not in quarantine.entries:
            continue
        if record.outcome.is_failure:
            recent[record.test_id] = 0
        elif record.outcome == "passed":
            recent[record.test_id] = recent.get(record.test_id, 0) + 1
    return sorted(test_id for test_id, passes in recent.items() if passes >= streak)
