from datetime import date
from pathlib import Path

from aquiflux.adapters.hubeau import HubeauPage


def load_fixture(filename: str) -> str:
    file_path = Path(__file__).parent.parent / "fixtures" / "hubeau" / filename
    return file_path.read_text(encoding="utf-8")


def test_chroniques_page_parses_groundwater_level() -> None:
    page = HubeauPage.model_validate_json(load_fixture("chroniques.json"))
    first_item = page.data[0]

    assert first_item.groundwater_level == 75.88


def test_chroniques_page_parses_measured_on() -> None:
    page = HubeauPage.model_validate_json(load_fixture("chroniques.json"))
    first_item = page.data[0]

    assert first_item.measured_on == date(2005, 2, 17)
