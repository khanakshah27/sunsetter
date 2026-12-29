"""Optional settings read from flakewarden.toml."""

import tomllib
from dataclasses import dataclass, fields
from pathlib import Path


class ConfigError(ValueError):
    pass


@dataclass(frozen=True)
class Config:
    database: str = ".flakewarden/history.db"
    quarantine_file: str = "flakewarden-quarantine.json"
    keep_runs: int = 500
    slow_window: int = 5
    slow_ratio: float = 2.0
    slow_min_seconds: float = 1.0


def load(path: Path) -> Config:
    path = Path(path)
    if not path.exists():
        return Config()
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"cannot read {path}: {exc}") from exc

    known = {f.name: f.type for f in fields(Config)}
    for key, value in data.items():
        if key not in known:
            raise ConfigError(f"unknown setting: {key}")
        expected = (int, float) if known[key] is float else known[key]
        if isinstance(value, bool) or not isinstance(value, expected):
            raise ConfigError(f"{key} has the wrong type")
    if data.get("slow_window", 1) < 1 or data.get("keep_runs", 1) < 1:
        raise ConfigError("slow_window and keep_runs must be at least 1")
    return Config(**data)
