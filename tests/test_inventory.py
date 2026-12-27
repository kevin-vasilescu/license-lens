import pytest

from license_lens.errors import DataError
from license_lens.inventory import parse

H = "package,version,license,scope\n"


@pytest.mark.parametrize(("text", "frag"), [
    ("package,version\nx,1\n", "line 1: missing column"),
    ("", "empty"),
    (H + "a,1,MIT,prod\n", "line 2: scope"),
    (H + "a,1,MIT,dev\na,1,MIT,dev\n", "line 3: duplicate"),
    (H + ",1,MIT,dev\n", "line 2: package is empty"),
    (H + "a,,MIT,dev\n", "line 2: version is empty"),
])
def test_errors(text: str, frag: str) -> None:
    with pytest.raises(DataError, match=frag):
        parse(text)


def test_valid_variants() -> None:
    assert len(parse(H + "a,1,MIT,runtime\na,2,MIT,runtime\n")) == 2
    assert parse(H + "a,1,MIT,DEV\n")[0].scope == "dev"
    assert parse("package,version,license\na,1,MIT\n")[0].scope == "runtime"
    assert parse("\ufeffpackage,version,license,scope\r\na,1,MIT,runtime\r\n")[0].package == "a"
