from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from aquiflux.domain.bss_id import BssId


class ValidationStatus(StrEnum):
    """wip"""

    RAW = "raw"
    CONTROLLED_LEVEL_1 = "controlled_level_1"
    CONTROLLED_LEVEL_2 = "controlled_level_2"
    INTERPRETED = "interpreted"


class MeasurementQuality(StrEnum):
    """wip"""

    CORRECT = "correct"
    INCORRECT = "incorrect"
    UNCERTAIN = "uncertain"
    NOT_ASSESSED = "not_assessed"
    NOT_ASSESSABLE = "not_assessable"


@dataclass(frozen=True)
class Measurement:
    """wip"""

    bss_code: str
    bss_id: BssId
    measured_on: date
    groundwater_level: float
    depth_to_water: float
    validation_status: ValidationStatus
    quality: MeasurementQuality
