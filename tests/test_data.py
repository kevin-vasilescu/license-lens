from license_lens import licenses, rules
from license_lens.policy import presets


def test_license_table() -> None:
    t = licenses.table()
    assert len(t) == 27
    assert all(c in licenses.CATEGORIES for c, _ in t.values())
    assert all(v in t for v in licenses.DEPRECATED.values())


def test_rules_and_presets() -> None:
    assert set(rules.table()) == {"DENIED", "UNKNOWN_LICENSE", "REVIEW", "NORMALIZED", "OVERRIDDEN"}
    assert set(presets()) == {"strict", "default", "relaxed"}
