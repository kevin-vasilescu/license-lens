"""Command-line interface."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from license_lens import __version__, analysis, expr, inventory, licenses, policy, report
from license_lens.errors import DataError
from license_lens.evaluate import leaf_category, verdict
from license_lens.normalize import normalize, parse_normalized
from license_lens.policy import Verdict
from license_lens.samples import SPECS, generate

_FORMATS = ("text", "md", "json", "csv")
_EXT = {"md": "md", "json": "json", "csv": "csv", "text": "txt"}


class _Usage(Exception):
    pass


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="licenselens", description=__doc__)
    p.add_argument("--version", action="version", version=f"licenselens {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="audit an inventory against a policy")
    c.add_argument("inventory", type=Path)
    c.add_argument("--policy", default="default")
    c.add_argument("--include-dev", action="store_true")
    c.add_argument("--fail-on", choices=("error", "warning", "none"), default="none")
    c.add_argument("--top", type=int, default=None)
    c.add_argument("--format", choices=_FORMATS, default="text")
    c.add_argument("--out", type=Path)
    c.add_argument("--out-dir", type=Path)
    c.add_argument("--formats", default="md,json,csv")
    c.add_argument("--notices", action="store_true")
    e = sub.add_parser("expr", help="evaluate one SPDX expression")
    e.add_argument("expression")
    e.add_argument("--policy", default="default")
    li = sub.add_parser("licenses", help="list the bundled license table")
    li.add_argument("--format", choices=("text", "md", "csv"), default="text")
    po = sub.add_parser("policies", help="describe the bundled policies")
    po.add_argument("--format", choices=("text", "md"), default="text")
    v = sub.add_parser("validate", help="validate an inventory file")
    v.add_argument("inventory", type=Path)
    s = sub.add_parser("sample", help="write the sample inventories")
    s.add_argument("--out", type=Path, required=True)
    return p


def _policy(spec: str) -> policy.Policy:
    try:
        return policy.resolve(spec)
    except KeyError:
        raise _Usage(f"unknown policy {spec!r}: use strict, default, relaxed, or a JSON file") from None


def _check(a: argparse.Namespace) -> int:
    if a.out and a.out_dir:
        raise _Usage("--out and --out-dir cannot be combined")
    if a.top is not None and a.top < 1:
        raise _Usage("--top must be at least 1")
    pol = _policy(a.policy)
    res = analysis.analyze(inventory.load(a.inventory), pol, a.include_dev)
    renderers = {
        "text": report.text,
        "md": report.markdown,
        "json": report.as_json,
        "csv": lambda r, top=None: report.packages_csv(r),
    }
    if a.out_dir:
        names = [f.strip() for f in a.formats.split(",") if f.strip()]
        bad = [n for n in names if n not in renderers or n == "text"]
        if bad:
            raise _Usage(f"unsupported format(s) for --formats: {', '.join(bad)}")
        base = a.out_dir / a.inventory.stem
        (base / "tables").mkdir(parents=True, exist_ok=True)
        for n in names:
            (base / f"report.{_EXT[n]}").write_text(renderers[n](res, a.top), encoding="utf-8", newline="\n")
        for fname, fn in (("packages", report.packages_csv), ("findings", report.findings_csv), ("licenses", report.licenses_csv)):
            (base / "tables" / f"{fname}.csv").write_text(fn(res), encoding="utf-8", newline="\n")
        if a.notices:
            (base / "NOTICES.txt").write_text(report.notices(res), encoding="utf-8", newline="\n")
        print(res.headline())
    else:
        body = renderers[a.format](res, a.top)
        if a.out:
            a.out.write_text(body, encoding="utf-8", newline="\n")
            print(res.headline())
        else:
            sys.stdout.write(body)
    if a.fail_on != "none":
        sev = res.severity_counts()
        if sev["error"] or (a.fail_on == "warning" and sev["warning"]):
            return 3
    return 0


def _expr(a: argparse.Namespace) -> int:
    pol = _policy(a.policy)
    norm = normalize(a.expression)
    node = parse_normalized(a.expression)
    print(f"normalized: {norm}")
    if node is None:
        print("leaves: (unparseable)")
        print(f"verdict: {Verdict.UNKNOWN.name}")
        return 0
    print("leaves:")
    for leaf in expr.leaves(node):
        cat = leaf_category(leaf)
        name = leaf.name if leaf.exception is None else f"{leaf.name} WITH {leaf.exception}"
        print(f"  {name}: {cat or 'unknown'}")
    print(f"verdict: {verdict(node, pol).name}")
    return 0


def _licenses(a: argparse.Namespace) -> int:
    rows = [(i, c, n) for i, (c, n) in licenses.table().items()]
    if a.format == "csv":
        sys.stdout.write(licenses.read_data("licenses.csv"))
    elif a.format == "md":
        print("| Id | Category | Name |\n| --- | --- | --- |")
        for r in rows:
            print(f"| {r[0]} | {r[1]} | {r[2]} |")
    else:
        for r in rows:
            print(f"{r[0]:<20} {r[1]:<17} {r[2]}")
    return 0


def _policies(a: argparse.Namespace) -> int:
    cats = licenses.CATEGORIES
    pre = policy.presets()
    if a.format == "md":
        print("| Category | " + " | ".join(pre) + " |\n| --- |" + " --- |" * len(pre))
        for c in cats:
            print(f"| {c} | " + " | ".join(pre[n][c].name for n in pre) + " |")
    else:
        for n in pre:
            print(f"{n}: " + ", ".join(f"{c}={pre[n][c].name}" for c in cats))
    return 0


def _validate(a: argparse.Namespace) -> int:
    rows = inventory.load(a.inventory)
    print(f"{a.inventory.name}: valid, {len(rows)} packages")
    return 0


def _sample(a: argparse.Namespace) -> int:
    for name in SPECS:
        d = a.out / name
        d.mkdir(parents=True, exist_ok=True)
        (d / "inventory.csv").write_text(generate(name), encoding="utf-8", newline="\n")
        print(f"wrote {d / 'inventory.csv'}")
    return 0


_COMMANDS = {"check": _check, "expr": _expr, "licenses": _licenses, "policies": _policies, "validate": _validate, "sample": _sample}


def main(argv: list[str] | None = None) -> int:
    """Run the CLI and return the exit code."""
    try:
        args = _parser().parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2
    try:
        return _COMMANDS[args.cmd](args)
    except _Usage as exc:
        print(f"licenselens: error: {exc}", file=sys.stderr)
        return 2
    except DataError as exc:
        print(f"licenselens: error: {exc}", file=sys.stderr)
        return 1
