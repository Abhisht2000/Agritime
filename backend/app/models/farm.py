from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class GeoJsonPolygon(BaseModel):
    type: Literal["Polygon"]
    coordinates: list[list[list[float]]]


class FarmCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    crop: str = Field(default="Wheat", min_length=2, max_length=80)
    sowing_date: date
    area_hectares: float = Field(gt=0)
    geometry: GeoJsonPolygon


class FarmResponse(FarmCreate):
    id: str


class FarmHealthSnapshot(BaseModel):
    health_snapshot_id: str | None = None
    farm_id: str
    crop: str
    health_score: int
    stress_score: Literal["Low", "Medium", "High"]
    rainfall_status: str
    irrigation_required: str
    disease_risk_percent: int
    yield_prediction_tons_per_hectare: float
    recommendation: list[str]
    confidence_score: int


class SavedHealthSnapshot(BaseModel):
    id: str
    farm_id: str
    calculated_at: datetime
    health_score: int
    stress_score: Literal["Low", "Medium", "High"]
    rainfall_status: str
    irrigation_required: str
    disease_risk_percent: int
    yield_prediction_tons_per_hectare: float | None = None
    confidence_score: int


class RecommendationResponse(BaseModel):
    id: str
    farm_id: str
    health_snapshot_id: str | None = None
    message: str
    priority: Literal["low", "normal", "high"]
    created_at: datetime
    acknowledged_at: datetime | None = None


class RecommendationAcknowledgeResponse(BaseModel):
    id: str
    acknowledged_at: datetime


class ProcessingJobResponse(BaseModel):
    id: str
    farm_id: str | None = None
    job_type: str
    status: Literal["queued", "running", "completed", "failed"]
    error_message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime


class WeatherSyncRequest(BaseModel):
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def validate_date_range(self) -> "WeatherSyncRequest":
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date.")
        return self


class WeatherObservation(BaseModel):
    observed_at: date
    source: str = "nasa-power"
    rainfall_mm: float | None = None
    temperature_min_c: float | None = None
    temperature_max_c: float | None = None
    humidity_percent: float | None = None
    solar_radiation_mj: float | None = None


class WeatherSyncResponse(BaseModel):
    farm_id: str
    source: str
    start_date: date
    end_date: date
    observations_synced: int
    total_rainfall_mm: float
    average_temperature_max_c: float | None = None


class WeatherSummaryResponse(BaseModel):
    farm_id: str
    observations: list[WeatherObservation]
    total_rainfall_mm: float
    average_temperature_max_c: float | None = None
