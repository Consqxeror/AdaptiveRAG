create table public.rag_workspace_items(id uuid primary key default gen_random_uuid(),owner uuid not null default auth.uid() references auth.users on delete cascade,kind text not null check(kind in ('documents','conversations')),meta jsonb not null check(octet_length(meta::text)<4096),payload jsonb not null check(octet_length(payload::text)<2000000),created timestamptz default now());
alter table public.rag_workspace_items enable row level security;
revoke all on public.rag_workspace_items from public,anon,authenticated;
grant select,insert,delete,update(payload,meta) on public.rag_workspace_items to authenticated;
create index rag_owner_kind on public.rag_workspace_items(owner,kind);
create policy own_items on public.rag_workspace_items for all to authenticated using(owner=(select auth.uid())) with check(owner=(select auth.uid()));