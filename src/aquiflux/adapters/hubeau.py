from collections.abc import Iterator, Mapping
from datetime import date
from typing import Annotated

from httpx import URL, Client, HTTPError
from pydantic import AfterValidator, AwareDatetime, BaseModel, Field

from aquiflux.domain.bss_id import BssId
from aquiflux.domain.department_code import DepartmentCode
from aquiflux.domain.measurement import (
    Measurement,
    MeasurementQuality,
    ValidationStatus,
)
from aquiflux.domain.station import Station

_UNKNOWN_ELEVATION_VALUE = -999.0
_PAGE_SIZE = 5000

_VALIDATION_STATUS_BY_LABEL: dict[str, ValidationStatus] = {
    "Donnée brute": ValidationStatus.RAW,
    "Donnée contrôlée niveau 1": ValidationStatus.CONTROLLED_LEVEL_1,
    "Donnée contrôlée niveau 2": ValidationStatus.CONTROLLED_LEVEL_2,
    "Donnée interprétée": ValidationStatus.INTERPRETED,
}

_MEASUREMENT_QUALITY_BY_LABEL: dict[str, MeasurementQuality] = {
    "Correcte": MeasurementQuality.CORRECT,
    "Incorrecte": MeasurementQuality.INCORRECT,
    "Incertaine": MeasurementQuality.UNCERTAIN,
    "Non qualifié": MeasurementQuality.NOT_ASSESSED,
    "Qualification non definissable": MeasurementQuality.NOT_ASSESSABLE,
}


class UnknownHubeauLabel(ValueError):
    """Exception raised when mapping unknown values for validation status and quality"""


class HubeauMeasurement(BaseModel):
    bss_code: str = Field(alias="code_bss")
    bss_id: str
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


class HubeauError(Exception):
    """Raised when a Hub'Eau request failed: network error or error status."""


def _iter_pages_data[T: BaseModel](
    client: Client,
    path: str,
    params: Mapping[str, str | int],
    page_type: type[HubeauPage[T]],
) -> Iterator[T]:
    url: URL | str | None = URL(path, params=params)
    while url is not None:
        try:
            response = client.get(url)
            response.raise_for_status()
        except HTTPError as exc:
            raise HubeauError(
                f"Hub'Eau request to {exc.request.url} failed: {exc}"
            ) from exc

        page = page_type.model_validate_json(response.content)
        yield from page.data
        url = page.next


def fetch_stations_by_department(
    client: Client, department: DepartmentCode
) -> list[HubeauStation]:
    path = "niveaux_nappes/stations"
    params: dict[str, str | int] = {
        "code_departement": department.value,
        "size": _PAGE_SIZE,
    }

    return list(_iter_pages_data(client, path, params, HubeauStationPage))


def fetch_measurements_by_date_range(
    client: Client,
    station: BssId,
    *,
    start: date | None = None,
    end: date | None = None,
) -> list[HubeauMeasurement]:
    if end is not None and start is not None and end < start:
        raise ValueError("End date is earlier than start date")

    path = "niveaux_nappes/chroniques"
    params: dict[str, str | int] = {
        "bss_id": station.value,
        "size": _PAGE_SIZE,
        "sort": "asc",
    }
    if start is not None:
        params["date_debut_mesure"] = start.isoformat()

    if end is not None:
        params["date_fin_mesure"] = end.isoformat()

    return list(_iter_pages_data(client, path, params, HubeauMeasurementPage))


def to_station(hubeau_station: HubeauStation) -> Station:
    return Station(
        bss_id=BssId.parse(hubeau_station.bss_id),
        bss_code=hubeau_station.bss_code,
        first_measured_on=hubeau_station.first_measured_on,
        last_measured_on=hubeau_station.last_measured_on,
        municipality_code=hubeau_station.municipality_code,
        municipality_name=hubeau_station.municipality_name,
        longitude=hubeau_station.longitude,
        latitude=hubeau_station.latitude,
        measurement_count=hubeau_station.measurement_count,
        ground_elevation=hubeau_station.ground_elevation,
        department_code=DepartmentCode.parse(hubeau_station.department_code),
        aquifer_codes=None
        if hubeau_station.aquifer_codes is None
        else tuple(hubeau_station.aquifer_codes),
    )


def to_measurement(hubeau_measurement: HubeauMeasurement) -> Measurement:
    return Measurement(
        bss_code=hubeau_measurement.bss_code,
        bss_id=BssId.parse(hubeau_measurement.bss_id),
        measured_on=hubeau_measurement.measured_on,
        groundwater_level=hubeau_measurement.groundwater_level,
        depth_to_water=hubeau_measurement.depth_to_water,
        validation_status=_from_label(
            hubeau_measurement.validation_status,
            _VALIDATION_STATUS_BY_LABEL,
            field="validation_status",
        ),
        quality=_from_label(
            hubeau_measurement.quality, _MEASUREMENT_QUALITY_BY_LABEL, field="quality"
        ),
    )


def _from_label[T](value: str, mapping: Mapping[str, T], *, field: str) -> T:
    try:
        return mapping[value]
    except KeyError as exc:
        raise UnknownHubeauLabel(
            f"Unknown label {value!r} provided for property {field!r}"
        ) from exc
