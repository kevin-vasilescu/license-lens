"""Inventory CSV loading."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from pathlib import Path

from license_lens.errors import DataError


@dataclass(frozen=True)
class Row:
    """One inventory row."""

    package: str
    version: str
    license: str
    scope: str


def parse(text: str, label: str = "inventory") -> list[Row]:
    """Parse inventory text.

    Raises:
        DataError: with a line number for every problem.
    """
    if text.startswith("\ufeff"):
        text = text[1:]
    reader = csv.reader(io.StringIO(text, newline=""))
    try:
        header = next(reader)
    except StopIteration:
        raise DataError(f"{label}: file is empty") from None
    names = [h.strip().lower() for h in header]
    missing = [c for c in ("package", "version", "license") if c not in names]
    if missing:
        raise DataError(f"{label}: line 1: missing column(s): {', '.join(missing)}")
    idx = {n: i for i, n in enumerate(names)}
    rows: list[Row] = []
    seen: dict[tuple[str, str], int] = {}
    for fields in reader:
        line = reader.line_num
        if not any(f.strip() for f in fields):
            continue

        def cell(name: str, fields: list[str] = fields) -> str:
            i = idx.get(name)
            return fields[i].strip() if i is not None and i < len(fields) else ""

        package, version = cell("package"), cell("version")
        if not package:
            raise DataError(f"{label}: line {line}: package is empty")
        if not version:
            raise DataError(f"{label}: line {line}: version is empty")
        scope = cell("scope").lower() if "scope" in idx else "runtime"
        if scope == "" and "scope" in idx:
            scope = "runtime"
        if scope not in ("runtime", "dev"):
            raise DataError(f"{label}: line {line}: scope must be runtime or dev, got {scope!r}")
        key = (package, version)
        if key in seen:
            raise DataError(
                f"{label}: line {line}: duplicate {package} {version} (first on line {seen[key]})"
            )
        seen[key] = line
        rows.append(Row(package, version, cell("license"), scope))
    return rows


def load(path: Path) -> list[Row]:
    """Load an inventory file.

    Raises:
        DataError: if unreadable or invalid.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise DataError(f"{path.name}: cannot read file: {exc}") from exc
    return parse(text, path.name)
