from pathlib import Path

import pytest

FIX = Path(__file__).parent / "fixtures"


@pytest.fixture
def small() -> Path:
    return FIX / "small" / "inventory.csv"


@pytest.fixture
def pol() -> Path:
    return FIX / "policies"
