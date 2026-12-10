import json
from collections.abc import Callable

import httpx
import pytest
from pytest_httpx import HTTPXMock

from aquiflux.adapters.hubeau import HubeauError, fetch_stations_by_department
from aquiflux.domain.department_code import DepartmentCode

_BASE_URL = "https://hubeau.eaufrance.fr/api/v1/"
_FIRST_PAGE_URL = f"{_BASE_URL}niveaux_nappes/stations?code_departement=35&size=5000"


def test_returns_no_station_when_department_has_none(
    read_hubeau_json: Callable[[str], str],
    httpx_mock: HTTPXMock,
) -> None:
    payload = json.loads(read_hubeau_json("stations_empty.json"))
    httpx_mock.add_response(
        url=_FIRST_PAGE_URL,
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
        url=_FIRST_PAGE_URL,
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
        url=_FIRST_PAGE_URL,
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
