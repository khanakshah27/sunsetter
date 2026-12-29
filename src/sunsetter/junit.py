"""Parser for JUnit-style XML reports."""

import math
import os
import xml.etree.ElementTree as ET
from pathlib import Path

from .model import Outcome, TestResult


class ReportError(ValueError):
    """Raised when a report cannot be read."""


def parse_string(text: str) -> list[TestResult]:
    # Reports can come from untrusted pull requests; refuse DTDs so entity
    # expansion attacks never reach the XML parser.
    if "<!DOCTYPE" in text:
        raise ReportError("DOCTYPE declarations are not allowed")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ReportError(f"invalid XML: {exc}") from exc
    if root.tag not in ("testsuites", "testsuite"):
        raise ReportError(f"not a JUnit report: root element is <{root.tag}>")
    return [r for case, suites in _walk(root) for r in _parse_case(case, suites)]


def parse_file(path: Path) -> list[TestResult]:
    return parse_string(Path(path).read_text(encoding="utf-8", errors="replace"))


def _walk(node: ET.Element, suites: tuple[str, ...] = ()):
    """Yield each test case with the names of the suites around it."""
    if node.tag == "testsuite":
        suites = (*suites, node.get("name", ""))
    for child in node:
        if child.tag == "testcase":
            yield child, suites
        else:
            yield from _walk(child, suites)


def _parse_case(case: ET.Element, suites: tuple[str, ...]) -> list[TestResult]:
    name = case.get("name", "")
    classname = case.get("classname", "")
    # Node's test runner gives every case the classname "test"; only the
    # enclosing describe() blocks tell same-named tests apart.
    if classname == "test":
        classname = " > ".join(s for s in suites if s)
    test_id = f"{classname}::{name}" if classname else name

    outcome, message = Outcome.PASSED, ""
    for tag, candidate in (
        ("failure", Outcome.FAILED),
        ("error", Outcome.ERROR),
        ("skipped", Outcome.SKIPPED),
    ):
        node = case.find(tag)
        if node is not None:
            outcome = candidate
            message = node.get("message") or (node.text or "").strip()
            break

    final = TestResult(
        test_id=test_id,
        outcome=outcome,
        duration=_to_float(case.get("time")),
        message=message,
        file=_relative(case.get("file", "")),
    )

    # Maven Surefire records retried attempts as child elements. Each one is
    # an extra failed attempt that would otherwise be hidden by a final pass.
    retries = [
        TestResult(test_id, Outcome.FAILED, 0.0, node.get("message", ""), final.file)
        for tag in ("flakyFailure", "flakyError", "rerunFailure", "rerunError")
        for node in case.findall(tag)
    ]
    return [*retries, final]


def _relative(path: str) -> str:
    """Make paths inside the CI checkout relative, so CODEOWNERS can match them."""
    root = os.environ.get("GITHUB_WORKSPACE") or os.getcwd()
    path, root = path.replace("\\", "/"), root.replace("\\", "/").rstrip("/")
    return path.removeprefix(root + "/")


def _to_float(value: str | None) -> float:
    try:
        number = float((value or "0").replace(",", ""))
    except ValueError:
        return 0.0
    # NaN or infinity would poison every median computed later.
    return number if math.isfinite(number) and number > 0 else 0.0
