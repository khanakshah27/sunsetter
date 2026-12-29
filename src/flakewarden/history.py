"""Attempt-by-attempt view of one test."""

from collections.abc import Iterable

from .store import Record


def timeline(records: Iterable[Record], test_id: str, limit: int = 20) -> list[str]:
    """Describe the latest `limit` attempts of a test, oldest first."""
    matching = [r for r in records if r.test_id == test_id]
    lines = []
    for record in matching[-limit:]:
        line = f"{record.commit[:12]}  {record.outcome.value:<7} {record.duration:7.2f}s"
        if record.environment:
            line += f"  [{record.environment}]"
        if record.outcome.is_failure and record.message:
            line += f"  {record.message.strip().splitlines()[0][:80]}"
        lines.append(line)
    return lines
