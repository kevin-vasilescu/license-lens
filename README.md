# license-lens

[![CI](https://github.com/kevin-vasilescu/license-lens/actions/workflows/ci.yml/badge.svg)](https://github.com/kevin-vasilescu/license-lens/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
![Dependencies: none](https://img.shields.io/badge/runtime%20dependencies-none-brightgreen)

**Audit a dependency license inventory against a policy: SPDX expressions, categories, verdicts, findings, CI gates and a third-party notices list.**

> **Not legal advice.** Categories and verdicts are simplified conventions. Real obligations depend on how you use, link, modify and distribute software and on the exact license texts. The bundled license table is small and not exhaustive, and the tool trusts the license strings in your inventory, which can be wrong or missing. Have counsel review anything that matters. Sample inventories use fictional package names.

## Why this exists

License checks are usually a spreadsheet nobody trusts or a paid scanner nobody can audit. license-lens is the third option: a transparent, offline, scriptable policy check written in plain standard-library Python. Every rule is a few lines of readable code, every verdict can be reproduced by hand, and the whole tool fits in your head.

- Zero runtime dependencies, Python 3.11+, intended for Windows, macOS and Linux.
- No network requests and no telemetry.
- Deterministic output: the same inventory and policy always give byte-identical reports.
- A real exit code for CI gates.

## Install

    pip install git+https://github.com/kevin-vasilescu/license-lens.git

## 60-second quickstart

Output below was captured from real runs.

    $ licenselens sample --out ./tmp
    wrote tmp/web-app/inventory.csv
    wrote tmp/data-pipeline/inventory.csv
    wrote tmp/mobile-sdk/inventory.csv

    $ licenselens validate ./tmp/web-app/inventory.csv
    inventory.csv: valid, 60 packages

    $ licenselens expr "MIT OR GPL-3.0-only AND GPL-2.0-only"
    normalized: MIT OR GPL-3.0-only AND GPL-2.0-only
    leaves:
      MIT: permissive
      GPL-3.0-only: strong-copyleft
      GPL-2.0-only: strong-copyleft
    verdict: ALLOW

    $ licenselens check ./tmp/web-app/inventory.csv
    60 packages (51 runtime, 9 dev; 51 gated). Verdicts: 39 allowed, 1 review, 4 unknown, 7 denied. 16 findings: 11 errors, 1 warnings, 4 info.
    ...

Headlines under the default policy for the other samples:

- data-pipeline: 45 packages (39 runtime, 6 dev; 39 gated). Verdicts: 32 allowed, 3 review, 2 unknown, 2 denied. 9 findings: 4 errors, 3 warnings, 2 info.
- mobile-sdk: 35 packages (30 runtime, 5 dev; 30 gated). Verdicts: 22 allowed, 5 review, 2 unknown, 1 denied. 13 findings: 3 errors, 5 warnings, 5 info.

Generate full reports with `licenselens check tmp/web-app/inventory.csv --out-dir out --formats md,json,csv --notices`.

## Exporting an inventory

The input is a CSV with the columns `package,version,license,scope`. `scope` is `runtime` or `dev` and may be omitted (everything is then runtime). `license` may be blank. Most ecosystems have a tool that can list installed packages with their license strings as CSV; export it, then rename or reorder columns to match. Check the tool's own documentation for its options. Duplicate (package, version) pairs and bad scopes are reported with a line number.

## Categories and presets

| Category | strict | default | relaxed |
| --- | --- | --- | --- |
| permissive | ALLOW | ALLOW | ALLOW |
| weak-copyleft | DENY | REVIEW | ALLOW |
| strong-copyleft | DENY | DENY | REVIEW |
| network-copyleft | DENY | DENY | DENY |
| restricted | DENY | DENY | DENY |

Verdicts rank ALLOW 0, REVIEW 1, UNKNOWN 2, DENY 3. The full id table is in [licenses.csv](src/license_lens/data/licenses.csv) (27 ids) and printed by `licenselens licenses`.

## How OR and AND evaluate

WITH binds tightest, then AND, then OR. An OR gives the licensee a choice, so it takes the best operand. An AND requires all terms, so it takes the worst.

`MIT OR GPL-3.0-only AND GPL-2.0-only` parses as `MIT OR (GPL-3.0-only AND GPL-2.0-only)`: the AND side is DENY, MIT is ALLOW, the OR picks ALLOW. With parentheses, `(MIT OR GPL-3.0-only) AND GPL-2.0-only` is DENY.

`GPL-2.0-only WITH Classpath-exception-2.0` is treated as weak copyleft; any other exception leaves the category unchanged. An id not in the table is UNKNOWN.

## Policy file

```json
{
  "base": "default",
  "allow_ids": ["LGPL-2.1-or-later"],
  "review_ids": [],
  "deny_ids": ["BUSL-1.1"],
  "overrides": {"charlie": "Approved: LEG-42"}
}
```

All keys are optional and unknown keys are an error. An id verdict checks `deny_ids`, then `review_ids`, then `allow_ids`, then the base category. An override sets every version of that package to ALLOW, keeps the original verdict in an OVERRIDDEN finding, and is meant to carry the reason for the approval.

## Findings

| Rule | Severity | Meaning |
| --- | --- | --- |
| DENIED | error | verdict DENY |
| UNKNOWN_LICENSE | error | blank, unparseable, or no recognized id |
| REVIEW | warning | verdict REVIEW |
| NORMALIZED | info | normalized text differs from the input |
| OVERRIDDEN | info | an override was applied |

Dev packages are excluded from gating unless `--include-dev`.

## CI gate

```yaml
- run: pip install git+https://github.com/kevin-vasilescu/license-lens.git
- run: licenselens check inventory.csv --policy default --fail-on error
```

Or use the composite action from this repository:

```yaml
- uses: kevin-vasilescu/license-lens@main
  with:
    inventory: inventory.csv
    policy: default
    fail-on: error
```

## Python API

```python
from pathlib import Path
from license_lens import analysis, inventory, policy

rows = inventory.load(Path("inventory.csv"))
result = analysis.analyze(rows, policy.resolve("default"))
print(result.headline())
```

## CLI

| Command | Purpose |
| --- | --- |
| `licenselens check INVENTORY` | audit; `--policy`, `--include-dev`, `--fail-on`, `--top`, `--format text/md/json/csv`, `--out`, `--out-dir DIR --formats md,json,csv`, `--notices` |
| `licenselens expr "EXPR"` | normalize and evaluate one expression |
| `licenselens licenses` | print the license table (text, md, csv) |
| `licenselens policies` | print the presets |
| `licenselens validate INVENTORY` | validate an inventory |
| `licenselens sample --out DIR` | write the three sample inventories |

Exit codes: 0 success, 1 data error, 2 usage error, 3 gate failed.

## Repository map

- `src/license_lens/`: expression parser, normalization, policies, evaluation, findings, reports, CLI.
- `src/license_lens/data/`: the license table, rules table and presets.
- `tests/`: hand-calculated expectations for the worked examples.
- `examples/`: sample inventories and a CI workflow.
- `docs/decisions.md`: judgment calls.

## Limitations

- The tool trusts the strings it is given.
- The license table is small (27 ids).
- No license-text analysis, no detection of dual licensing outside expressions, no transitive resolution.
- Categories are simplified and are not legal conclusions.
- Unknown exceptions are treated as not changing the category.
- Sample data is fictional.
- Not yet implemented from the original plan: HTML reports, SVG charts, per-license pages, Hypothesis and golden tests, an independent reference parser, CodeQL. See [docs/decisions.md](docs/decisions.md).

## Privacy

No network requests, no telemetry.

## Roadmap

HTML and SVG reports, more SPDX ids, SPDX JSON and CycloneDX input, license text matching, per-package notices files, trend over time.

## License

MIT, see [LICENSE](LICENSE).
