create or replace function public.get_farm_centroid_for_owner(
  p_farm_id uuid,
  p_owner_id uuid
)
returns table (
  id uuid,
  name text,
  longitude double precision,
  latitude double precision
)
language sql
security definer
set search_path = public
as $$
  select
    farms.id,
    farms.name,
    st_x(farms.centroid)::double precision as longitude,
    st_y(farms.centroid)::double precision as latitude
  from public.farms
  where farms.id = p_farm_id
    and farms.owner_id = p_owner_id;
$$;

create or replace function public.user_owns_farm(
  p_farm_id uuid,
  p_owner_id uuid
)
returns boolean
language sql
security definer
set search_path = public
as $$
  select exists (
    select 1
    from public.farms
    where farms.id = p_farm_id
      and farms.owner_id = p_owner_id
  );
$$;

create or replace function public.list_farms_for_owner(
  p_owner_id uuid
)
returns table (
  id uuid,
  name text,
  area_hectares numeric,
  crop text,
  sowing_date date,
  boundary_geojson jsonb
)
language sql
security definer
set search_path = public
as $$
  select
    farms.id,
    farms.name,
    farms.area_hectares,
    crop_seasons.crop,
    crop_seasons.sowing_date,
    st_asgeojson(farms.boundary)::jsonb as boundary_geojson
  from public.farms
  left join lateral (
    select crop_seasons.crop, crop_seasons.sowing_date
    from public.crop_seasons
    where crop_seasons.farm_id = farms.id
      and crop_seasons.status = 'active'
    order by crop_seasons.created_at desc
    limit 1
  ) crop_seasons on true
  where farms.owner_id = p_owner_id
  order by farms.created_at desc;
$$;

create or replace function public.get_farm_for_owner(
  p_farm_id uuid,
  p_owner_id uuid
)
returns table (
  id uuid,
  name text,
  area_hectares numeric,
  crop text,
  sowing_date date,
  boundary_geojson jsonb
)
language sql
security definer
set search_path = public
as $$
  select
    farms.id,
    farms.name,
    farms.area_hectares,
    crop_seasons.crop,
    crop_seasons.sowing_date,
    st_asgeojson(farms.boundary)::jsonb as boundary_geojson
  from public.farms
  left join lateral (
    select crop_seasons.crop, crop_seasons.sowing_date
    from public.crop_seasons
    where crop_seasons.farm_id = farms.id
      and crop_seasons.status = 'active'
    order by crop_seasons.created_at desc
    limit 1
  ) crop_seasons on true
  where farms.id = p_farm_id
    and farms.owner_id = p_owner_id;
$$;
