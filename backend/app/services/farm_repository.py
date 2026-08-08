from __future__ import annotations

from datetime import UTC, date, datetime

from fastapi import HTTPException, status

from app.core.supabase import get_supabase_admin
from app.models.farm import (
    FarmHealthSnapshot,
    FarmResponse,
    GeoJsonPolygon,
    ProcessingJobResponse,
    RecommendationAcknowledgeResponse,
    RecommendationResponse,
    SavedHealthSnapshot,
    WeatherObservation,
)


def get_farm_centroid_for_owner(farm_id: str, owner_id: str) -> tuple[float, float]:
    result = get_supabase_admin().rpc(
        "get_farm_centroid_for_owner",
        {
            "p_farm_id": farm_id,
            "p_owner_id": owner_id,
        },
    ).execute()

    if not result.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Farm not found.",
        )

    farm = result.data[0]
    return float(farm["latitude"]), float(farm["longitude"])


def ensure_farm_owner(farm_id: str, owner_id: str) -> None:
    result = get_supabase_admin().rpc(
        "user_owns_farm",
        {
            "p_farm_id": farm_id,
            "p_owner_id": owner_id,
        },
    ).execute()

    if result.data is not True:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Farm not found.",
        )


def list_farms_for_owner(owner_id: str) -> list[FarmResponse]:
    result = get_supabase_admin().rpc(
        "list_farms_for_owner",
        {"p_owner_id": owner_id},
    ).execute()

    return [_farm_response_from_row(row) for row in result.data]


def get_farm_for_owner(farm_id: str, owner_id: str) -> FarmResponse:
    result = get_supabase_admin().rpc(
        "get_farm_for_owner",
        {
            "p_farm_id": farm_id,
            "p_owner_id": owner_id,
        },
    ).execute()

    if not result.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Farm not found.",
        )

    return _farm_response_from_row(result.data[0])


def _farm_response_from_row(row: dict) -> FarmResponse:
    return FarmResponse(
        id=row["id"],
        name=row["name"],
        crop=row["crop"] or "Unknown",
        sowing_date=row["sowing_date"],
        area_hectares=float(row["area_hectares"]),
        geometry=GeoJsonPolygon.model_validate(row["boundary_geojson"]),
    )


def get_active_crop_season_id(farm_id: str) -> str | None:
    result = (
        get_supabase_admin()
        .table("crop_seasons")
        .select("id")
        .eq("farm_id", farm_id)
        .eq("status", "active")
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )

    if not result.data:
        return None

    return result.data[0]["id"]


def save_health_snapshot(snapshot: FarmHealthSnapshot) -> str:
    crop_season_id = get_active_crop_season_id(snapshot.farm_id)
    result = (
        get_supabase_admin()
        .table("health_snapshots")
        .insert(
            {
                "farm_id": snapshot.farm_id,
                "crop_season_id": crop_season_id,
                "health_score": snapshot.health_score,
                "stress_score": snapshot.stress_score,
                "rainfall_status": snapshot.rainfall_status,
                "irrigation_required": snapshot.irrigation_required,
                "disease_risk_percent": snapshot.disease_risk_percent,
                "yield_prediction_tons_per_hectare": (
                    snapshot.yield_prediction_tons_per_hectare
                ),
                "confidence_score": snapshot.confidence_score,
            }
        )
        .execute()
    )

    if not result.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Health snapshot could not be saved.",
        )

    health_snapshot_id = result.data[0]["id"]
    recommendation_rows = [
        {
            "farm_id": snapshot.farm_id,
            "health_snapshot_id": health_snapshot_id,
            "message": message,
            "priority": _recommendation_priority(snapshot, message),
        }
        for message in snapshot.recommendation
    ]

    if recommendation_rows:
        get_supabase_admin().table("recommendations").insert(recommendation_rows).execute()

    return health_snapshot_id


def _recommendation_priority(snapshot: FarmHealthSnapshot, message: str) -> str:
    urgent_terms = ("24 hours", "fungal", "stress")
    if snapshot.stress_score == "High" or any(term in message.lower() for term in urgent_terms):
        return "high"
    if snapshot.stress_score == "Medium":
        return "normal"
    return "low"


def list_health_snapshots(farm_id: str, limit: int = 20) -> list[SavedHealthSnapshot]:
    result = (
        get_supabase_admin()
        .table("health_snapshots")
        .select(
            "id, farm_id, calculated_at, health_score, stress_score, rainfall_status, "
            "irrigation_required, disease_risk_percent, "
            "yield_prediction_tons_per_hectare, confidence_score"
        )
        .eq("farm_id", farm_id)
        .order("calculated_at", desc=True)
        .limit(limit)
        .execute()
    )

    return [
        SavedHealthSnapshot(
            id=row["id"],
            farm_id=row["farm_id"],
            calculated_at=row["calculated_at"],
            health_score=row["health_score"],
            stress_score=row["stress_score"],
            rainfall_status=row["rainfall_status"],
            irrigation_required=row["irrigation_required"],
            disease_risk_percent=row["disease_risk_percent"],
            yield_prediction_tons_per_hectare=row["yield_prediction_tons_per_hectare"],
            confidence_score=row["confidence_score"],
        )
        for row in result.data
    ]


