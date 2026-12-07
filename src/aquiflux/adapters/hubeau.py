from datetime import date

from pydantic import BaseModel, Field


class HubeauMeasurement(BaseModel):
    groundwater_level: float = Field(alias="niveau_nappe_eau")
    measured_on: date = Field(alias="date_mesure")


class HubeauPage(BaseModel):
    data: list[HubeauMeasurement]
