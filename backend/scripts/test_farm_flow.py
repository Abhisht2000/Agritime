from __future__ import annotations

import os
from pathlib import Path

import httpx
from dotenv import load_dotenv
from supabase import create_client


ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_PUBLISHABLE_KEY = os.environ["SUPABASE_PUBLISHABLE_KEY"]
SUPABASE_SERVICE_ROLE_KEY = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
API_BASE_URL = os.environ.get("API_BASE_URL", "http://127.0.0.1:8000")

TEST_EMAIL = os.environ.get("TEST_FARMER_EMAIL", "farmer.demo@agritime.local")
TEST_PASSWORD = os.environ.get("TEST_FARMER_PASSWORD", "ChangeMe12345!")


def get_access_token() -> str:
    admin_client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
    client = create_client(SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY)

    try:
        admin_client.auth.admin.create_user(
            {
                "email": TEST_EMAIL,
                "password": TEST_PASSWORD,
                "email_confirm": True,
                "user_metadata": {
                    "full_name": "Demo Farmer",
                    "role": "farmer",
                },
            }
        )
    except Exception:
        pass

    session = client.auth.sign_in_with_password(
        {
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD,
        }
    )

    if not session.session:
        raise RuntimeError("Could not create a Supabase session for the test farmer.")

    return session.session.access_token


def create_demo_farm(access_token: str) -> dict:
    payload = {
        "name": "Demo Wheat Farm",
        "crop": "Wheat",
        "sowing_date": "2026-11-10",
        "area_hectares": 2.5,
        "geometry": {
            "type": "Polygon",
            "coordinates": [
                [
                    [77.1000, 28.7000],
                    [77.1010, 28.7000],
                    [77.1010, 28.7010],
                    [77.1000, 28.7010],
                    [77.1000, 28.7000],
                ]
            ],
        },
    }

    response = httpx.post(
        f"{API_BASE_URL}/farms",
        headers={"Authorization": f"Bearer {access_token}"},
        json=payload,
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def list_farms(access_token: str) -> list[dict]:
    response = httpx.get(
        f"{API_BASE_URL}/farms",
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def get_farm(access_token: str, farm_id: str) -> dict:
    response = httpx.get(
        f"{API_BASE_URL}/farms/{farm_id}",
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def get_health_snapshot(access_token: str, farm_id: str) -> dict:
    response = httpx.get(
        f"{API_BASE_URL}/farms/{farm_id}/health",
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def refresh_health_snapshot(access_token: str, farm_id: str) -> dict:
    response = httpx.post(
        f"{API_BASE_URL}/farms/{farm_id}/health/refresh",
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def list_health_history(access_token: str, farm_id: str) -> list[dict]:
    response = httpx.get(
        f"{API_BASE_URL}/farms/{farm_id}/health/history",
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def list_recommendations(access_token: str, farm_id: str) -> list[dict]:
    response = httpx.get(
        f"{API_BASE_URL}/farms/{farm_id}/recommendations",
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def list_processing_jobs(access_token: str, farm_id: str) -> list[dict]:
    response = httpx.get(
        f"{API_BASE_URL}/farms/{farm_id}/jobs",
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def sync_weather(access_token: str, farm_id: str) -> dict:
    response = httpx.post(
        f"{API_BASE_URL}/farms/{farm_id}/sync-weather",
        headers={"Authorization": f"Bearer {access_token}"},
        json={
            "start_date": "2024-01-01",
            "end_date": "2024-01-07",
        },
        timeout=60,
    )
    response.raise_for_status()
    return response.json()


def main() -> None:
    token = get_access_token()
    farm = create_demo_farm(token)
    farms = list_farms(token)
    farm_detail = get_farm(token, farm["id"])
    weather = sync_weather(token, farm["id"])
    health = get_health_snapshot(token, farm["id"])
    persisted_health = refresh_health_snapshot(token, farm["id"])
    health_history = list_health_history(token, farm["id"])
    recommendations = list_recommendations(token, farm["id"])
    processing_jobs = list_processing_jobs(token, farm["id"])

    print("Farm created:")
    print(farm)
    print()
    print("Farm list:")
    print(farms)
    print()
    print("Farm detail:")
    print(farm_detail)
    print()
    print("Weather synced:")
    print(weather)
    print()
    print("Health snapshot:")
    print(health)
    print()
    print("Persisted health snapshot:")
    print(persisted_health)
    print()
    print("Health history:")
    print(health_history)
    print()
    print("Recommendations:")
    print(recommendations)
    print()
    print("Processing jobs:")
    print(processing_jobs)


if __name__ == "__main__":
    main()