def list_recommendations(
    farm_id: str,
    include_acknowledged: bool = False,
    limit: int = 50,
) -> list[RecommendationResponse]:
    query = (
        get_supabase_admin()
        .table("recommendations")
        .select(
            "id, farm_id, health_snapshot_id, message, priority, "
            "created_at, acknowledged_at"
        )
        .eq("farm_id", farm_id)
        .order("created_at", desc=True)
        .limit(limit)
    )

    if not include_acknowledged:
        query = query.is_("acknowledged_at", "null")

    result = query.execute()
    return [
        RecommendationResponse(
            id=row["id"],
            farm_id=row["farm_id"],
            health_snapshot_id=row["health_snapshot_id"],
            message=row["message"],
            priority=row["priority"],
            created_at=row["created_at"],
            acknowledged_at=row["acknowledged_at"],
        )
        for row in result.data
    ]


def acknowledge_recommendation(
    farm_id: str,
    recommendation_id: str,
) -> RecommendationAcknowledgeResponse:
    result = (
        get_supabase_admin()
        .table("recommendations")
        .update({"acknowledged_at": datetime.now(UTC).isoformat()})
        .eq("id", recommendation_id)
        .eq("farm_id", farm_id)
        .execute()
    )

    if not result.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recommendation not found.",
        )

    row = result.data[0]
    return RecommendationAcknowledgeResponse(
        id=row["id"],
        acknowledged_at=row["acknowledged_at"],
    )


def create_processing_job(farm_id: str, job_type: str) -> str:
    now = datetime.now(UTC).isoformat()
    result = (
        get_supabase_admin()
        .table("processing_jobs")
        .insert(
            {
                "farm_id": farm_id,
                "job_type": job_type,
                "status": "running",
                "started_at": now,
            }
        )
        .execute()
    )

    if not result.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Processing job could not be created.",
        )

    return result.data[0]["id"]


def complete_processing_job(job_id: str) -> None:
    get_supabase_admin().table("processing_jobs").update(
        {
            "status": "completed",
            "completed_at": datetime.now(UTC).isoformat(),
        }
    ).eq("id", job_id).execute()


def fail_processing_job(job_id: str, error_message: str) -> None:
    get_supabase_admin().table("processing_jobs").update(
        {
            "status": "failed",
            "error_message": error_message[:500],
            "completed_at": datetime.now(UTC).isoformat(),
        }
    ).eq("id", job_id).execute()


def list_processing_jobs(farm_id: str, limit: int = 20) -> list[ProcessingJobResponse]:
    result = (
        get_supabase_admin()
        .table("processing_jobs")
        .select(
            "id, farm_id, job_type, status, error_message, "
            "started_at, completed_at, created_at"
        )
        .eq("farm_id", farm_id)
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
    )

    return [
        ProcessingJobResponse(
            id=row["id"],
            farm_id=row["farm_id"],
            job_type=row["job_type"],
            status=row["status"],
            error_message=row["error_message"],
            started_at=row["started_at"],
            completed_at=row["completed_at"],
            created_at=row["created_at"],
        )
        for row in result.data
    ]


def upsert_weather_observations(
    farm_id: str,
    observations: list[WeatherObservation],
) -> None:
    if not observations:
        return

    rows = [
        {
            "farm_id": farm_id,
            "observed_at": item.observed_at.isoformat(),
            "source": item.source,
            "rainfall_mm": item.rainfall_mm,
            "temperature_min_c": item.temperature_min_c,
            "temperature_max_c": item.temperature_max_c,
            "humidity_percent": item.humidity_percent,
            "solar_radiation_mj": item.solar_radiation_mj,
        }
        for item in observations
    ]

    get_supabase_admin().table("weather_observations").upsert(
        rows,
        on_conflict="farm_id,observed_at,source",
    ).execute()


def list_weather_observations(
    farm_id: str,
    start_date: date | None = None,
    end_date: date | None = None,
) -> list[WeatherObservation]:
    query = (
        get_supabase_admin()
        .table("weather_observations")
        .select(
            "observed_at, source, rainfall_mm, temperature_min_c, "
            "temperature_max_c, humidity_percent, solar_radiation_mj"
        )
        .eq("farm_id", farm_id)
        .order("observed_at")
    )

    if start_date:
        query = query.gte("observed_at", start_date.isoformat())
    if end_date:
        query = query.lte("observed_at", end_date.isoformat())

    result = query.execute()
    return [
        WeatherObservation(
            observed_at=row["observed_at"],
            source=row["source"],
            rainfall_mm=row["rainfall_mm"],
            temperature_min_c=row["temperature_min_c"],
            temperature_max_c=row["temperature_max_c"],
            humidity_percent=row["humidity_percent"],
            solar_radiation_mj=row["solar_radiation_mj"],
        )
        for row in result.data
    ]
