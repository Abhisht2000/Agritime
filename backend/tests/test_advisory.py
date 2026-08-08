from datetime import date
from unittest import TestCase

from pydantic import ValidationError

from app.models.farm import FarmResponse, WeatherObservation
from app.models.farm import WeatherSyncRequest
from app.services.advisory import build_health_snapshot


class AdvisoryRulesTest(TestCase):
    def test_no_weather_data_requests_sync(self) -> None:
        snapshot = build_health_snapshot("farm-1")

        self.assertEqual(snapshot.rainfall_status, "No weather data")
        self.assertEqual(snapshot.irrigation_required, "Sync recent weather data")
        self.assertEqual(snapshot.stress_score, "Medium")
        self.assertLess(snapshot.confidence_score, 50)

    def test_dry_weather_requires_irrigation(self) -> None:
        snapshot = build_health_snapshot(
            "farm-1",
            [
                WeatherObservation(
                    observed_at=date(2024, 1, 1),
                    rainfall_mm=0,
                    temperature_max_c=24,
                )
            ],
        )

        self.assertEqual(snapshot.rainfall_status, "Dry")
        self.assertEqual(snapshot.irrigation_required, "Within 24 hours")
        self.assertEqual(snapshot.stress_score, "Medium")

    def test_wet_weather_increases_disease_risk(self) -> None:
        snapshot = build_health_snapshot(
            "farm-1",
            [
                WeatherObservation(
                    observed_at=date(2024, 1, 1),
                    rainfall_mm=60,
                    temperature_max_c=24,
                )
            ],
        )

        self.assertEqual(snapshot.rainfall_status, "Wet")
        self.assertEqual(snapshot.irrigation_required, "Not required now")
        self.assertGreater(snapshot.disease_risk_percent, 20)

    def test_hot_weather_reduces_health_score(self) -> None:
        snapshot = build_health_snapshot(
            "farm-1",
            [
                WeatherObservation(
                    observed_at=date(2024, 1, 1),
                    rainfall_mm=10,
                    temperature_max_c=36,
                )
            ],
        )

        self.assertEqual(snapshot.rainfall_status, "Normal")
        self.assertEqual(snapshot.stress_score, "Medium")
        self.assertGreater(snapshot.disease_risk_percent, 10)


class WeatherSyncRequestTest(TestCase):
    def test_rejects_end_date_before_start_date(self) -> None:
        with self.assertRaises(ValidationError):
            WeatherSyncRequest(
                start_date=date(2024, 1, 7),
                end_date=date(2024, 1, 1),
            )


class FarmResponseTest(TestCase):
    def test_accepts_geojson_polygon_response(self) -> None:
        farm = FarmResponse(
            id="farm-1",
            name="Demo Wheat Farm",
            crop="Wheat",
            sowing_date=date(2024, 1, 1),
            area_hectares=2.5,
            geometry={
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
        )

        self.assertEqual(farm.geometry.type, "Polygon")
        self.assertEqual(farm.crop, "Wheat")
