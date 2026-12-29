"""Command line interface."""

import argparse
import os
import sqlite3
import sys
import uuid
from datetime import date
from pathlib import Path

from . import __version__, config, junit, owners
from .annotations import annotation
from .clusters import cluster_failures
from .durations import find_slowdowns
from .gate import evaluate
from .history import timeline
from .quarantine import DEFAULT_DAYS, Quarantine
from .release import ready_to_release
from .report import FORMATS, Report
from .scoring import analyze
from .store import Store


class CliError(Exception):
    pass


def collect_reports(paths: list[str]) -> list[list]:
    """Parse report files, searching directories for XML files.

    Returns one list of results per file.
    """
    reports = []
    for raw in paths:
        path = Path(raw)
        files = sorted(path.rglob("*.xml")) if path.is_dir() else [path]
        if not files or not files[0].is_file():
            raise CliError(f"no report found at {raw}")
        for file in files:
            reports.append(junit.parse_file(file))
    # A crashed test runner can leave an empty report, which must not look green.
    if not any(reports):
        raise CliError("reports contain no test cases")
    return reports


def cmd_ingest(args, settings) -> int:
    if not args.commit.strip():
        raise CliError("--commit must not be empty")
    results = [r for report in collect_reports(args.reports) for r in report]
    with Store(settings.database) as store:
        try:
            count = store.add_run(args.run_key or str(uuid.uuid4()), args.commit, results, args.branch, args.environment)
        except sqlite3.IntegrityError:
            print(f"run {args.run_key} is already recorded")
            return 0
        store.prune(settings.keep_runs)
    print(f"recorded {count} results for {args.commit[:12]}")
    return 0


def build_report(records, settings) -> Report:
    return Report(
        analyze(records),
        cluster_failures(records),
        find_slowdowns(records, settings.slow_window, settings.slow_ratio, settings.slow_min_seconds),
    )


def cmd_report(args, settings) -> int:
    with Store(settings.database) as store:
        records = store.records(args.branch)
    output = FORMATS[args.format](build_report(records, settings))
    if args.output:
        with open(args.output, "a", encoding="utf-8") as handle:
            handle.write(output)
    else:
        sys.stdout.write(output)
    return 0


def _one_line(value: str) -> str:
    return " ".join(value.splitlines())


def cmd_history(args, settings) -> int:
    with Store(settings.database) as store:
        lines = timeline(store.records(), args.test_id, args.limit)
    if not lines:
        raise CliError(f"no history for {args.test_id}")
    print("\n".join(lines))
    return 0


def cmd_gate(args, settings) -> int:
    reports = collect_reports(args.reports)
    decision = evaluate(reports, Quarantine.load(settings.quarantine_file), date.today())
    quarantine = Quarantine.load(settings.quarantine_file)
    for test_id in decision.quarantined:
        entry = quarantine.entries[test_id]
        print(f"quarantined: {_one_line(test_id)} (owner {entry.owner}, until {entry.expires}: {entry.reason})")
    for test_id in decision.blocking:
        # Names come from reports, so never let one begin a line of its own.
        print(f"FAILED: {_one_line(test_id)}")
        if os.environ.get("GITHUB_ACTIONS") == "true":
            print(annotation("error", test_id, "failed and is not quarantined"))
    for entry in quarantine.expiring(date.today()):
        print(f"expiring soon: {entry.test_id} (owner {entry.owner}, {entry.expires})")
    for entry in decision.expired:
        print(f"EXPIRED: {entry.test_id} (owner {entry.owner}, expired {entry.expires})")
    return 0 if decision.passed else 1


