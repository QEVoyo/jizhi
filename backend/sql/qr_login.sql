-- 扫码登录（2026-12-11）
-- 电脑 / 网页创建二维码；手机 App 扫码并确认后，电脑轮询拿到登录凭证。
-- 幂等；在 Supabase SQL Editor 执行。

create table if not exists qr_login_sessions (
    id uuid primary key,
    qr_id text not null unique,
    poll_token_hash text not null,
    status text not null default 'pending',
    user_id uuid,
    device_name text not null default '',
    ip text not null default '',
    user_agent text not null default '',
    created_at timestamptz not null default now(),
    expires_at timestamptz not null,
    scanned_at timestamptz,
    approved_at timestamptz,
    consumed_at timestamptz
);

create index if not exists idx_qr_login_qr_id on qr_login_sessions (qr_id);
create index if not exists idx_qr_login_expires on qr_login_sessions (expires_at);

alter table qr_login_sessions enable row level security;

-- service_role 需要显式表权限；客户端不直连。
grant select, insert, update, delete
  on table public.qr_login_sessions to service_role;
revoke all on table public.qr_login_sessions from anon, authenticated;
