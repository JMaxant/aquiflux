import dataclasses
import json
from collections.abc import Callable, Mapping
from datetime import UTC, date, datetime

import pydantic
import pytest

from aquiflux.adapters.hubeau import (
    HubeauMeasurement,
    HubeauMeasurementPage,
    HubeauRealtimeMeasurement,
    HubeauRealtimeMeasurementPage,
    HubeauStation,
    HubeauStationPage,
    UnknownHubeauLabel,
    to_measurement,
    to_station,
)
from aquiflux.domain.bss_id import BssId
from aquiflux.domain.department_code import DepartmentCode
from aquiflux.domain.measurement import (
    Measurement,
    MeasurementQuality,
    ValidationStatus,
)
from aquiflux.domain.station import Station

_EXPECTED_STATION = Station(
    bss_code="02463X0586/F11",
    first_measured_on=date(2025, 1, 1),
    last_measured_on=date(2025, 12, 31),
    municipality_code="35270",
    municipality_name="Saint-Georges-de-Gréhaigne",
    longitude=-1.537772755,
    latitude=48.599214301,
    aquifer_codes=("173AA11",),
    bss_id=BssId.parse("BSS000TPJK"),
    measurement_count=2,
    department_code=DepartmentCode.parse("35"),
    ground_elevation=6.64,
)

_VALID_MEASUREMENT = {
    "code_bss": "02465X0061/F",
    "bss_id": "BSS000TPNY",
    "date_mesure": "2025-02-17",
    "niveau_nappe_eau": 75.88,
    "profondeur_nappe": 9.27,
    "statut": "Donnée contrôlée niveau 2",
    "qualification": "Correcte",
}

_VALID_STATION = {
    "code_bss": "02463X0586/F11",
    "date_debut_mesure": "2025-01-01",
    "date_fin_mesure": "2025-12-31",
    "code_commune_insee": "35270",
    "nom_commune": "Saint-Georges-de-Gréhaigne",
    "x": -1.537772755,
    "y": 48.599214301,
    "codes_bdlisa": ["173AA11"],
    "bss_id": "BSS000TPJK",
    "nb_mesures_piezo": 2,
    "code_departement": "35",
    "altitude_station": "6.64",
}

_VALID_REALTIME_MEASUREMENT = {
    "code_bss": "02465X0061/F",
    "niveau_eau_ngf": 76.21,
    "profondeur_nappe": 8.94,
    "date_mesure": "2026-12-06T08:00:00Z",
}


@pytest.fixture
def first_measurement(read_hubeau_json: Callable[[str], str]) -> HubeauMeasurement:
    page = HubeauMeasurementPage.model_validate_json(
        read_hubeau_json("chroniques.json")
    )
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
        pytest.param("bss_id", "BSS000TPNY", id="bss-id"),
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


def test_chroniques_page_parses_empty_response(
    read_hubeau_json: Callable[[str], str],
) -> None:
    page = HubeauMeasurementPage.model_validate_json(
        read_hubeau_json("chroniques_empty.json")
    )
    assert page.data == []


def as_page_json(measurement: Mapping[str, object]) -> str:
    return json.dumps({"data": [measurement], "next": None})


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


@pytest.fixture
def first_station(read_hubeau_json: Callable[[str], str]) -> HubeauStation:
    page = HubeauStationPage.model_validate_json(read_hubeau_json("stations.json"))
    return page.data[0]


@pytest.mark.parametrize(
    ("field_name", "expected"),
    [
        pytest.param("bss_code", "02463X0586/F11", id="bss-code-expected"),
        pytest.param("bss_id", "BSS000TPJK", id="bss-id-expected"),
        pytest.param("department_code", "35", id="department-code-expected"),
        pytest.param("municipality_code", "35270", id="municipality-code-expected"),
        pytest.param(
            "municipality_name",
            "Saint-Georges-de-Gréhaigne",
            id="municipality-name-expected",
        ),
        pytest.param("longitude", -1.537772755, id="longitude-expected"),
        pytest.param("latitude", 48.599214301, id="latitude-expected"),
        pytest.param("ground_elevation", None, id="ground-elevation-expected"),
        pytest.param("first_measured_on", None, id="first-measured-expected"),
        pytest.param("last_measured_on", None, id="last-measured-expected"),
        pytest.param("measurement_count", 0, id="measurement-count-expected"),
        pytest.param("aquifer_codes", ["173AA11"], id="aquifer-code-expected"),
    ],
)
def test_station_page_parses_station_fields(
    first_station: HubeauStation, field_name: str, expected: object
) -> None:
    assert getattr(first_station, field_name) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        pytest.param("6.64", 6.64, id="elevation-float-value"),
        pytest.param("-999.0", None, id="elevation-unknown-value"),
        pytest.param(None, None, id="elevation-none-value"),
    ],
)
def test_station_parses_ground_elevation(
    value: str | None, expected: float | None
) -> None:
    station = HubeauStation.model_validate(
        {**_VALID_STATION, "altitude_station": value}
    )
    assert station.ground_elevation == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        pytest.param(
            ["173AA11", "ABCDEF"], ["173AA11", "ABCDEF"], id="aquifer-codes-str-list"
        ),
        pytest.param(None, None, id="aquifer-codes-none-is-none"),
    ],
)
def test_station_parses_aquifer_codes(
    value: list[str] | None, expected: list[str] | None
) -> None:
    station = HubeauStation.model_validate({**_VALID_STATION, "codes_bdlisa": value})
    assert station.aquifer_codes == expected


