import json
from collections.abc import Callable

import httpx
from pytest_httpx import HTTPXMock

from aquiflux.adapters.hubeau import fetch_stations_by_department
from aquiflux.domain.department_code import DepartmentCode

_BASE_URL = "https://hubeau.eaufrance.fr/api/v1/"


def test_fetches_empty_stations(
    read_hubeau_json: Callable[[str], str], httpx_mock: HTTPXMock
) -> None:
    payload = json.loads(read_hubeau_json("stations_empty.json"))
    httpx_mock.add_response(
        url=f"{_BASE_URL}niveaux_nappes/stations?code_departement=35&format=json&size=5000",
        json=payload,
    )
    with httpx.Client(base_url=_BASE_URL) as client:
        stations = fetch_stations_by_department(client, DepartmentCode.parse("35"))

    assert stations == []
