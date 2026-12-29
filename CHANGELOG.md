# Changelog

## 0.3.0

- Renamed from flakewarden to sunsetter. The command, settings file
  (`sunsetter.toml`), quarantine file and history folder follow the new name.

## 0.2.0

- Fix same-named Node tests being merged into one
- Fix matrix jobs sharing one history cache
- `history` command, renewal limit, expiry warnings and GitHub annotations
- Relative file paths and cleaner errors for bad input

## 0.1.0

- Flaky, broken and slow test detection from JUnit reports
- Shared-failure clustering
- Expiring quarantine with CODEOWNERS lookup
- CI gate and GitHub Action