@pytest.fixture
def first_realtime_measurement(
    read_hubeau_json: Callable[[str], str],
) -> HubeauRealtimeMeasurement:
    page = HubeauRealtimeMeasurementPage.model_validate_json(
        read_hubeau_json("chroniques_tr.json")
    )
    return page.data[0]


@pytest.mark.parametrize(
    ("field_name", "expected"),
    [
        pytest.param("bss_code", "02465X0061/F", id="bss-code-expected"),
        pytest.param(
            "measured_at",
            datetime(2026, 12, 6, 8, 0, tzinfo=UTC),
            id="measured-at-expected",
        ),
        pytest.param("groundwater_level", 76.21, id="groundwater-level-expected"),
        pytest.param("depth_to_water", 8.94, id="depth-to-water-expected"),
    ],
)
def test_chroniques_tr_parses_fields(
    first_realtime_measurement: HubeauRealtimeMeasurement,
    field_name: str,
    expected: object,
) -> None:
    assert getattr(first_realtime_measurement, field_name) == expected


def test_chroniques_tr_measured_at_fails_without_timezone() -> None:
    with pytest.raises(pydantic.ValidationError, match=r"timezone"):
        HubeauRealtimeMeasurement.model_validate(
            {**_VALID_REALTIME_MEASUREMENT, "date_mesure": "2026-12-06T08:00:00"}
        )


def test_hubeau_page_has_pagination(read_hubeau_json: Callable[[str], str]) -> None:
    page = HubeauStationPage.model_validate_json(read_hubeau_json("stations.json"))
    assert (
        page.next
        == "https://hubeau.eaufrance.fr/api/v1/niveaux_nappes/stations?code_departement=35&format=json&pretty&page=2&size=20"
    )


def test_hubeau_page_without_pagination(read_hubeau_json: Callable[[str], str]) -> None:
    page = HubeauStationPage.model_validate_json(
        read_hubeau_json("stations_last_page.json")
    )

    assert page.next is None


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        pytest.param(
            _VALID_STATION, _EXPECTED_STATION, id="valid-station-with-aquifer-codes"
        ),
        pytest.param(
            {**_VALID_STATION, "codes_bdlisa": None},
            dataclasses.replace(_EXPECTED_STATION, aquifer_codes=None),
            id="valid-station-without-aquifer-codes",
        ),
    ],
)
def test_hubeau_station_conversion_to_entity(
    payload: Mapping[str, object],
    expected: Station,
) -> None:
    station = to_station(HubeauStation.model_validate(payload))

    assert station == expected


def test_measurement_conversion_to_entity() -> None:
    hubeau_measurement = to_measurement(
        HubeauMeasurement.model_validate(_VALID_MEASUREMENT)
    )
    measurement = Measurement(
        bss_code="02465X0061/F",
        bss_id=BssId.parse("BSS000TPNY"),
        measured_on=date(2025, 2, 17),
        groundwater_level=75.88,
        depth_to_water=9.27,
        validation_status=ValidationStatus.CONTROLLED_LEVEL_2,
        quality=MeasurementQuality.CORRECT,
    )

    assert measurement == hubeau_measurement


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        pytest.param("Donnée brute", ValidationStatus.RAW, id="validation-status-raw"),
        pytest.param(
            "Donnée contrôlée niveau 1",
            ValidationStatus.CONTROLLED_LEVEL_1,
            id="validation-status-level-1",
        ),
        pytest.param(
            "Donnée contrôlée niveau 2",
            ValidationStatus.CONTROLLED_LEVEL_2,
            id="validation-status-level-2",
        ),
        pytest.param(
            "Donnée interprétée",
            ValidationStatus.INTERPRETED,
            id="validation-status-interpreted",
        ),
    ],
)
def test_validation_status_is_mapped(value: str, expected: ValidationStatus) -> None:
    measurement = to_measurement(
        HubeauMeasurement.model_validate({**_VALID_MEASUREMENT, "statut": value})
    )

    assert measurement.validation_status == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        pytest.param(
            "Correcte", MeasurementQuality.CORRECT, id="measurement-quality-correct"
        ),
        pytest.param(
            "Incorrecte",
            MeasurementQuality.INCORRECT,
            id="measurement-quality-incorrect",
        ),
        pytest.param(
            "Incertaine",
            MeasurementQuality.UNCERTAIN,
            id="measurement-quality-uncertain",
        ),
        pytest.param(
            "Non qualifié",
            MeasurementQuality.NOT_ASSESSED,
            id="measurement-quality-not-assessed",
        ),
        pytest.param(
            "Qualification non definissable",
            MeasurementQuality.NOT_ASSESSABLE,
            id="measurement-quality-not-assessable",
        ),
    ],
)
def test_measurement_quality_is_mapped(
    value: str,
    expected: MeasurementQuality,
) -> None:
    measurement = to_measurement(
        HubeauMeasurement.model_validate({**_VALID_MEASUREMENT, "qualification": value})
    )

    assert measurement.quality == expected


@pytest.mark.parametrize(
    ("field", "property"),
    [("statut", "validation_status"), ("qualification", "quality")],
)
def test_measurement_enums_invalid_keys(field: str, property: str) -> None:
    hubeau_measurement = HubeauMeasurement.model_validate(
        {**_VALID_MEASUREMENT, field: "UNKNOWN KEY"}
    )
    with pytest.raises(
        UnknownHubeauLabel,
        match=f"Unknown label 'UNKNOWN KEY' provided for property '{property}'",
    ):
        to_measurement(hubeau_measurement)
