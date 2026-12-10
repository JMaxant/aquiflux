from collections.abc import Callable
from pathlib import Path

import pytest


@pytest.fixture
def read_hubeau_json() -> Callable[[str], str]:
    def _load(filename: str) -> str:
        file_path = Path(__file__).parent.parent / "fixtures" / "hubeau" / filename
        return file_path.read_text(encoding="utf-8")

    return _load
