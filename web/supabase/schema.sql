-- Consent Quest research database (Supabase / Postgres).
-- Paste this whole file into Supabase > SQL Editor > New query > Run. Safe to run again.
--
-- What the game (anon key) can do:   INSERT rows, and call delete_my_data() with its own secret.
-- What the game can NOT do:           read, change or delete anyone's rows.
-- Reading and exporting needs the service_role key (tools/export_supabase.py), which never goes in the game.

create table if not exists subjects (
  subject_id      text primary key check (subject_id ~ '^u_[0-9a-f]{8}$'),
  secret_hash     text not null check (length(secret_hash) = 64),   -- sha256 of a secret only the player's browser knows
  consent_version text not null,
  created_at      timestamptz not null default now()
);

-- One row per contract document. `doc` is the document exactly as the game wrote it
-- (the same JSON as one line of observations.jsonl / the profile.json file).
create table if not exists observations (
  id           text primary key,
  subject_id   text not null references subjects(subject_id) on delete cascade,
  session_id   text not null,
  created_at   timestamptz not null,
  game_version text,
  doc          jsonb not null,
  received_at  timestamptz not null default now(),
  check (doc->>'kind' = 'observation' and doc->>'id' = id and doc->>'subject_id' = subject_id),
  check (pg_column_size(doc) < 20000)
);
create index if not exists observations_session on observations(session_id);

create table if not exists profiles (
  id           text primary key,
  subject_id   text not null references subjects(subject_id) on delete cascade,
  session_id   text,
  created_at   timestamptz not null,
  game_version text,
  doc          jsonb not null,
  received_at  timestamptz not null default now(),
  check (doc->>'kind' = 'profile' and doc->>'id' = id and doc->>'subject_id' = subject_id),
  check (pg_column_size(doc) < 60000)
);

-- Things outside the contract: chapter completions and how the player handled the opening banner.
create table if not exists events (
  id           text primary key,
  subject_id   text not null references subjects(subject_id) on delete cascade,
  kind         text not null check (kind in ('education_complete', 'consent_banner')),
  created_at   timestamptz not null,
  game_version text,
  data         jsonb not null,
  received_at  timestamptz not null default now(),
  check (pg_column_size(data) < 20000)
);

alter table subjects     enable row level security;
alter table observations enable row level security;
alter table profiles     enable row level security;
alter table events       enable row level security;

-- Insert-only access for the public (anon) key. There are no select/update/delete policies,
-- so with RLS on, the anon key cannot read or change anything.
drop policy if exists "game inserts" on subjects;
drop policy if exists "game inserts" on observations;
drop policy if exists "game inserts" on profiles;
drop policy if exists "game inserts" on events;
create policy "game inserts" on subjects     for insert to anon with check (true);
create policy "game inserts" on observations for insert to anon with check (true);
create policy "game inserts" on profiles     for insert to anon with check (true);
create policy "game inserts" on events       for insert to anon with check (true);

grant insert on subjects, observations, profiles, events to anon;

-- Lets a player withdraw: deletes their subject row (and, by cascade, everything they sent)
-- if they present the secret their browser generated. Returns true when something was deleted.
create or replace function delete_my_data(p_subject_id text, p_secret text)
returns boolean
language plpgsql
security definer
set search_path = public
as $$
begin
  delete from subjects
   where subject_id = p_subject_id
     and secret_hash = encode(sha256(convert_to(p_secret, 'UTF8')), 'hex');
  return found;
end;
$$;
revoke all on function delete_my_data(text, text) from public;
grant execute on function delete_my_data(text, text) to anon;
