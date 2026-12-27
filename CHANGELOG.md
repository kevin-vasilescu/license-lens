# Changelog

## 0.1.0

- SPDX expression parser and evaluator (WITH, AND, OR with standard precedence).
- Normalization of case, deprecated ids, whole-field aliases.
- Policies: strict, default, relaxed presets and JSON policy files with id lists and per-package overrides.
- Findings: DENIED, UNKNOWN_LICENSE, REVIEW, NORMALIZED, OVERRIDDEN, with a `--fail-on` gate.
- Reports: text, Markdown, JSON, CSV, table CSVs and a third-party notices list.
- CLI commands: check, expr, licenses, policies, validate, sample.
- Three deterministic fictional sample inventories.
