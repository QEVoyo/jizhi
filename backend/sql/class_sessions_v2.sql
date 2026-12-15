-- 随堂记录会话 v2（2026-12-08）
--
-- 目标：让课堂会话支持「草稿 / 版本 / 来源设备 / 纠错 / 术语」，
-- 并保存版本快照，供移动端与 Web 端续接、回滚。
--
-- 执行方式：Supabase SQL Editor 整段执行；幂等，可重复执行。
-- 注意：v2 之前保存的旧会话没有 course/status/version 等字段，
--       默认值会补上；旧接口 /classroom/sessions 仍然可用。

ALTER TABLE public.class_sessions
    ADD COLUMN IF NOT EXISTS course_id UUID,
    ADD COLUMN IF NOT EXISTS course_name TEXT NOT NULL DEFAULT '',
    ADD COLUMN IF NOT EXISTS status TEXT NOT NULL DEFAULT 'saved',
    ADD COLUMN IF NOT EXISTS version INT NOT NULL DEFAULT 1,
    ADD COLUMN IF NOT EXISTS source TEXT NOT NULL DEFAULT 'web',
    ADD COLUMN IF NOT EXISTS corrections JSONB NOT NULL DEFAULT '{}'::jsonb,
    ADD COLUMN IF NOT EXISTS terms JSONB NOT NULL DEFAULT '[]'::jsonb;

CREATE INDEX IF NOT EXISTS idx_class_sessions_user_course
    ON public.class_sessions (user_id, course_id, created_at DESC);

CREATE TABLE IF NOT EXISTS public.class_session_versions (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id   UUID NOT NULL REFERENCES public.class_sessions(id) ON DELETE CASCADE,
    user_id      UUID NOT NULL,
    version      INT NOT NULL,
    transcript   JSONB NOT NULL DEFAULT '[]'::jsonb,
    slides       JSONB NOT NULL DEFAULT '[]'::jsonb,
    notes        JSONB NOT NULL DEFAULT '{}'::jsonb,
    corrections  JSONB NOT NULL DEFAULT '{}'::jsonb,
    terms        JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (session_id, version)
);

CREATE INDEX IF NOT EXISTS idx_class_session_versions_session
    ON public.class_session_versions (session_id, version DESC);

ALTER TABLE public.class_session_versions ENABLE ROW LEVEL SECURITY;

-- 只有后端 service_role 读写；anon / authenticated 不直连。
REVOKE ALL ON public.class_session_versions FROM anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.class_session_versions TO service_role;

-- 说明：class_sessions 的 RLS 与 grant 已在 class_sessions.sql 里设置，
-- 本文件只加列与版本表，不重复放开权限。

SELECT table_name FROM information_schema.tables
WHERE table_schema = 'public'
  AND table_name IN ('class_sessions', 'class_session_versions');
