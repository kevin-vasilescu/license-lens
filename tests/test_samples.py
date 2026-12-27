from license_lens import analysis, inventory
from license_lens.policy import resolve
from license_lens.samples import SPECS, generate


def test_sample_promises() -> None:
    heads = set()
    for name, (_, count) in SPECS.items():
        rows = inventory.parse(generate(name))
        assert len(rows) == count
        assert generate(name) == generate(name)
        a = analysis.analyze(rows, resolve("default"))
        rules = {f.rule for f in a.findings}
        assert {"DENIED", "REVIEW", "UNKNOWN_LICENSE", "NORMALIZED"} <= rules, name
        assert any(" OR " in r.license for r in rows)
        assert any(r.scope == "dev" for r in rows)
        heads.add(a.headline())
    assert len(heads) == 3
