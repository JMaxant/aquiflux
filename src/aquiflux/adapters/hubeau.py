import json
from datetime import date
from typing import Annotated

from httpx import Client
from pydantic import AfterValidator, AwareDatetime, BaseModel, Field

from aquiflux.domain.department_code import DepartmentCode

_UNKNOWN_ELEVATION_VALUE = -999.0
_PAGE_SIZE = 5000


class HubeauMeasurement(BaseModel):
    bss_code: str = Field(alias="code_bss")
    measured_on: date = Field(alias="date_mesure")
    groundwater_level: float = Field(alias="niveau_nappe_eau")
    depth_to_water: float = Field(alias="profondeur_nappe")
    validation_status: str = Field(alias="statut")
    quality: str = Field(alias="qualification")


def _unknown_elevation_to_none(value: float | None) -> float | None:
    if value == _UNKNOWN_ELEVATION_VALUE:
        return None
    return value


class HubeauStation(BaseModel):
    bss_code: str = Field(alias="code_bss")
    bss_id: str
    department_code: str = Field(alias="code_departement")
    municipality_code: str = Field(alias="code_commune_insee")
    municipality_name: str = Field(alias="nom_commune")
    longitude: float = Field(alias="x")
    latitude: float = Field(alias="y")
    ground_elevation: Annotated[
        float | None, AfterValidator(_unknown_elevation_to_none)
    ] = Field(alias="altitude_station")
    first_measured_on: date | None = Field(alias="date_debut_mesure")
    last_measured_on: date | None = Field(alias="date_fin_mesure")
    measurement_count: int = Field(alias="nb_mesures_piezo")
    aquifer_codes: list[str] | None = Field(alias="codes_bdlisa")


class HubeauRealtimeMeasurement(BaseModel):
    bss_code: str = Field(alias="code_bss")
    measured_at: AwareDatetime = Field(alias="date_mesure")
    groundwater_level: float = Field(alias="niveau_eau_ngf")
    depth_to_water: float = Field(alias="profondeur_nappe")


class HubeauPage[T: BaseModel](BaseModel):
    data: list[T]
    next: str | None


HubeauMeasurementPage = HubeauPage[HubeauMeasurement]
HubeauStationPage = HubeauPage[HubeauStation]
HubeauRealtimeMeasurementPage = HubeauPage[HubeauRealtimeMeasurement]


def fetch_stations_by_department(
    client: Client, department: DepartmentCode
) -> list[HubeauStation]:
    url = "niveaux_nappes/stations"
    response = client.get(
        url,
        params={
            "code_departement": str(department),
            "format": "json",
            "size": _PAGE_SIZE,
        },
    )

    content = json.loads(response.content)
    page = HubeauStationPage.model_validate(content)
    stations = page.data
    while page.next:
        response = client.get(
            page.next,
        )
        content = json.loads(response.content)
        page = HubeauStationPage.model_validate(content)

        for station in page.data:
            stations.append(station)

    return stations
