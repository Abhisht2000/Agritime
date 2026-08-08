# Agriculture Intelligence Platform

Production-shaped MVP for crop monitoring and farmer advisory using Supabase,
PostGIS, FastAPI, satellite indices, weather data, and ML-ready APIs.

## First Milestone

Build the first usable loop:

1. Farmer signs in with Supabase Auth.
2. Farmer creates a farm boundary.
3. Farmer adds crop season details, starting with wheat.
4. Backend stores farm geometry in PostGIS.
5. Backend returns a crop health snapshot and simple recommendation.
6. Later workers attach Sentinel-2 NDVI and weather observations.

## Stack

- App: Flutter later
- Auth: Supabase Auth
- Database: Supabase Postgres + PostGIS
- Backend API: Python FastAPI
- GIS processing: Rasterio, GeoPandas, GDAL later
- Weather: NASA POWER API first
- ML: rule-based first, joblib/XGBoost later

## Project Structure

```text
backend/
  app/
    main.py
    api/
    core/
    models/
    services/
supabase/
  migrations/
docs/
```

## Backend Quick Start

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Then open:

```text
http://127.0.0.1:8000/docs
```

Run the local end-to-end farm test:

```bash
cd backend
.venv/bin/python scripts/test_farm_flow.py
```

This creates a confirmed local demo farmer with Supabase Admin Auth, signs in
with the publishable key, creates one sample wheat farm through FastAPI, and
fetches the health snapshot.

Authenticated farm endpoints expect a Supabase access token:

```text
Authorization: Bearer <supabase-user-access-token>
```

## Supabase Setup

1. Create a Supabase project.
2. Enable the PostGIS extension.
3. Run SQL files from `supabase/migrations`.
4. Add your Supabase URL and service-role key to `backend/.env`.

Never expose the service-role key in Flutter or frontend code.

For local development, start with:

```text
SUPABASE_URL="https://gmvkhebzydaadkrtjzpa.supabase.co"
SUPABASE_PUBLISHABLE_KEY="your-publishable-key"
SUPABASE_SERVICE_ROLE_KEY="your-service-role-key"
SUPABASE_JWT_SECRET="your-jwt-secret"
```

The publishable key can be used by frontend/mobile clients. The service-role key
must only live on the backend server. This backend uses it for verified
server-side database writes after it validates the user's Supabase token.

Run migrations in order:

1. `001_initial_schema.sql`
2. `002_rls_policies.sql`
3. `003_profile_trigger.sql`
4. `004_farm_weather_helpers.sql`
