"""Quarantine list kept in the repository, where changes get code review."""

import json
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from pathlib import Path

DEFAULT_DAYS = 14
MAX_DAYS = 90


class QuarantineError(ValueError):
    """Raised for an unreadable list or an invalid entry."""


@dataclass(frozen=True)
class Entry:
    test_id: str
    owner: str
    reason: str
    expires: date

    def is_expired(self, today: date) -> bool:
        return today > self.expires


class Quarantine:
    def __init__(self, entries: dict[str, Entry] | None = None):
        self.entries = dict(entries or {})

    @classmethod
    def load(cls, path: Path) -> "Quarantine":
        path = Path(path)
        if not path.exists():
            return cls()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            entries = {
                item["test_id"]: Entry(
                    item["test_id"],
                    item["owner"],
                    item["reason"],
                    date.fromisoformat(item["expires"]),
                )
                for item in data["tests"]
            }
        except (ValueError, KeyError, TypeError) as exc:
            raise QuarantineError(f"cannot read {path}: {exc!r}") from exc
        return cls(entries)

    def save(self, path: Path) -> None:
        tests = [
            {**asdict(e), "expires": e.expires.isoformat()}
            for _, e in sorted(self.entries.items())
        ]
        path = Path(path)
        # Write then rename, so an interrupted job cannot leave a half-written list.
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_text(json.dumps({"tests": tests}, indent=2) + "\n", encoding="utf-8")
        temporary.replace(path)

    def add(
        self,
        test_id: str,
        owner: str,
        reason: str,
        today: date,
        days: int = DEFAULT_DAYS,
    ) -> Entry:
        if not owner.strip() or not reason.strip():
            raise QuarantineError("owner and reason are required")
        if not 0 < days <= MAX_DAYS:
            raise QuarantineError(f"days must be between 1 and {MAX_DAYS}")
        entry = Entry(test_id, owner, reason, today + timedelta(days=days))
        self.entries[test_id] = entry
        return entry

    def remove(self, test_id: str) -> bool:
        return self.entries.pop(test_id, None) is not None

    def expiring(self, today: date, within: int = 3) -> list[Entry]:
        """Entries still valid today that lapse within `within` days."""
        limit = today + timedelta(days=within)
        return [e for _, e in sorted(self.entries.items()) if today <= e.expires <= limit]

    def expired(self, today: date) -> list[Entry]:
        return [e for _, e in sorted(self.entries.items()) if e.is_expired(today)]
