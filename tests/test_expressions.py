import pytest

from license_lens import expr
from license_lens.errors import ExprError
from license_lens.evaluate import verdict
from license_lens.normalize import normalize, parse_normalized
from license_lens.policy import resolve

CASES = [
    ("MIT", "ALLOW"), ("mit", "ALLOW"), ("MIT OR Apache-2.0", "ALLOW"), ("GPL-3.0-only", "DENY"),
    ("MIT AND GPL-3.0-only", "DENY"), ("MIT OR GPL-3.0-only AND GPL-2.0-only", "ALLOW"),
    ("(MIT OR GPL-3.0-only) AND GPL-2.0-only", "DENY"), ("LGPL-3.0+", "REVIEW"),
    ("GPL-2.0-only WITH Classpath-exception-2.0", "REVIEW"), ("GPL-2.0-only WITH Foo-exception", "DENY"),
    ("Apache-2.0 WITH LLVM-exception", "ALLOW"), ("Foo-1.0", "UNKNOWN"), ("Foo-1.0 OR MIT", "ALLOW"),
    ("Foo-1.0 AND MIT", "UNKNOWN"), ("Foo-1.0 OR MPL-2.0", "REVIEW"), ("MPL-2.0 AND Foo-1.0", "UNKNOWN"),
    ("AGPL-3.0", "DENY"), ("BUSL-1.1", "DENY"), ("Apache License, Version 2.0", "ALLOW"),
]


@pytest.mark.parametrize(("text", "want"), CASES)
def test_verdicts(text: str, want: str) -> None:
    node = parse_normalized(text)
    assert node is not None
    assert verdict(node, resolve("default")).name == want


@pytest.mark.parametrize("text", ["(MIT", "MIT)", "MIT OR", "OR MIT", "MIT AND OR GPL-2.0-only",
                                  "Custom EULA", "MIT WITH", "(MIT) WITH Foo", ""])
def test_unparseable(text: str) -> None:
    with pytest.raises(ExprError):
        expr.parse(text)
    assert parse_normalized(text) is None


def test_normalization() -> None:
    assert normalize("mit or apache-2.0") == "MIT OR Apache-2.0"
    assert normalize("LGPL-3.0+") == "LGPL-3.0-or-later"
    assert normalize("AGPL-3.0") == "AGPL-3.0-only"
    assert normalize("Apache License, Version 2.0") == "Apache-2.0"
    assert normalize("  Custom   EULA ") == "Custom EULA"
    assert normalize("( mit OR apache-2.0 )  and bsd-3-clause") == "(MIT OR Apache-2.0) AND BSD-3-Clause"
    for text, _ in CASES:
        assert normalize(normalize(text)) == normalize(text)


def test_precedence_tree() -> None:
    tree = expr.parse("A OR B AND C")
    assert isinstance(tree, expr.Or) and isinstance(tree.right, expr.And)
