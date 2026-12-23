from dataclasses import dataclass
from datetime import date

from aquiflux.domain.bss_id import BssId
from aquiflux.domain.department_code import DepartmentCode


@dataclass(frozen=True)
class Station:
    """Data model for Hub'eau station."""

    bss_id: BssId
    bss_code: str
    first_measured_on: date | None
    last_measured_on: date | None
    municipality_code: str
    municipality_name: str
    longitude: float
    latitude: float
    aquifer_codes: tuple[str, ...] | None
    measurement_count: int
    department_code: DepartmentCode
    ground_elevation: float | None
