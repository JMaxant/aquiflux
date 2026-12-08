from datetime import date

from pydantic import BaseModel, Field


class HubeauMeasurement(BaseModel):
    bss_code: str = Field(alias="code_bss")
    measured_on: date = Field(alias="date_mesure")
    groundwater_level: float = Field(alias="niveau_nappe_eau")
    depth_to_water: float = Field(alias="profondeur_nappe")
    validation_status: str = Field(alias="statut")
    quality: str = Field(alias="qualification")


class HubeauPage[T: BaseModel](BaseModel):
    data: list[T]


HubeauMeasurementPage = HubeauPage[HubeauMeasurement]
