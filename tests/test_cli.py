import json
from pathlib import Path

import pytest

from license_lens.cli import main

HEAD = {
    "default": "12 packages (11 runtime, 1 dev; 11 gated). Verdicts: 5 allowed, 2 review, 2 unknown, 2 denied. "
    "8 findings: 4 errors, 2 warnings, 2 info.",
    "relaxed": "12 packages (11 runtime, 1 dev; 11 gated). Verdicts: 7 allowed, 2 review, 2 unknown, 0 denied. "
    "6 findings: 2 errors, 2 warnings, 2 info.",
    "strict": "12 packages (11 runtime, 1 dev; 11 gated). Verdicts: 5 allowed, 0 review, 2 unknown, 4 denied. "
    "8 findings: 6 errors, 0 warnings, 2 info.",
}


def run(capsys: pytest.CaptureFixture[str], *argv: object) -> tuple[int, str]:
    code = main([str(a) for a in argv])
    return code, capsys.readouterr().out


def findings(capsys: pytest.CaptureFixture[str], small: Path, *extra: object) -> list[tuple[str, str, str]]:
    code, out = run(capsys, "check", small, "--format", "json", *extra)
    assert code == 0
    return [(f["severity"], f["rule"], f["package"]) for f in json.loads(out)["findings"]]


@pytest.mark.parametrize("name", ["default", "relaxed", "strict"])
def test_headlines(capsys: pytest.CaptureFixture[str], small: Path, name: str) -> None:
    _, out = run(capsys, "check", small, "--policy", name)
    assert out.splitlines()[0] == HEAD[name]


def test_default_findings(capsys: pytest.CaptureFixture[str], small: Path) -> None:
    assert findings(capsys, small) == [
        ("error", "DENIED", "charlie"), ("error", "DENIED", "golf"),
        ("error", "UNKNOWN_LICENSE", "foxtrot"), ("error", "UNKNOWN_LICENSE", "india"),
        ("warning", "REVIEW", "echo"), ("warning", "REVIEW", "hotel"),
        ("info", "NORMALIZED", "charlie"), ("info", "NORMALIZED", "kilo"),
    ]


def test_relaxed_findings(capsys: pytest.CaptureFixture[str], small: Path) -> None:
    assert findings(capsys, small, "--policy", "relaxed") == [
        ("error", "UNKNOWN_LICENSE", "foxtrot"), ("error", "UNKNOWN_LICENSE", "india"),
        ("warning", "REVIEW", "charlie"), ("warning", "REVIEW", "golf"),
        ("info", "NORMALIZED", "charlie"), ("info", "NORMALIZED", "kilo"),
    ]


def test_strict_findings(capsys: pytest.CaptureFixture[str], small: Path) -> None:
    assert findings(capsys, small, "--policy", "strict") == [
        ("error", "DENIED", "charlie"), ("error", "DENIED", "echo"), ("error", "DENIED", "golf"),
        ("error", "DENIED", "hotel"), ("error", "UNKNOWN_LICENSE", "foxtrot"),
        ("error", "UNKNOWN_LICENSE", "india"), ("info", "NORMALIZED", "charlie"), ("info", "NORMALIZED", "kilo"),
    ]


def test_include_dev(capsys: pytest.CaptureFixture[str], small: Path) -> None:
    _, out = run(capsys, "check", small, "--include-dev")
    assert out.splitlines()[0] == (
        "12 packages (11 runtime, 1 dev; 12 gated). Verdicts: 5 allowed, 2 review, 2 unknown, 3 denied. "
        "9 findings: 5 errors, 2 warnings, 2 info."
    )
    got = findings(capsys, small, "--include-dev")
    assert got[:3] == [("error", "DENIED", "charlie"), ("error", "DENIED", "golf"), ("error", "DENIED", "juliet")]


def test_override_policy(capsys: pytest.CaptureFixture[str], small: Path, pol: Path) -> None:
    got = findings(capsys, small, "--policy", pol / "override.json")
    assert got == [
        ("error", "DENIED", "golf"), ("error", "UNKNOWN_LICENSE", "foxtrot"), ("error", "UNKNOWN_LICENSE", "india"),
        ("warning", "REVIEW", "echo"), ("warning", "REVIEW", "hotel"),
        ("info", "NORMALIZED", "charlie"), ("info", "NORMALIZED", "kilo"), ("info", "OVERRIDDEN", "charlie"),
    ]
    _, out = run(capsys, "check", small, "--policy", pol / "override.json")
    assert "6 allowed, 2 review, 2 unknown, 1 denied" in out


