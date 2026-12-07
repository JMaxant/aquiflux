from pydantic import BaseModel, Field


class HubeauMeasurement(BaseModel):
    groundwater_level: float = Field(alias="niveau_nappe_eau")


class HubeauPage(BaseModel):
    data: list[HubeauMeasurement]
