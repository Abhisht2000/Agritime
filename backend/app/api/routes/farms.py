from fastapi import APIRouter, Depends, HTTPException, status

from app.api.auth import AuthUser, get_current_user
from app.core.supabase import get_supabase_admin
from app.models.farm import (
    FarmCreate,
    FarmResponse,
    FarmHealthSnapshot,
    ProcessingJobResponse,
    RecommendationAcknowledgeResponse,
    RecommendationResponse,
    SavedHealthSnapshot,
    WeatherSyncRequest,
    WeatherSyncResponse,
    WeatherSummaryResponse,
)
from app.services.advisory import build_health_snapshot
from app.services.farm_repository import (
    acknowledge_recommendation,
    complete_processing_job,
    create_processing_job,
    ensure_farm_owner,
    fail_processing_job,
    get_farm_centroid_for_owner,
    get_farm_for_owner,
    list_farms_for_owner,
    list_health_snapshots,
    list_processing_jobs,
    list_recommendations,
    list_weather_observations,
    save_health_snapshot,
    upsert_weather_observations,
)
from app.services.weather import fetch_nasa_power_daily_weather, summarize_weather


router = APIRouter()


@router.get("", response_model=list[FarmResponse])
def list_farms(
    current_user: AuthUser = Depends(get_current_user),
) -> list[FarmResponse]:
    return list_farms_for_owner(owner_id=current_user.id)


@router.post("", response_model=FarmResponse, status_code=status.HTTP_201_CREATED)
def create_farm(
    payload: FarmCreate,
    current_user: AuthUser = Depends(get_current_user),
) -> FarmResponse:
    if payload.geometry.type != "Polygon":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only Polygon farm boundaries are supported for the MVP.",
        )

    result = get_supabase_admin().rpc(
        "create_farm_with_season",
        {
            "p_owner_id": current_user.id,
            "p_name": payload.name,
            "p_area_hectares": payload.area_hectares,
            "p_boundary_geojson": payload.geometry.model_dump(),
            "p_crop": payload.crop,
            "p_sowing_date": payload.sowing_date.isoformat(),
        },
    ).execute()

    if not result.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Farm could not be created.",
        )

    farm = result.data[0]
    return FarmResponse(
        id=farm["id"],
        name=farm["name"],
        crop=payload.crop,
        sowing_date=payload.sowing_date,
        area_hectares=float(farm["area_hectares"]),
        geometry=payload.geometry,
    )


@router.get("/{farm_id}", response_model=FarmResponse)
def get_farm(
    farm_id: str,
    current_user: AuthUser = Depends(get_current_user),
) -> FarmResponse:
    return get_farm_for_owner(farm_id=farm_id, owner_id=current_user.id)


@router.get("/{farm_id}/health", response_model=FarmHealthSnapshot)
def get_farm_health(
    farm_id: str,
    current_user: AuthUser = Depends(get_current_user),
) -> FarmHealthSnapshot:
    if not farm_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farm not found.")

    ensure_farm_owner(farm_id=farm_id, owner_id=current_user.id)
    observations = list_weather_observations(farm_id=farm_id)
    return build_health_snapshot(farm_id=farm_id, observations=observations)


@router.post("/{farm_id}/health/refresh", response_model=FarmHealthSnapshot)
def refresh_farm_health(
    farm_id: str,
    current_user: AuthUser = Depends(get_current_user),
) -> FarmHealthSnapshot:
    if not farm_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farm not found.")

    ensure_farm_owner(farm_id=farm_id, owner_id=current_user.id)
    observations = list_weather_observations(farm_id=farm_id)
    snapshot = build_health_snapshot(farm_id=farm_id, observations=observations)
    snapshot.health_snapshot_id = save_health_snapshot(snapshot)
    return snapshot


@router.get("/{farm_id}/health/history", response_model=list[SavedHealthSnapshot])
def get_farm_health_history(
    farm_id: str,
    current_user: AuthUser = Depends(get_current_user),
) -> list[SavedHealthSnapshot]:
    ensure_farm_owner(farm_id=farm_id, owner_id=current_user.id)
    return list_health_snapshots(farm_id=farm_id)


@router.get("/{farm_id}/recommendations", response_model=list[RecommendationResponse])
def get_farm_recommendations(
    farm_id: str,
    include_acknowledged: bool = False,
    current_user: AuthUser = Depends(get_current_user),
) -> list[RecommendationResponse]:
    ensure_farm_owner(farm_id=farm_id, owner_id=current_user.id)
    return list_recommendations(
        farm_id=farm_id,
        include_acknowledged=include_acknowledged,
    )


@router.post(
    "/{farm_id}/recommendations/{recommendation_id}/acknowledge",
    response_model=RecommendationAcknowledgeResponse,
)
def acknowledge_farm_recommendation(
    farm_id: str,
    recommendation_id: str,
    current_user: AuthUser = Depends(get_current_user),
) -> RecommendationAcknowledgeResponse:
    ensure_farm_owner(farm_id=farm_id, owner_id=current_user.id)
    return acknowledge_recommendation(
        farm_id=farm_id,
        recommendation_id=recommendation_id,
    )


@router.get("/{farm_id}/jobs", response_model=list[ProcessingJobResponse])
def get_farm_processing_jobs(
    farm_id: str,
    current_user: AuthUser = Depends(get_current_user),
) -> list[ProcessingJobResponse]:
    ensure_farm_owner(farm_id=farm_id, owner_id=current_user.id)
    return list_processing_jobs(farm_id=farm_id)


@router.post("/{farm_id}/sync-weather", response_model=WeatherSyncResponse)
def sync_farm_weather(
    farm_id: str,
    payload: WeatherSyncRequest,
    current_user: AuthUser = Depends(get_current_user),
) -> WeatherSyncResponse:
    latitude, longitude = get_farm_centroid_for_owner(
        farm_id=farm_id,
        owner_id=current_user.id,
    )
    job_id = create_processing_job(farm_id=farm_id, job_type="weather_sync")

    try:
        observations = fetch_nasa_power_daily_weather(
            latitude=latitude,
            longitude=longitude,
            start_date=payload.start_date,
            end_date=payload.end_date,
        )
        upsert_weather_observations(farm_id=farm_id, observations=observations)
        complete_processing_job(job_id)
    except Exception as exc:
        fail_processing_job(job_id=job_id, error_message=str(exc))
        raise

    total_rainfall, average_max_temp = summarize_weather(observations)
    return WeatherSyncResponse(
        farm_id=farm_id,
        source="nasa-power",
        start_date=payload.start_date,
        end_date=payload.end_date,
        observations_synced=len(observations),
        total_rainfall_mm=total_rainfall,
        average_temperature_max_c=average_max_temp,
    )


@router.get("/{farm_id}/weather", response_model=WeatherSummaryResponse)
def get_farm_weather(
    farm_id: str,
    current_user: AuthUser = Depends(get_current_user),
) -> WeatherSummaryResponse:
    ensure_farm_owner(farm_id=farm_id, owner_id=current_user.id)
    observations = list_weather_observations(farm_id=farm_id)
    total_rainfall, average_max_temp = summarize_weather(observations)

    return WeatherSummaryResponse(
        farm_id=farm_id,
        observations=observations,
        total_rainfall_mm=total_rainfall,
        average_temperature_max_c=average_max_temp,
    )
