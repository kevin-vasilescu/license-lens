"""Report renderers (deterministic, newline-terminated)."""

from __future__ import annotations

import csv
import io
import json

from license_lens.analysis import Analysis, PackageResult

DISCLAIMER = (
    "This report is not legal advice. Categories and verdicts are simplified conventions; "
    "real obligations depend on how you use, link, modify, and distribute software and on "
    "the exact license texts. The bundled license table is small and not exhaustive, and the "
    "tool trusts the license strings in your inventory. Have counsel review anything that matters."
)


def _verdict_cell(p: PackageResult, a: Analysis) -> str:
    return p.verdict.name if p.gated else "excluded"


def _lic(p: PackageResult) -> str:
    return p.normalized or "(missing)"


def _top(a: Analysis, top: int | None) -> list[tuple[str, int]]:
    h = a.histogram()
    return h if top is None else h[:top]


def text(a: Analysis, top: int | None = None) -> str:
    """Plain text report."""
    out = [a.headline(), "", f"Policy: {a.policy}", ""]
    out.append("Findings:")
    if a.findings:
        out += [f"  {f.severity:<7} {f.rule:<16} {f.package} {f.version}: {f.message}" for f in a.findings]
    else:
        out.append("  none")
    out += ["", "Packages:"]
    for p in a.packages:
        out.append(
            f"  {p.row.package} {p.row.version} [{p.row.scope}] {_lic(p)} -> {_verdict_cell(p, a)}"
        )
    out += ["", "License histogram:"]
    out += [f"  {n:>4}  {t}" for t, n in _top(a, top)]
    out += ["", DISCLAIMER]
    return "\n".join(out) + "\n"


def _esc(s: str) -> str:
    return s.replace("|", "\\|")


def markdown(a: Analysis, top: int | None = None) -> str:
    """Markdown report."""
    v = a.verdict_counts()
    out = ["# License audit report", "", f"Policy: `{a.policy}`  ", f"Include dev: {str(a.include_dev).lower()}", ""]
    out += ["## Summary", "", a.headline(), ""]
    out += ["| Verdict | Count |", "| --- | ---: |"] + [f"| {k} | {n} |" for k, n in v.items()]
    out += ["", "## Findings", ""]
    if a.findings:
        out += ["| Severity | Rule | Package | Version | Message |", "| --- | --- | --- | --- | --- |"]
        out += [
            f"| {f.severity} | {f.rule} | {_esc(f.package)} | {_esc(f.version)} | {_esc(f.message)} |"
            for f in a.findings
        ]
    else:
        out.append("No findings.")
    out += ["", "## Packages", "", "| Package | Version | Scope | License | Verdict |", "| --- | --- | --- | --- | --- |"]
    out += [
        f"| {_esc(p.row.package)} | {_esc(p.row.version)} | {p.row.scope} | {_esc(_lic(p))} | {_verdict_cell(p, a)} |"
        for p in a.packages
    ]
    out += ["", "## License histogram", "", "| License | Count |", "| --- | ---: |"]
    out += [f"| {_esc(t)} | {n} |" for t, n in _top(a, top)]
    out += ["", "## Limitations", "", DISCLAIMER, ""]
    return "\n".join(out)


def as_json(a: Analysis, top: int | None = None) -> str:
    """JSON report with sorted keys."""
    data = {
        "headline": a.headline(),
        "policy": a.policy,
        "include_dev": a.include_dev,
        "verdicts": a.verdict_counts(),
        "severities": a.severity_counts(),
        "findings": [
            {"rule": f.rule, "severity": f.severity, "package": f.package, "version": f.version, "message": f.message}
            for f in a.findings
        ],
        "packages": [
            {
                "package": p.row.package,
                "version": p.row.version,
                "scope": p.row.scope,
                "license": _lic(p),
                "verdict": _verdict_cell(p, a),
            }
            for p in a.packages
        ],
        "histogram": [{"license": t, "count": n} for t, n in _top(a, top)],
        "disclaimer": DISCLAIMER,
    }
    return json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def _csv(header: list[str], rows: list[list[str]]) -> str:
    buf = io.StringIO()
    wr = csv.writer(buf, lineterminator="\n")
    wr.writerow(header)
    wr.writerows(rows)
    return buf.getvalue()


def packages_csv(a: Analysis) -> str:
    """Package table as CSV."""
    return _csv(
        ["package", "version", "scope", "license", "verdict"],
        [[p.row.package, p.row.version, p.row.scope, _lic(p), _verdict_cell(p, a)] for p in a.packages],
    )


def findings_csv(a: Analysis) -> str:
    """Findings as CSV."""
    return _csv(
        ["severity", "rule", "package", "version", "message"],
        [[f.severity, f.rule, f.package, f.version, f.message] for f in a.findings],
    )


def licenses_csv(a: Analysis) -> str:
    """License histogram as CSV."""
    return _csv(["license", "count"], [[t, str(n)] for t, n in a.histogram()])


def notices(a: Analysis) -> str:
    """Third-party notices list for gated packages."""
    rows = sorted(a.gated, key=lambda p: (p.row.package, p.row.version))
    return "".join(f"{p.row.package} {p.row.version} {_lic(p)}\n" for p in rows)