def test_deny_ids_policy(capsys: pytest.CaptureFixture[str], small: Path, pol: Path) -> None:
    got = findings(capsys, small, "--policy", pol / "deny_apache.json")
    assert [g for g in got if g[1] == "DENIED"] == [
        ("error", "DENIED", "bravo"), ("error", "DENIED", "charlie"), ("error", "DENIED", "golf")]
    assert len(got) == 9
    _, out = run(capsys, "check", small, "--policy", pol / "deny_apache.json")
    assert "4 allowed, 2 review, 2 unknown, 3 denied" in out


def test_allow_ids_policy(capsys: pytest.CaptureFixture[str], small: Path, pol: Path) -> None:
    got = findings(capsys, small, "--policy", pol / "allow_lgpl.json")
    assert len(got) == 7
    assert [g for g in got if g[0] == "warning"] == [("warning", "REVIEW", "hotel")]


def test_gates(capsys: pytest.CaptureFixture[str], small: Path) -> None:
    assert run(capsys, "check", small, "--fail-on", "error")[0] == 3
    assert run(capsys, "check", small, "--fail-on", "warning")[0] == 3
    assert run(capsys, "check", small)[0] == 0


def test_exit_codes(capsys: pytest.CaptureFixture[str], small: Path, pol: Path, tmp_path: Path) -> None:
    assert run(capsys, "check", small, "--policy", "nope")[0] == 2
    assert run(capsys, "check", small, "--policy", pol / "bad_key.json")[0] == 1
    assert run(capsys, "check", small, "--out", tmp_path / "a", "--out-dir", tmp_path)[0] == 2
    assert run(capsys, "check", small, "--top", 0)[0] == 2
    assert run(capsys, "validate", tmp_path / "missing.csv")[0] == 1


def test_notices_and_outdir(capsys: pytest.CaptureFixture[str], small: Path, tmp_path: Path) -> None:
    code, _ = run(capsys, "check", small, "--out-dir", tmp_path, "--formats", "md,json,csv", "--notices")
    assert code == 0
    lines = (tmp_path / "inventory" / "NOTICES.txt").read_text().splitlines()
    assert lines == [
        "alpha 1.0.0 MIT", "bravo 2.1.0 Apache-2.0", "charlie 0.9.0 GPL-3.0-only",
        "delta 3.0.0 MIT OR GPL-3.0-only", "echo 1.2.0 LGPL-2.1-or-later", "foxtrot 4.0.0 (missing)",
        "golf 1.0.0 MIT AND GPL-2.0-only", "hotel 2.0.0 GPL-2.0-only WITH Classpath-exception-2.0",
        "india 1.1.0 Custom EULA", "kilo 1.0.0 MIT", "lima 0.1.0 (MIT OR Apache-2.0) AND BSD-3-Clause",
    ]
    for f in ("report.md", "report.json", "report.csv", "tables/packages.csv", "tables/findings.csv", "tables/licenses.csv"):
        assert (tmp_path / "inventory" / f).is_file()


def test_histogram(capsys: pytest.CaptureFixture[str], small: Path) -> None:
    _, out = run(capsys, "check", small, "--format", "json")
    hist = {h["license"]: h["count"] for h in json.loads(out)["histogram"]}
    assert hist["MIT"] == 2 and hist["(missing)"] == 1 and sum(hist.values()) == 11 and len(hist) == 10


def test_deterministic(capsys: pytest.CaptureFixture[str], small: Path) -> None:
    for fmt in ("text", "md", "json", "csv"):
        assert run(capsys, "check", small, "--format", fmt) == run(capsys, "check", small, "--format", fmt)


def test_expr_command(capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run(capsys, "expr", "MIT OR GPL-3.0-only AND GPL-2.0-only")
    assert code == 0 and out.strip().endswith("verdict: ALLOW")
    assert "normalized: MIT OR Apache-2.0" in run(capsys, "expr", "mit or apache-2.0")[1]
    assert run(capsys, "expr", "(MIT")[1].strip().endswith("verdict: UNKNOWN")


def test_misc_commands(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    assert "MIT" in run(capsys, "licenses")[1]
    assert "strict" in run(capsys, "policies", "--format", "md")[1]
    assert run(capsys, "--version")[0] == 0
    assert run(capsys, "sample", "--out", tmp_path)[0] == 0
    assert run(capsys, "validate", tmp_path / "web-app" / "inventory.csv")[0] == 0
