from __future__ import annotations

from datetime import date, datetime

import httpx
from fastapi import HTTPException, status

from app.models.farm import WeatherObservation


NASA_POWER_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
NASA_POWER_PARAMETERS = "PRECTOTCORR,T2M_MIN,T2M_MAX,RH2M,ALLSKY_SFC_SW_DWN"


def _format_nasa_date(value: date) -> str:
    return value.strftime("%Y%m%d")


def _parse_nasa_date(value: str) -> date:
    return datetime.strptime(value, "%Y%m%d").date()


def _clean_number(value: float | int | None) -> float | None:
    if value is None or value == -999:
        return None
    return float(value)


def summarize_weather(
    observations: list[WeatherObservation],
) -> tuple[float, float | None]:
    total_rainfall = round(
        sum(item.rainfall_mm or 0 for item in observations),
        2,
    )
    max_temperatures = [
        item.temperature_max_c
        for item in observations
        if item.temperature_max_c is not None
    ]

    average_max_temp = None
    if max_temperatures:
        average_max_temp = round(sum(max_temperatures) / len(max_temperatures), 2)

    return total_rainfall, average_max_temp


def fetch_nasa_power_daily_weather(
    latitude: float,
    longitude: float,
    start_date: date,
    end_date: date,
) -> list[WeatherObservation]:
    if end_date < start_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="end_date must be on or after start_date.",
        )

    params = {
        "parameters": NASA_POWER_PARAMETERS,
        "community": "AG",
        "longitude": longitude,
        "latitude": latitude,
        "start": _format_nasa_date(start_date),
        "end": _format_nasa_date(end_date),
        "format": "JSON",
    }

    try:
        response = httpx.get(NASA_POWER_URL, params=params, timeout=30)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="NASA POWER weather data could not be fetched.",
        ) from exc

    payload = response.json()
    parameter_data = payload.get("properties", {}).get("parameter", {})
    rainfall = parameter_data.get("PRECTOTCORR", {})
    temp_min = parameter_data.get("T2M_MIN", {})
    temp_max = parameter_data.get("T2M_MAX", {})
    humidity = parameter_data.get("RH2M", {})
    solar = parameter_data.get("ALLSKY_SFC_SW_DWN", {})

    observations: list[WeatherObservation] = []
    for raw_date in sorted(rainfall):
        observations.append(
            WeatherObservation(
                observed_at=_parse_nasa_date(raw_date),
                rainfall_mm=_clean_number(rainfall.get(raw_date)),
                temperature_min_c=_clean_number(temp_min.get(raw_date)),
                temperature_max_c=_clean_number(temp_max.get(raw_date)),
                humidity_percent=_clean_number(humidity.get(raw_date)),
                solar_radiation_mj=_clean_number(solar.get(raw_date)),
            )
        )

    return observations
