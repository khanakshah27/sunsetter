"""Render analysis results."""

import json
from collections.abc import Sequence
from dataclasses import asdict, dataclass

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


def to_markdown(report: Report) -> str:
    """Markdown suited to a CI job summary or pull request comment."""
    lines = ["## flakewarden", "", f"{len(report.stats)} tests analysed."]
    for verdict in (Verdict.FLAKY, Verdict.BROKEN):
        found = report.with_verdict(verdict)
        if not found:
            continue
        lines += ["", f"### {verdict.value.title()} tests", "", "| Test | Failed | Attempts |", "|---|---|---|"]
        lines += [f"| {_cell(s.test_id)} | {s.failures} | {s.attempts} |" for s in found]
    if report.clusters:
        lines += ["", "### Shared failures", "", "| Tests | Message |", "|---|---|"]
        lines += [f"| {len(c.tests)} | {_cell(_first_line(c.sample))} |" for c in report.clusters]
    if report.slowdowns:
        lines += ["", "### Slower tests", "", "| Test | Before | After |", "|---|---|---|"]
        lines += [f"| {_cell(s.test_id)} | {s.before:.2f}s | {s.after:.2f}s |" for s in report.slowdowns]
    return "\n".join(lines) + "\n"


def _cell(value: str) -> str:
    # Test names and messages are attacker-controlled in pull requests.
    for char, replacement in (("&", "&amp;"), ("<", "&lt;"), (">", "&gt;"), ("|", "\\|"), ("@", "&#64;"), ("[", "&#91;")):
        value = value.replace(char, replacement)
    return " ".join(value.split())


def to_json(report: Report) -> str:
    return json.dumps(
        {
            "tests": [asdict(s) for s in report.stats],
            "clusters": [asdict(c) for c in report.clusters],
            "slowdowns": [asdict(s) for s in report.slowdowns],
        },
        indent=2,
    ) + "\n"


FORMATS = {"text": to_text, "markdown": to_markdown, "json": to_json}
