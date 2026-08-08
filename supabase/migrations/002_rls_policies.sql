alter table public.profiles enable row level security;
alter table public.farms enable row level security;
alter table public.crop_seasons enable row level security;
alter table public.vegetation_indices enable row level security;
alter table public.weather_observations enable row level security;
alter table public.health_snapshots enable row level security;
alter table public.recommendations enable row level security;
alter table public.processing_jobs enable row level security;

create policy "Users can read own profile"
on public.profiles
for select
to authenticated
using (id = auth.uid());

create policy "Users can update own profile"
on public.profiles
for update
to authenticated
using (id = auth.uid())
with check (id = auth.uid());

create policy "Users can read own farms"
on public.farms
for select
to authenticated
using (owner_id = auth.uid());

create policy "Users can create own farms"
on public.farms
for insert
to authenticated
with check (owner_id = auth.uid());

create policy "Users can update own farms"
on public.farms
for update
to authenticated
using (owner_id = auth.uid())
with check (owner_id = auth.uid());

create policy "Users can delete own farms"
on public.farms
for delete
to authenticated
using (owner_id = auth.uid());

create policy "Users can read own crop seasons"
on public.crop_seasons
for select
to authenticated
using (
  exists (
    select 1
    from public.farms
    where farms.id = crop_seasons.farm_id
      and farms.owner_id = auth.uid()
  )
);

create policy "Users can create crop seasons for own farms"
on public.crop_seasons
for insert
to authenticated
with check (
  exists (
    select 1
    from public.farms
    where farms.id = crop_seasons.farm_id
      and farms.owner_id = auth.uid()
  )
);

create policy "Users can update crop seasons for own farms"
on public.crop_seasons
for update
to authenticated
using (
  exists (
    select 1
    from public.farms
    where farms.id = crop_seasons.farm_id
      and farms.owner_id = auth.uid()
  )
)
with check (
  exists (
    select 1
    from public.farms
    where farms.id = crop_seasons.farm_id
      and farms.owner_id = auth.uid()
  )
);

create policy "Users can delete crop seasons for own farms"
on public.crop_seasons
for delete
to authenticated
using (
  exists (
    select 1
    from public.farms
    where farms.id = crop_seasons.farm_id
      and farms.owner_id = auth.uid()
  )
);

create policy "Users can read own vegetation indices"
on public.vegetation_indices
for select
to authenticated
using (
  exists (
    select 1
    from public.farms
    where farms.id = vegetation_indices.farm_id
      and farms.owner_id = auth.uid()
  )
);

create policy "Users can read own weather observations"
on public.weather_observations
for select
to authenticated
using (
  exists (
    select 1
    from public.farms
    where farms.id = weather_observations.farm_id
      and farms.owner_id = auth.uid()
  )
);

create policy "Users can read own health snapshots"
on public.health_snapshots
for select
to authenticated
using (
  exists (
    select 1
    from public.farms
    where farms.id = health_snapshots.farm_id
      and farms.owner_id = auth.uid()
  )
);

create policy "Users can read own recommendations"
on public.recommendations
for select
to authenticated
using (
  exists (
    select 1
    from public.farms
    where farms.id = recommendations.farm_id
      and farms.owner_id = auth.uid()
  )
);

create policy "Users can acknowledge own recommendations"
on public.recommendations
for update
to authenticated
using (
  exists (
    select 1
    from public.farms
    where farms.id = recommendations.farm_id
      and farms.owner_id = auth.uid()
  )
)
with check (
  exists (
    select 1
    from public.farms
    where farms.id = recommendations.farm_id
      and farms.owner_id = auth.uid()
  )
);

create policy "Users can read own processing jobs"
on public.processing_jobs
for select
to authenticated
using (
  exists (
    select 1
    from public.farms
    where farms.id = processing_jobs.farm_id
      and farms.owner_id = auth.uid()
  )
);
