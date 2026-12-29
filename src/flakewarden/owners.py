"""Suggest an owner for a test file from CODEOWNERS."""

from fnmatch import fnmatch
from pathlib import Path

LOCATIONS = (".github/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS")


def load(root: Path) -> list[tuple[str, str]]:
    for location in LOCATIONS:
        path = Path(root) / location
        if path.exists():
            return parse(path.read_text(encoding="utf-8"))
    return []


def parse(text: str) -> list[tuple[str, str]]:
    rules = []
    for line in text.splitlines():
        parts = line.split("#", 1)[0].split()
        if len(parts) >= 2:
            rules.append((parts[0], parts[1]))
    return rules


def owner_for(path: str, rules: list[tuple[str, str]]) -> str | None:
    """Return the first owner of the last matching rule, as GitHub does."""
    if not path:
        return None
    for pattern, owner in reversed(rules):
        if _matches(path.replace("\\", "/").removeprefix("./"), pattern):
            return owner
    return None


def _matches(path: str, pattern: str) -> bool:
    anchored = pattern.startswith("/")
    pattern = pattern.lstrip("/")
    if pattern.endswith("/"):
        pattern += "*"
    candidates = [path]
    if not anchored and "/" not in pattern.rstrip("*").rstrip("/"):
        parts = path.split("/")
        candidates += ["/".join(parts[i:]) for i in range(1, len(parts))]
    return any(fnmatch(c, pattern) or c.startswith(pattern + "/") for c in candidates)
