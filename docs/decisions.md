# Decisions

Each entry lists context, decision and consequence.

## Scope of v0.1.0
- Context: the full specification included HTML reports, SVG charts, per-license pages, a composite action test job, Hypothesis and golden tests, and an independent reference parser.
- Decision: ship the P0 core only; the items above are not implemented.
- Consequence: `--format html`, `--per-license` and `--svg` do not exist; the roadmap lists them.

## OVERRIDDEN is emitted for every gated overridden package
- Context: the specification says OVERRIDDEN means an override was applied but does not say whether the original verdict mattered.
- Decision: emit it for every gated package named in `overrides`, and record the original verdict in the message.
- Consequence: an override on an already allowed package still produces an info finding.

## Normalization comparison
- Context: NORMALIZED fires when normalized text differs from the input.
- Decision: compare against the input trimmed of outer whitespace, so only content changes (alias, case, deprecated id, collapsed inner whitespace) count.
- Consequence: trailing whitespace alone never produces a finding.

## Exception names
- Context: exception names such as Classpath-exception-2.0 are matched case-insensitively but printed as written.
- Decision: keep the exception text as written.
- Consequence: normalization does not canonicalize exception casing.

## Unknown id lists
- Context: policy id lists may contain deprecated spellings.
- Decision: canonicalize them with the same table as inventory ids; unrecognized ids are kept verbatim and simply never match.
- Consequence: `"GPL-3.0"` in `deny_ids` denies GPL-3.0-only.

## Static checks not enforced in CI
- Context: ruff and mypy were not available in the authoring environment, so `ruff format` and `mypy --strict` were never run against this code.
- Decision: CI runs `ruff check` and pytest only.
- Consequence: formatting and strict typing are not yet verified; enabling them is a follow-up.

## Sample report names
- Context: report folders are named after the inventory file stem, and the generated samples are all called inventory.csv.
- Decision: the committed copies are named after the sample (examples/inventories/web-app.csv, and so on).
- Consequence: `check --out-dir` on them gives three distinct report folders.
