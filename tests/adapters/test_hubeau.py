import json
from collections.abc import Callable
from pathlib import Path

import pytest

from aquiflux.adapters.hubeau import HubeauPage


@pytest.fixture
def hubeau_json() -> Callable[[str], dict[str, str]]:
    def loader(filename: str) -> dict[str, str]:
        file_path = Path(__file__).parent.parent / "fixtures" / "hubeau" / filename
        with file_path.open("r") as file:
            data = json.load(file)
            assert isinstance(data, dict), f"Invalid data format in {filename}"

            return data

    return loader


def test_hubeau_json_fixtures_load(
    hubeau_json: Callable[[str], dict[str, str]],
) -> None:
    data = hubeau_json("chroniques.json")
    assert "data" in data


def test_hubeau_chroniques_model_validity(
    hubeau_json: Callable[[str], dict[str, str]],
) -> None:
    page = HubeauPage.model_validate(hubeau_json("chroniques.json"))
    first_item = page.data[0]

    assert first_item.groundwater_level == 75.88
