import json
from collections.abc import Callable
from datetime import date

import httpx
import pytest
from pytest_httpx import HTTPXMock

from aquiflux.adapters.hubeau import (
    HubeauError,
    fetch_measurements_by_date_range,
    fetch_stations_by_department,
)
from aquiflux.domain.bss_id import BssId
from aquiflux.domain.department_code import DepartmentCode

_BASE_URL = "https://hubeau.eaufrance.fr/api/v1/"
_STATIONS_FIRST_PAGE_URL = (
    f"{_BASE_URL}niveaux_nappes/stations?code_departement=35&size=5000"
)
_MEASUREMENTS_PAGE_URL = (
    f"{_BASE_URL}niveaux_nappes/chroniques?bss_id=BSS000TPNY&size=5000&sort=asc"
)


def test_returns_no_station_when_department_has_none(
    read_hubeau_json: Callable[[str], str],
    httpx_mock: HTTPXMock,
) -> None:
    payload = json.loads(read_hubeau_json("stations_empty.json"))
    httpx_mock.add_response(
        url=_STATIONS_FIRST_PAGE_URL,
        json=payload,
    )
    with httpx.Client(base_url=_BASE_URL) as client:
        stations = fetch_stations_by_department(client, DepartmentCode.parse("35"))

    assert stations == []


def test_stops_after_first_page_when_next_is_null(
    read_hubeau_json: Callable[[str], str],
    httpx_mock: HTTPXMock,
) -> None:
    payload = json.loads(read_hubeau_json("stations_last_page.json"))
    httpx_mock.add_response(
        url=_STATIONS_FIRST_PAGE_URL,
        json=payload,
    )
    with httpx.Client(base_url=_BASE_URL) as client:
        stations = fetch_stations_by_department(client, DepartmentCode.parse("35"))

    expected_codes = [
        "02478X0122/PZ",
        "03535X0043/PZ",
        "02835X0055/PZ",
        "02478X0156/PZ",
        "03182X0027/PZ",
        "03175X0338/PZ",
        "03172X0088/PZ",
        "03162X0049/PZ",
    ]

    assert [station.bss_code for station in stations] == expected_codes


def test_follows_next_and_concatenates_pages(
    read_hubeau_json: Callable[[str], str],
    httpx_mock: HTTPXMock,
) -> None:
    first_page = json.loads(read_hubeau_json("stations.json"))
    second_page = json.loads(read_hubeau_json("stations_last_page.json"))

    expected_codes = [
        station["code_bss"] for station in first_page["data"] + second_page["data"]
    ]

    httpx_mock.add_response(
        url=_STATIONS_FIRST_PAGE_URL,
        json=first_page,
    )
    httpx_mock.add_response(
        url=first_page["next"],
        json=second_page,
    )

    with httpx.Client(base_url=_BASE_URL) as client:
        stations = fetch_stations_by_department(client, DepartmentCode.parse("35"))

    assert [station.bss_code for station in stations] == expected_codes


def test_url_parameters_are_applied(
    read_hubeau_json: Callable[[str], str],
    httpx_mock: HTTPXMock,
) -> None:
    # Add a payload without any URL: pytest-httpx will use it on any subsequent call.
    payload = json.loads(read_hubeau_json("stations_empty.json"))
    httpx_mock.add_response(json=payload)
    with httpx.Client(base_url=_BASE_URL) as client:
        fetch_stations_by_department(client, DepartmentCode.parse("2A"))

    request = httpx_mock.get_request()
    assert request is not None

    expected_parameters = {"code_departement": "2A", "size": "5000"}
    assert request.url.params == httpx.QueryParams(expected_parameters)


@pytest.mark.parametrize(
    "code",
    [
        pytest.param(400, id="4xx"),
        pytest.param(500, id="5xx"),
    ],
)
def test_http_error_status_raises_exception(
    httpx_mock: HTTPXMock,
    code: int,
) -> None:
    httpx_mock.add_response(status_code=code)
    with (
        pytest.raises(HubeauError) as exc_info,
        httpx.Client(base_url=_BASE_URL) as client,
    ):
        fetch_stations_by_department(client, DepartmentCode.parse("35"))

    cause = exc_info.value.__cause__
    assert isinstance(cause, httpx.HTTPStatusError)
    assert cause.response.status_code == code


