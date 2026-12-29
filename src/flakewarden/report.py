"""Render analysis results."""

from collections.abc import Sequence
from dataclasses import dataclass

from .clusters import Cluster
from .durations import Slowdown
from .scoring import TestStats, Verdict


@dataclass(frozen=True)
class Report:
    stats: Sequence[TestStats]
    clusters: Sequence[Cluster] = ()
    slowdowns: Sequence[Slowdown] = ()

    def with_verdict(self, verdict: Verdict) -> list[TestStats]:
        return [s for s in self.stats if s.verdict is verdict]


def to_text(report: Report) -> str:
    lines = [f"{len(report.stats)} tests analysed"]
    for verdict in (Verdict.FLAKY, Verdict.BROKEN):
        found = report.with_verdict(verdict)
        lines.append(f"\n{verdict.value.upper()} ({len(found)})")
        lines += [f"  {s.test_id}  {s.failures}/{s.attempts} attempts failed" for s in found]
    if report.clusters:
        lines.append("\nSHARED FAILURES")
        lines += [f"  {len(c.tests)} tests: {_first_line(c.sample)}" for c in report.clusters]
    if report.slowdowns:
        lines.append("\nSLOWER")
        lines += [f"  {s.test_id}  {s.before:.2f}s -> {s.after:.2f}s" for s in report.slowdowns]
    return "\n".join(lines) + "\n"


def _first_line(message: str, limit: int = 100) -> str:
    return (message.strip().splitlines() or [""])[0][:limit]
