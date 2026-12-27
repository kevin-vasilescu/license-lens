"""Verdicts and policies."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import IntEnum
from functools import cache
from pathlib import Path

from license_lens.errors import DataError
from license_lens.licenses import canonical_id, read_data


class Verdict(IntEnum):
    """Verdict ranked from best to worst."""

    ALLOW = 0
    REVIEW = 1
    UNKNOWN = 2
    DENY = 3


@cache
def presets() -> dict[str, dict[str, Verdict]]:
    """Bundled presets: name to category verdict map."""
    raw = json.loads(read_data("policies.json"))
    return {n: {c: Verdict[v] for c, v in m.items()} for n, m in raw.items()}


@dataclass(frozen=True)
class Policy:
    """A resolved policy."""

    name: str
    base: str = "default"
    allow_ids: frozenset[str] = frozenset()
    review_ids: frozenset[str] = frozenset()
    deny_ids: frozenset[str] = frozenset()
    overrides: dict[str, str] = field(default_factory=dict)

    def id_verdict(self, license_id: str, category: str) -> Verdict:
        """Verdict for one known id with its (possibly downgraded) category."""
        if license_id in self.deny_ids:
            return Verdict.DENY
        if license_id in self.review_ids:
            return Verdict.REVIEW
        if license_id in self.allow_ids:
            return Verdict.ALLOW
        return presets()[self.base][category]


_KEYS = {"base", "allow_ids", "review_ids", "deny_ids", "overrides"}


def _ids(data: dict[str, object], key: str, path: str) -> frozenset[str]:
    value = data.get(key, [])
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise DataError(f"{path}: {key} must be a list of strings")
    return frozenset(canonical_id(v) or v for v in value)


def load_file(path: Path) -> Policy:
    """Load a JSON policy file.

    Raises:
        DataError: if the file is malformed.
    """
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise DataError(f"{path}: cannot read policy: {exc}") from exc
    if not isinstance(data, dict):
        raise DataError(f"{path}: policy must be a JSON object")
    unknown = sorted(set(data) - _KEYS)
    if unknown:
        raise DataError(f"{path}: unknown key(s): {', '.join(unknown)}")
    base = data.get("base", "default")
    if base not in presets():
        raise DataError(f"{path}: base must be one of {', '.join(sorted(presets()))}")
    overrides = data.get("overrides", {})
    if not isinstance(overrides, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in overrides.items()
    ):
        raise DataError(f"{path}: overrides must map package names to reason strings")
    return Policy(
        name=path.name,
        base=base,
        allow_ids=_ids(data, "allow_ids", str(path)),
        review_ids=_ids(data, "review_ids", str(path)),
        deny_ids=_ids(data, "deny_ids", str(path)),
        overrides=dict(overrides),
    )


def resolve(spec: str) -> Policy:
    """Resolve a preset name or file path.

    Raises:
        KeyError: if the spec is neither a preset nor an existing file.
        DataError: if the file is malformed.
    """
    if spec in presets():
        return Policy(name=spec, base=spec)
    path = Path(spec)
    if path.is_file():
        return load_file(path)
    raise KeyError(spec)
