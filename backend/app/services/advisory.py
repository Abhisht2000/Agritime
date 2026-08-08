from app.models.farm import FarmHealthSnapshot, WeatherObservation
from app.services.weather import summarize_weather


def _rainfall_status(total_rainfall_mm: float, days: int) -> str:
    if days == 0:
        return "No weather data"
    if total_rainfall_mm < 5:
        return "Dry"
    if total_rainfall_mm > 50:
        return "Wet"
    return "Normal"


def _stress_score(health_score: int) -> str:
    if health_score >= 75:
        return "Low"
    if health_score >= 50:
        return "Medium"
    return "High"


def build_health_snapshot(
    farm_id: str,
    observations: list[WeatherObservation] | None = None,
) -> FarmHealthSnapshot:
    observations = observations or []
    total_rainfall, average_max_temp = summarize_weather(observations)
    rainfall_status = _rainfall_status(total_rainfall, len(observations))

    health_score = 86
    disease_risk_percent = 10
    irrigation_required = "Within 5 days"
    recommendation = ["Continue routine crop monitoring."]
    confidence_score = 60

    if not observations:
        health_score = 70
        irrigation_required = "Sync recent weather data"
        recommendation = [
            "Sync weather observations before making irrigation decisions.",
            "Inspect crop condition manually until weather data is available.",
        ]
        confidence_score = 35
    elif rainfall_status == "Dry":
        health_score -= 18
        irrigation_required = "Within 24 hours"
        recommendation = [
            "Irrigate within 24 hours if soil moisture is low.",
            "Check for early moisture stress in younger wheat plants.",
        ]
    elif rainfall_status == "Wet":
        health_score -= 10
        disease_risk_percent += 18
        irrigation_required = "Not required now"
        recommendation = [
            "Avoid irrigation until the field drains.",
            "Scout for fungal symptoms after sustained wet conditions.",
        ]
    else:
        recommendation = [
            "Rainfall is in a normal range for the recent observation window.",
            "Plan the next irrigation based on field moisture checks.",
        ]

    if average_max_temp is not None and average_max_temp >= 34:
        health_score -= 12
        disease_risk_percent += 5
        recommendation.append("High temperatures may increase crop stress; monitor leaves closely.")

    health_score = max(0, min(100, health_score))
    disease_risk_percent = max(0, min(100, disease_risk_percent))

    return FarmHealthSnapshot(
        farm_id=farm_id,
        crop="Wheat",
        health_score=health_score,
        stress_score=_stress_score(health_score),
        rainfall_status=rainfall_status,
        irrigation_required=irrigation_required,
        disease_risk_percent=disease_risk_percent,
        yield_prediction_tons_per_hectare=5.2,
        recommendation=recommendation,
        confidence_score=confidence_score,
    )
