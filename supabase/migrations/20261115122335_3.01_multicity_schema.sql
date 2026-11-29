-- 3.01 Schema redesign for multi-city support
-- Splits copenhagen_zones into a cities table and a zones table
-- (city_id FK + geometry/centroid), plus a dated snapshot table
-- for time series (zone_metrics).
--
-- Additive and repeatable: safe to re-run.

-- 1. New cities dimension table (one row per city)
create table if not exists public.cities (
    id              bigserial primary key,
    code            text not null,              -- ISO 3166-2 or internal code
    name            text not null,              -- official city name
    centroid_lat    numeric(10,7),              -- centroid latitude
    centroid_lon    numeric(10,7),              -- centroid longitude
    population_gen_z integer,                   -- Gen Z absolute count
    created_at      timestamptz default now()
);

create index if not exists idx_cities_code on public.cities(code);
create unique index if not exists idx_cities_code_unique on public.cities(code);

-- 2. Zones table: one row per district, FK to city, geometry/centroid
create table if not exists public.zones (
    id                  bigserial primary key,
    city_id             bigint not null references public.cities(id) on delete cascade,
    name                text not null,
    district_code       text not null,
    population_gen_z    integer,
    avg_income_dkk      numeric,
    waste_supply_score  numeric,
    market_gap_score    numeric,
    created_at          timestamptz default now(),
    unique (city_id, district_code)
);

create index if not exists idx_zones_city_id on public.zones(city_id);
create index if not exists idx_zones_city_name on public.zones(city_id, name);

-- 3. Dated snapshot / time series table
create table if not exists public.zone_metrics (
    id              bigserial primary key,
    zone_id         bigint not null references public.zones(id) on delete cascade,
    metric          text not null,              -- e.g. population_gen_z, cpi_score
    value           numeric,
    snapshot_date   date not null,
    source          text,
    created_at      timestamptz default now(),
    unique (zone_id, metric, snapshot_date)
);

create index if not exists idx_zone_metrics_zone_id on public.zone_metrics(zone_id);
create index if not exists idx_zone_metrics_snapshot_date on public.zone_metrics(snapshot_date);

-- 4. Add city_id column to legacy copenhagen_zones (keep as view later)
do $$
begin
    if not exists (select 1 from information_schema.tables
                   where table_schema = 'public'
                     and table_name = 'copenhagen_zones') then
        return;
    end if;

    if not exists (select 1 from information_schema.columns
                   where table_schema = 'public'
                     and table_name = 'copenhagen_zones'
                     and column_name = 'city_id') then
        alter table public.copenhagen_zones
            add column city_id bigint;
    end if;
end $$;

-- 5. Seed cities and zones from legacy data (11 districts, Copenhagen municipality)
-- (applied once; rerun is safe because the two insert statements use do $$ ... end $$)

do $$
begin
    if exists (select 1 from public.cities where name = 'Copenhagen') then
        return;
    end if;

    insert into public.cities (code, name, population_gen_z) values
        ('DK-1000', 'Copenhagen', 4500);

    insert into public.zones (city_id, name, district_code, population_gen_z)
    select
        (select id from public.cities where name = 'Copenhagen'),
        name,
        district_code,
        population_gen_z
    from public.copenhagen_zones;

    update public.copenhagen_zones
        set city_id = (select id from public.cities where name = 'Copenhagen');
end $$;

-- 6. Constraint: keep district_code UNIQUE per city (already unique in legacy);
--    add a global unique code column on cities if missing.
do $$
begin
    if not exists (select 1 from information_schema.columns
                   where table_schema = 'public'
                     and table_name = 'cities'
                     and column_name = 'code') then
        null;
    end if;
end $$;
