import json
from collections.abc import Mapping
from datetime import date
from pathlib import Path

import pydantic
import pytest

from aquiflux.adapters.hubeau import (
    HubeauMeasurement,
    HubeauMeasurementPage,
)

_VALID_MEASUREMENT = {
    "code_bss": "string",
    "date_mesure": "2025-02-17",
    "niveau_nappe_eau": 75.88,
    "profondeur_nappe": 9.27,
    "statut": "Donnée contrôlée niveau 2",
    "qualification": "Correcte",
}


def load_fixture(filename: str) -> str:
    file_path = Path(__file__).parent.parent / "fixtures" / "hubeau" / filename
    return file_path.read_text(encoding="utf-8")


@pytest.fixture
def first_measurement() -> HubeauMeasurement:
    page = HubeauMeasurementPage.model_validate_json(load_fixture("chroniques.json"))
    return page.data[0]


def test_chroniques_page_parses_groundwater_level(
    first_measurement: HubeauMeasurement,
) -> None:
    assert first_measurement.groundwater_level == 75.88


def test_chroniques_page_parses_measured_on(
    first_measurement: HubeauMeasurement,
) -> None:
    assert first_measurement.measured_on == date(2005, 2, 17)


@pytest.mark.parametrize(
    ("property_name", "expected"),
    [
        pytest.param("bss_code", "02465X0061/F", id="bss-code-alias"),
        pytest.param("depth_to_water", 9.27, id="depth-to-water-alias"),
        pytest.param(
            "validation_status",
            "Donnée contrôlée niveau 2",
            id="validation-status-alias",
        ),
        pytest.param("quality", "Correcte", id="quality-alias"),
    ],
)
def test_chroniques_page_parses_aliased_fields(
    first_measurement: HubeauMeasurement,
    property_name: str,
    expected: str | float,
) -> None:
    assert getattr(first_measurement, property_name) == expected


def test_chroniques_page_parses_empty_response() -> None:
    page = HubeauMeasurementPage.model_validate_json(
        load_fixture("chroniques_empty.json")
    )
    assert page.data == []


def as_page_json(measurement: Mapping[str, object]) -> str:
    return json.dumps({"data": [measurement]})


def test_chroniques_page_accepts_valid_payload() -> None:
    HubeauMeasurementPage.model_validate_json(as_page_json(_VALID_MEASUREMENT))


@pytest.mark.parametrize(
    "value",
    [
        pytest.param(
            as_page_json({**_VALID_MEASUREMENT, "niveau_nappe_eau": "Invalid String"}),
            id="invalid-type",
        ),
        pytest.param(
            as_page_json(
                {k: v for k, v in _VALID_MEASUREMENT.items() if k != "niveau_nappe_eau"}
            ),
            id="missing-key",
        ),
        pytest.param("<html>502 Bad Gateway</html>", id="no-json"),
    ],
)
def test_chroniques_page_rejects_invalid_payload(value: str) -> None:
    with pytest.raises(pydantic.ValidationError):
        HubeauMeasurementPage.model_validate_json(value)
