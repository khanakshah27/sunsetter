# flakewarden

Flaky tests teach teams to hit "re-run" and ignore red builds. flakewarden reads
your CI's JUnit reports, proves which tests are flaky (passed **and** failed on
the same commit), and quarantines them with an owner and an expiry date.

No dependencies, no server: history is a SQLite file and the quarantine list is
JSON in your repository.

## GitHub Actions

```yaml
- run: pytest --junitxml=report.xml

- uses: khanakshah27/flakewarden@main
  if: always()
  with:
    reports: report.xml
```

Make sure a failing test step does not stop the job before this runs, e.g. add
`continue-on-error: true` to it and let flakewarden's gate decide.

## Command line

```bash
pip install git+https://github.com/khanakshah27/flakewarden

flakewarden ingest report.xml --commit "$(git rev-parse HEAD)"
flakewarden report
flakewarden gate report.xml
flakewarden quarantine add "pkg.Class::test_name" --reason "race in setup"
flakewarden quarantine ready
flakewarden history "pkg.Class::test_name"
```

Commit `flakewarden-quarantine.json` so every quarantine goes through review.
The gate fails once an entry expires, and an entry can be renewed only twice.

Reads JUnit XML, including from pytest, Maven Surefire and Node's test runner
(`node --test --test-reporter=junit`).

Settings are optional, in `flakewarden.toml`: `database`, `quarantine_file`,
`keep_runs`, `slow_window`, `slow_ratio`, `slow_min_seconds`.

MIT licensed.