def cmd_quarantine_add(args, settings) -> int:
    owner = args.owner
    if not owner:
        with Store(settings.database) as store:
            file = next((r.file for r in reversed(store.records()) if r.test_id == args.test_id and r.file), "")
        owner = owners.owner_for(file, owners.load(Path(".")))
    if not owner:
        raise CliError("no owner found in CODEOWNERS; pass --owner")
    if Path(settings.database).exists():
        with Store(settings.database) as store:
            if not any(r.test_id == args.test_id for r in store.records()):
                print(f"warning: no recorded history for {args.test_id}", file=sys.stderr)
    quarantine = Quarantine.load(settings.quarantine_file)
    entry = quarantine.add(args.test_id, owner, args.reason, date.today(), args.days, args.force)
    quarantine.save(settings.quarantine_file)
    print(f"quarantined {entry.test_id} until {entry.expires}, owner {entry.owner}")
    return 0


def cmd_quarantine_remove(args, settings) -> int:
    quarantine = Quarantine.load(settings.quarantine_file)
    if not quarantine.remove(args.test_id):
        raise CliError(f"{args.test_id} is not quarantined")
    quarantine.save(settings.quarantine_file)
    print(f"released {args.test_id}")
    return 0


def cmd_quarantine_list(args, settings) -> int:
    today = date.today()
    for _, entry in sorted(Quarantine.load(settings.quarantine_file).entries.items()):
        state = "EXPIRED" if entry.is_expired(today) else "until"
        print(f"{entry.test_id}  {entry.owner}  {state} {entry.expires}  {entry.reason}")
    return 0


def cmd_quarantine_ready(args, settings) -> int:
    with Store(settings.database) as store:
        records = store.records()
    for test_id in ready_to_release(records, Quarantine.load(settings.quarantine_file), args.streak):
        print(test_id)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="flakewarden", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--config", default="flakewarden.toml")
    commands = parser.add_subparsers(dest="command", required=True)

    ingest = commands.add_parser("ingest", help="record the results of a CI run")
    ingest.add_argument("reports", nargs="+", help="JUnit XML files or directories")
    ingest.add_argument("--commit", required=True)
    ingest.add_argument("--branch", default="")
    ingest.add_argument("--environment", default="", help="e.g. linux-py3.12")
    ingest.add_argument("--run-key", help="unique ID so a run is not recorded twice")
    ingest.set_defaults(func=cmd_ingest)

    report = commands.add_parser("report", help="show flaky, broken and slow tests")
    report.add_argument("--format", choices=sorted(FORMATS), default="text")
    report.add_argument("--branch", help="only consider runs from this branch")
    report.add_argument("--output", default=os.environ.get("FLAKEWARDEN_OUTPUT"), help="append to a file")
    report.set_defaults(func=cmd_report)
    show = commands.add_parser("history", help="show recent attempts of one test")
    show.add_argument("test_id")
    show.add_argument("--limit", type=int, default=20)
    show.set_defaults(func=cmd_history)

    gate = commands.add_parser("gate", help="fail CI on failures that are not quarantined")
    gate.add_argument("reports", nargs="+", help="JUnit XML files or directories")
    gate.set_defaults(func=cmd_gate)

    quarantine = commands.add_parser("quarantine", help="manage quarantined tests")
    actions = quarantine.add_subparsers(dest="action", required=True)
    add = actions.add_parser("add")
    add.add_argument("test_id")
    add.add_argument("--reason", required=True)
    add.add_argument("--owner", help="defaults to the CODEOWNERS match")
    add.add_argument("--days", type=int, default=DEFAULT_DAYS)
    add.add_argument("--force", action="store_true", help="renew past the limit")
    add.set_defaults(func=cmd_quarantine_add)
    remove = actions.add_parser("remove")
    remove.add_argument("test_id")
    remove.set_defaults(func=cmd_quarantine_remove)
    actions.add_parser("list").set_defaults(func=cmd_quarantine_list)
    ready = actions.add_parser("ready", help="tests safe to take out of quarantine")
    ready.add_argument("--streak", type=int, default=20)
    ready.set_defaults(func=cmd_quarantine_ready)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args, config.load(args.config))
    except (CliError, ValueError, OSError, sqlite3.DatabaseError) as exc:
        print(f"flakewarden: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
