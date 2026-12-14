-- v2.9: аударым алушысының нөмірі (тек SHA-256 хэші) және Telegram атауы
-- Нөмірдің өзі сақталмайды: клиент sha256("cq1:7XXXXXXXXXX") жібереді.
alter table public.threat_reports drop constraint if exists threat_reports_kind_check;
alter table public.threat_reports add constraint threat_reports_kind_check
  check (kind in ('domain','apk_sha256','apk_package','phone_sha256','tg_user'));
alter table public.threat_reports drop constraint if exists threat_reports_category_check;
alter table public.threat_reports add constraint threat_reports_category_check
  check (category in ('phishing','fake_bank','sms_stealer','credential_phishing','rat','spyware','overlay','crypto_scam','remote_access','transfer_scam','fake_receipt','other'));

create or replace function public.cq_norm(p_kind text, p_value text)
returns text language plpgsql immutable set search_path = '' as $$
declare v text := lower(btrim(coalesce(p_value, '')));
begin
  if p_kind = 'domain' then
    v := regexp_replace(v, '^https?://', '');
    v := split_part(split_part(split_part(v, '/', 1), '?', 1), '#', 1);
    v := regexp_replace(v, '^www\.', '');
    v := regexp_replace(v, ':\d+$', '');
    if v !~ '^[a-z0-9-]+(\.[a-z0-9-]+)+$' or char_length(v) > 200 then return null; end if;
  elsif p_kind in ('apk_sha256','phone_sha256') then
    if v !~ '^[a-f0-9]{64}$' then return null; end if;
  elsif p_kind = 'apk_package' then
    if v !~ '^[a-z0-9_]+(\.[a-z0-9_]+)+$' or char_length(v) > 200 then return null; end if;
  elsif p_kind = 'tg_user' then
    v := regexp_replace(v, '^@', '');
    if v !~ '^[a-z0-9_]{4,40}$' then return null; end if;
  else
    return null;
  end if;
  return v;
end $$;

create or replace function public.report_threat(
  p_kind text, p_value text, p_category text default 'phishing',
  p_score integer default 80, p_source text default 'auto', p_client text default ''
) returns json language plpgsql security definer set search_path = '' as $$
declare
  v   text := public.cq_norm(p_kind, p_value);
  c   text := coalesce(nullif(left(p_client, 64), ''), 'anon');
  cat text := case when p_category in ('phishing','fake_bank','sms_stealer','credential_phishing','rat','spyware','overlay','crypto_scam','remote_access','transfer_scam','fake_receipt','other')
                   then p_category else 'other' end;
  src text := case when p_source = 'user' then 'user' else 'auto' end;
begin
  if v is null then return json_build_object('ok', false, 'error', 'invalid'); end if;
  if p_score is null or p_score < 40 then return json_build_object('ok', false, 'error', 'low_score'); end if;
  if (select count(*) from public.threat_reports where client = c and created_at > now() - interval '1 minute') >= 30 then
    return json_build_object('ok', false, 'error', 'rate_limited');
  end if;
  if exists (select 1 from public.threat_reports where client = c and kind = p_kind and value = v and created_at > now() - interval '1 day') then
    return json_build_object('ok', true, 'duplicate', true);
  end if;
  insert into public.threat_reports (kind, value, category, score, source, client)
  values (p_kind, v, cat, least(greatest(p_score, 0), 100), src, c);
  return json_build_object('ok', true);
end $$;
