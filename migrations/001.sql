select pg_advisory_xact_lock(7351);
create table if not exists raw_events(
 id bigserial primary key, received timestamptz default now(), payload jsonb, reason text);
create table if not exists tickets(
 external_id text primary key, updated timestamptz, payload jsonb, account text,
 opened timestamptz, closed timestamptz);
create table if not exists runs(
 id bigserial primary key, started timestamptz default now(), finished timestamptz,
 since_ts timestamptz, watermark timestamptz, cursor text, landed int default 0,
 changed int default 0, rejected int default 0, failure text);
create table if not exists triage_runs(
 id bigserial primary key, external_id text references tickets on delete cascade,
 created timestamptz default now(), suggestion jsonb, ms float, usd float);
create table if not exists corrections(
 run_id bigint primary key references triage_runs on delete cascade, created timestamptz default now(),
 accepted boolean, label jsonb, sample jsonb, seconds float);
create table if not exists dead_letters(
 id bigserial primary key, created timestamptz default now(), source text, reason text);
