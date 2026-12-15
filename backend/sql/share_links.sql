-- 分享链接（2026-12-11）
-- 用户主动分享题目 / 漫画 / 视频 / 题集 / 课堂笔记摘要时创建。
-- 公开页只凭 token 读取，不暴露 user_id；token 可撤销、可过期。
-- 幂等；在 Supabase SQL Editor 执行。

create table if not exists share_links (
    id uuid primary key,
    token text not null unique,
    type text not null,
    target_id uuid not null,
    owner_id uuid not null,
    title text not null default '',
    expires_at timestamptz,
    revoked_at timestamptz,
    view_count integer not null default 0,
    created_at timestamptz not null default now()
);

create index if not exists idx_share_links_token on share_links (token);
create index if not exists idx_share_links_owner
    on share_links (owner_id, created_at desc);

alter table share_links enable row level security;

-- service_role 需要显式表权限（RLS 绕过不等于有表权限）。
grant select, insert, update, delete on table public.share_links to service_role;
revoke all on table public.share_links from anon, authenticated;

-- 只允许 service_role 访问；不开 anon / authenticated 策略。
-- 公开读由后端 GET /share/{token} 代理，客户端不直连这张表。
