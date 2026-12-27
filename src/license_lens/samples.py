"""Deterministic fictional sample inventories."""

from __future__ import annotations

import random

SPECS = {"web-app": (101, 60), "data-pipeline": (202, 45), "mobile-sdk": (303, 35)}

_SYL = ["ka", "lo", "mi", "ra", "ve", "tu", "zen", "bor", "qui", "nal", "dex", "fy", "gro", "hal", "jun", "pex"]
_FIXED = ["GPL-3.0", "LGPL-2.1+", "AGPL-3.0-only", "", "Custom EULA", "mit", "MIT OR GPL-3.0-only", "Apache License 2.0"]
_WEIGHTED = (
    [("MIT", 30), ("Apache-2.0", 22), ("BSD-3-Clause", 12), ("ISC", 8), ("BSD-2-Clause", 6)]
    + [("MPL-2.0", 3), ("LGPL-3.0-only", 2), ("GPL-2.0-only", 2), ("The MIT License", 2)]
    + [("Apache-2.0 OR MIT", 3), ("(MIT OR Apache-2.0) AND BSD-3-Clause", 2), ("Zlib", 2)]
    + [("EPL-2.0", 1), ("BUSL-1.1", 1), ("Unlicense", 1), ("", 1), ("Proprietary", 1)]
)


def _pick(r: random.Random) -> str:
    total = sum(w for _, w in _WEIGHTED)
    x = r.random() * total
    for lic, weight in _WEIGHTED:
        x -= weight
        if x < 0:
            return lic
    return _WEIGHTED[0][0]


def generate(name: str) -> str:
    """Return inventory CSV text for a sample name."""
    seed, count = SPECS[name]
    r = random.Random(seed)
    seen: set[str] = set()
    lines = ["package,version,license,scope"]
    for i in range(count):
        while True:
            pkg = "".join(_SYL[int(r.random() * len(_SYL))] for _ in range(2 + int(r.random() * 2)))
            if pkg not in seen:
                seen.add(pkg)
                break
        version = f"{1 + int(r.random() * 4)}.{int(r.random() * 10)}.{int(r.random() * 10)}"
        lic = _pick(r)
        if i < len(_FIXED) - (seed % 3):
            lic = _FIXED[(i + seed) % len(_FIXED)]
        scope = "dev" if (i % 7 == 3) else "runtime"
        field = f'"{lic}"' if "," in lic else lic
        lines.append(f"{pkg},{version},{field},{scope}")
    return "\n".join(lines) + "\n"
