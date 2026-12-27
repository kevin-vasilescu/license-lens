"""License table loaded from the bundled CSV."""

from __future__ import annotations

import csv
import io
from functools import cache
from importlib import resources

CATEGORIES = ("permissive", "weak-copyleft", "strong-copyleft", "network-copyleft", "restricted")

DEPRECATED = {
    "GPL-2.0": "GPL-2.0-only",
    "GPL-2.0+": "GPL-2.0-or-later",
    "GPL-3.0": "GPL-3.0-only",
    "GPL-3.0+": "GPL-3.0-or-later",
    "LGPL-2.1": "LGPL-2.1-only",
    "LGPL-2.1+": "LGPL-2.1-or-later",
    "LGPL-3.0": "LGPL-3.0-only",
    "LGPL-3.0+": "LGPL-3.0-or-later",
    "AGPL-3.0": "AGPL-3.0-only",
}

ALIASES = {
    "mit license": "MIT",
    "the mit license": "MIT",
    "apache 2.0": "Apache-2.0",
    "apache license 2.0": "Apache-2.0",
    "apache license, version 2.0": "Apache-2.0",
}

DOWNGRADING_EXCEPTIONS = frozenset({"classpath-exception-2.0", "gcc-exception-3.1"})


def read_data(name: str) -> str:
    """Return the text of a bundled data file."""
    return resources.files("license_lens").joinpath("data", name).read_text(encoding="utf-8")


@cache
def table() -> dict[str, tuple[str, str]]:
    """Map canonical id to (category, name)."""
    reader = csv.DictReader(io.StringIO(read_data("licenses.csv")))
    return {r["id"]: (r["category"], r["name"]) for r in reader}


@cache
def _folded() -> dict[str, str]:
    folded = {k.lower(): k for k in table()}
    folded.update({k.lower(): v for k, v in DEPRECATED.items()})
    return folded


def canonical_id(token: str) -> str | None:
    """Return the canonical id for a token (case-insensitive, deprecated ids mapped)."""
    return _folded().get(token.lower())


def category_of(license_id: str) -> str | None:
    """Return the category of a canonical id, or None when unknown."""
    entry = table().get(license_id)
    return entry[0] if entry else None
