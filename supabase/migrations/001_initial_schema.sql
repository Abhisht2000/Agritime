create extension if not exists postgis;

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  full_name text,
  role text not null default 'farmer'
    check (role in ('farmer', 'agronomist', 'admin', 'government_user')),
  created_at timestamptz not null default now()
);

create table if not exists public.farms (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references public.profiles(id) on delete cascade,
  name text not null,
  area_hectares numeric not null check (area_hectares > 0),
  boundary geometry(Polygon, 4326) not null,
  centroid geometry(Point, 4326) generated always as (st_centroid(boundary)) stored,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists farms_boundary_gix on public.farms using gist (boundary);
create index if not exists farms_owner_idx on public.farms (owner_id);

create table if not exists public.crop_seasons (
  id uuid primary key default gen_random_uuid(),
  farm_id uuid not null references public.farms(id) on delete cascade,
  crop text not null,
  sowing_date date not null,
  expected_harvest_date date,
  status text not null default 'active'
    check (status in ('planned', 'active', 'harvested', 'cancelled')),
  created_at timestamptz not null default now()
);

create table if not exists public.vegetation_indices (
  id uuid primary key default gen_random_uuid(),
  farm_id uuid not null references public.farms(id) on delete cascade,
  captured_at date not null,
  source text not null default 'sentinel-2',
  ndvi numeric,
  ndwi numeric,
  evi numeric,
  savi numeric,
  cloud_cover_percent numeric,
  created_at timestamptz not null default now(),
  unique (farm_id, captured_at, source)
);

create table if not exists public.weather_observations (
  id uuid primary key default gen_random_uuid(),
  farm_id uuid not null references public.farms(id) on delete cascade,
  observed_at date not null,
  source text not null default 'nasa-power',
  rainfall_mm numeric,
  temperature_min_c numeric,
  temperature_max_c numeric,
  humidity_percent numeric,
  solar_radiation_mj numeric,
  created_at timestamptz not null default now(),
  unique (farm_id, observed_at, source)
);

create table if not exists public.health_snapshots (
  id uuid primary key default gen_random_uuid(),
  farm_id uuid not null references public.farms(id) on delete cascade,
  crop_season_id uuid references public.crop_seasons(id) on delete set null,
  calculated_at timestamptz not null default now(),
  health_score integer not null check (health_score between 0 and 100),
  stress_score text not null check (stress_score in ('Low', 'Medium', 'High')),
  rainfall_status text not null,
  irrigation_required text not null,
  disease_risk_percent integer not null check (disease_risk_percent between 0 and 100),
  yield_prediction_tons_per_hectare numeric,
  confidence_score integer not null check (confidence_score between 0 and 100)
);

create table if not exists public.recommendations (
  id uuid primary key default gen_random_uuid(),
  farm_id uuid not null references public.farms(id) on delete cascade,
  health_snapshot_id uuid references public.health_snapshots(id) on delete cascade,
  message text not null,
  priority text not null default 'normal' check (priority in ('low', 'normal', 'high')),
  created_at timestamptz not null default now(),
  acknowledged_at timestamptz
);

create table if not exists public.processing_jobs (
  id uuid primary key default gen_random_uuid(),
  farm_id uuid references public.farms(id) on delete cascade,
  job_type text not null,
  status text not null default 'queued'
    check (status in ('queued', 'running', 'completed', 'failed')),
  error_message text,
  started_at timestamptz,
  completed_at timestamptz,
  created_at timestamptz not null default now()
);

create or replace function public.create_farm_with_season(
  p_owner_id uuid,
  p_name text,
  p_area_hectares numeric,
  p_boundary_geojson jsonb,
  p_crop text,
  p_sowing_date date
)
returns table (
  id uuid,
  name text,
  area_hectares numeric
)
language plpgsql
security definer
set search_path = public
as $$
declare
  created_farm_id uuid;
begin
  insert into public.farms (owner_id, name, area_hectares, boundary)
  values (
    p_owner_id,
    p_name,
    p_area_hectares,
    st_setsrid(st_geomfromgeojson(p_boundary_geojson::text), 4326)
  )
  returning farms.id into created_farm_id;

  insert into public.crop_seasons (farm_id, crop, sowing_date)
  values (created_farm_id, p_crop, p_sowing_date);

  return query
  select farms.id, farms.name, farms.area_hectares
  from public.farms
  where farms.id = created_farm_id;
end;
$$;
