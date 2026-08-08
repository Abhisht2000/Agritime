# Core Workflows

## Farmer Adds Farm

1. User authenticates with Supabase.
2. App sends farm name, crop, sowing date, and GeoJSON polygon to FastAPI.
3. FastAPI verifies the Supabase JWT.
4. FastAPI stores the polygon in PostGIS.
5. API creates an active crop season.
6. API returns the created farm.

## Crop Health Snapshot

1. App requests `/farms/{farm_id}/health`.
2. Backend loads the latest vegetation index, weather, and season data.
3. Backend calculates a temporary rule-based score.
4. Backend returns health score, stress level, irrigation window, disease risk,
   yield estimate placeholder, and recommendation.

## Future Data Processing

1. Scheduled worker finds farms due for update.
2. Worker fetches latest Sentinel-2 and weather data.
3. Worker validates, clips, and processes raster data.
4. Worker stores NDVI/NDWI statistics.
5. Worker generates recommendations and alerts.