def test_transport_error_raises_exception(httpx_mock: HTTPXMock) -> None:
    timeout_exception = httpx.TimeoutException("Timed out")
    httpx_mock.add_exception(timeout_exception)

    with (
        pytest.raises(HubeauError) as exc_info,
        httpx.Client(base_url=_BASE_URL) as client,
    ):
        fetch_stations_by_department(client, DepartmentCode.parse("35"))

    assert exc_info.value.__cause__ is timeout_exception


def test_returns_no_measurement_when_station_has_none(
    httpx_mock: HTTPXMock, read_hubeau_json: Callable[[str], str]
) -> None:
    payload = json.loads(read_hubeau_json("chroniques_empty.json"))
    httpx_mock.add_response(
        url=f"{_BASE_URL}niveaux_nappes/chroniques?bss_id=BSS999ZZZZ&size=5000&sort=asc",
        json=payload,
    )
    with httpx.Client(base_url=_BASE_URL) as client:
        measurements = fetch_measurements_by_date_range(
            client, BssId.parse("BSS999ZZZZ")
        )

    assert measurements == []


def test_measurement_follows_next_and_concatenates_pages(
    httpx_mock: HTTPXMock,
    read_hubeau_json: Callable[[str], str],
) -> None:
    first_page = json.loads(read_hubeau_json("chroniques.json"))
    last_page = json.loads(read_hubeau_json("chroniques_last_page.json"))
    httpx_mock.add_response(
        url=_MEASUREMENTS_PAGE_URL,
        json=first_page,
    )
    httpx_mock.add_response(url=first_page["next"], json=last_page)

    with httpx.Client(base_url=_BASE_URL) as client:
        measurements = fetch_measurements_by_date_range(
            client, BssId.parse("BSS000TPNY")
        )

    expected_measurements = [
        measurement["niveau_nappe_eau"]
        for measurement in first_page["data"] + last_page["data"]
    ]
    assert [
        measurement.groundwater_level for measurement in measurements
    ] == expected_measurements


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        pytest.param(
            date(2020, 1, 1),
            date(2021, 1, 1),
            {"date_debut_mesure": "2020-01-01", "date_fin_mesure": "2021-01-01"},
            id="both-dates",
        ),
        pytest.param(
            date(2020, 1, 1),
            None,
            {"date_debut_mesure": "2020-01-01"},
            id="start-date-only",
        ),
        pytest.param(
            None,
            date(2021, 1, 1),
            {"date_fin_mesure": "2021-01-01"},
            id="end-date-only",
        ),
        pytest.param(
            date(2020, 1, 1),
            date(2020, 1, 1),
            {"date_debut_mesure": "2020-01-01", "date_fin_mesure": "2020-01-01"},
            id="same-dates",
        ),
        pytest.param(None, None, {}, id="neither-dates"),
    ],
)
def test_measurement_date_parameters_are_applied(
    httpx_mock: HTTPXMock,
    read_hubeau_json: Callable[[str], str],
    start: date | None,
    end: date | None,
    expected: dict[str, str],
) -> None:
    payload = json.loads(read_hubeau_json("chroniques_empty.json"))
    httpx_mock.add_response(json=payload)

    with httpx.Client(base_url=_BASE_URL) as client:
        fetch_measurements_by_date_range(
            client,
            BssId.parse("BSS000TPNY"),
            start=start,
            end=end,
        )

    request = httpx_mock.get_request()
    assert request is not None

    expected_parameters = {
        **expected,
        "bss_id": "BSS000TPNY",
        "size": "5000",
        "sort": "asc",
    }
    assert request.url.params == httpx.QueryParams(expected_parameters)


def test_measurement_end_date_before_start_date_fails(
    httpx_mock: HTTPXMock,
) -> None:
    with (
        pytest.raises(ValueError, match=r"End date is earlier"),
        httpx.Client(base_url=_BASE_URL) as client,
    ):
        fetch_measurements_by_date_range(
            client,
            BssId.parse("BSS000TPNY"),
            start=date(2021, 1, 1),
            end=date(2020, 1, 1),
        )
