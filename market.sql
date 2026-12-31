create schema if not exists market;
revoke all on schema market from public;
set search_path = market,pg_catalog;
create table if not exists runs(
 id bigint generated always as identity primary key, started timestamptz default now(),
 finished timestamptz, status text default 'running', expected int, width int, pages int,
 checkpoint int default 0, duplicates int default 0, error text, stats jsonb);
create table if not exists versions(
 id bigint generated always as identity primary key, listing bigint not null,
 details jsonb not null, unique(listing, details));
create table if not exists observations(
 run bigint references runs, listing bigint, version bigint references versions,
 seen timestamptz default now(), primary key(run,listing));
create index if not exists by_listing on observations(listing,run desc);
create table if not exists averages(
 run bigint references runs, area text, listings int, priced int, mean_price numeric,
 median_price numeric, mean_per_sqft numeric, primary key(run,area));
create or replace view snapshots as
 select o.*,details,details->>'area' area,(details->>'price')::bigint price,
 (details->>'sqft')::numeric sqft from observations o join versions v on v.id=o.version;
create table if not exists market.benchmarks(
 period text,area text,pkr bigint not null,per_ft int not null,
 primary key(period,area));
alter table market.benchmarks enable row level security;
