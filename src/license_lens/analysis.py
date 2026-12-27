"""Inventory analysis: verdicts, findings, counts."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from license_lens import expr, rules
from license_lens.evaluate import leaf_category, verdict
from license_lens.inventory import Row
from license_lens.normalize import normalize, parse_normalized
from license_lens.policy import Policy, Verdict


@dataclass(frozen=True)
class PackageResult:
    """Analysis of one package."""

    row: Row
    normalized: str
    verdict: Verdict
    gated: bool
    note: str


@dataclass(frozen=True)
class Finding:
    """One finding."""

    rule: str
    severity: str
    package: str
    version: str
    message: str


@dataclass(frozen=True)
class Analysis:
    """Complete analysis result."""

    policy: str
    include_dev: bool
    packages: list[PackageResult]
    findings: list[Finding]

    @property
    def gated(self) -> list[PackageResult]:
        """Packages that count toward verdicts."""
        return [p for p in self.packages if p.gated]

    def verdict_counts(self) -> dict[str, int]:
        """Verdict counts over gated packages."""
        c = Counter(p.verdict for p in self.gated)
        return {v.name: c.get(v, 0) for v in Verdict}

    def severity_counts(self) -> dict[str, int]:
        """Finding counts per severity."""
        c = Counter(f.severity for f in self.findings)
        return {s: c.get(s, 0) for s in rules.SEVERITY_ORDER}

    def histogram(self) -> list[tuple[str, int]]:
        """Normalized license text counts over gated packages."""
        c = Counter(p.normalized or "(missing)" for p in self.gated)
        return sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))

    def headline(self) -> str:
        """The one-line summary."""
        runtime = sum(1 for p in self.packages if p.row.scope == "runtime")
        dev = len(self.packages) - runtime
        v, s = self.verdict_counts(), self.severity_counts()
        return (
            f"{len(self.packages)} packages ({runtime} runtime, {dev} dev; "
            f"{len(self.gated)} gated). Verdicts: {v['ALLOW']} allowed, {v['REVIEW']} review, "
            f"{v['UNKNOWN']} unknown, {v['DENY']} denied. "
            f"{len(self.findings)} findings: {s['error']} errors, {s['warning']} warnings, "
            f"{s['info']} info."
        )


def _evaluate(row: Row, policy: Policy) -> tuple[str, Verdict, str]:
    """Return (normalized, verdict, note) before overrides."""
    if not row.license.strip():
        return "", Verdict.UNKNOWN, "license is blank"
    norm = normalize(row.license)
    node = parse_normalized(row.license)
    if node is None:
        return norm, Verdict.UNKNOWN, "license expression is unparseable"
    if all(leaf_category(leaf) is None for leaf in expr.leaves(node)):
        return norm, Verdict.UNKNOWN, "no recognized license id"
    return norm, verdict(node, policy), ""


def analyze(rows: list[Row], policy: Policy, include_dev: bool = False) -> Analysis:
    """Analyze an inventory under a policy."""
    results: list[PackageResult] = []
    findings: list[Finding] = []

    def add(rule: str, row: Row, msg: str) -> None:
        findings.append(Finding(rule, rules.severity(rule), row.package, row.version, msg))

    for row in rows:
        norm, v, note = _evaluate(row, policy)
        gated = row.scope == "runtime" or include_dev
        original = v
        if gated and row.package in policy.overrides:
            v = Verdict.ALLOW
        results.append(PackageResult(row, norm, v, gated, note))
        if not gated:
            continue
        shown = norm or "(missing)"
        if v is Verdict.DENY:
            add("DENIED", row, f"{shown} is denied by policy {policy.name}")
        elif v is Verdict.UNKNOWN:
            add("UNKNOWN_LICENSE", row, f"{note or 'unknown license'}: {shown}")
        elif v is Verdict.REVIEW:
            add("REVIEW", row, f"{shown} needs review under policy {policy.name}")
        if row.license.strip() and norm != row.license.strip():
            add("NORMALIZED", row, f"{row.license.strip()} -> {norm}")
        if row.package in policy.overrides:
            add(
                "OVERRIDDEN",
                row,
                f"override applied ({policy.overrides[row.package]}); "
                f"original verdict {original.name}",
            )
    findings.sort(
        key=lambda f: (rules.SEVERITY_ORDER[f.severity], f.rule, f.package, f.version)
    )
    return Analysis(policy.name, include_dev, results, findings)
