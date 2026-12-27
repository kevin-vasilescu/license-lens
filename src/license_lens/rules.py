"""Finding rules table."""

from __future__ import annotations

import csv
import io
from functools import cache

from license_lens.licenses import read_data

SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}


@cache
def table() -> dict[str, tuple[str, str]]:
    """Map rule to (severity, description)."""
    reader = csv.DictReader(io.StringIO(read_data("rules.csv")))
    return {r["rule"]: (r["severity"], r["description"]) for r in reader}


def severity(rule: str) -> str:
    """Severity of a rule."""
    return table()[rule][0]
