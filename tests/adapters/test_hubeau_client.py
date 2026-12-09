import json
from collections.abc import Callable

import httpx
from pytest_httpx import HTTPXMock

from aquiflux.adapters.hubeau import fetch_stations_by_department
from aquiflux.domain.department_code import DepartmentCode

_BASE_URL = "https://hubeau.eaufrance.fr/api/v1/"


def test_fetches_empty_stations(
    read_hubeau_json: Callable[[str], str],
    httpx_mock: HTTPXMock,
) -> None:
    payload = json.loads(read_hubeau_json("stations_empty.json"))
    httpx_mock.add_response(
        url=f"{_BASE_URL}niveaux_nappes/stations?code_departement=35&format=json&size=5000",
        json=payload,
    )
    with httpx.Client(base_url=_BASE_URL) as client:
        stations = fetch_stations_by_department(client, DepartmentCode.parse("35"))

    assert stations == []


def test_fetches_single_page_stations(
    read_hubeau_json: Callable[[str], str],
    httpx_mock: HTTPXMock,
) -> None:
    payload = json.loads(read_hubeau_json("stations_last_page.json"))
    httpx_mock.add_response(
        url=f"{_BASE_URL}niveaux_nappes/stations?code_departement=35&format=json&size=5000",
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


def test_fetches_multi_page_stations(
    read_hubeau_json: Callable[[str], str],
    httpx_mock: HTTPXMock,
) -> None:
    first_page = json.loads(read_hubeau_json("stations.json"))
    second_page = json.loads(read_hubeau_json("stations_last_page.json"))

    expected_codes = [
        station["code_bss"] for station in first_page["data"] + second_page["data"]
    ]

    httpx_mock.add_response(
        url=f"{_BASE_URL}niveaux_nappes/stations?code_departement=35&format=json&size=5000",
        json=first_page,
    )
    httpx_mock.add_response(
        url=first_page["next"],
        json=second_page,
    )

    with httpx.Client(base_url=_BASE_URL) as client:
        stations = fetch_stations_by_department(client, DepartmentCode.parse("35"))

    assert [station.bss_code for station in stations] == expected_codes
