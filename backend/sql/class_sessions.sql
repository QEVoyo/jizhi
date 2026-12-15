-- 随堂记录会话（2026-12-07）
--
-- 存“会后”结果，不存录屏视频/原始音频（视频留在本机或后续对象存储）。
-- 幻灯片图片不逐页入库：只留一张 thumbnail，避免单行 JSONB 过大。
-- 执行方式：Supabase SQL Editor 整段执行，幂等。

CREATE TABLE IF NOT EXISTS public.class_sessions (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id      UUID NOT NULL,
    title        TEXT NOT NULL DEFAULT '',
    duration_ms  INT NOT NULL DEFAULT 0,
    transcript   JSONB NOT NULL DEFAULT '[]'::jsonb,
    slides       JSONB NOT NULL DEFAULT '[]'::jsonb,
    materials    JSONB NOT NULL DEFAULT '[]'::jsonb,
    notes        JSONB NOT NULL DEFAULT '{}'::jsonb,
    live_summary JSONB,
    thumbnail    TEXT,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_class_sessions_user_created
    ON public.class_sessions (user_id, created_at DESC);

ALTER TABLE public.class_sessions ENABLE ROW LEVEL SECURITY;

-- 只有后端 service_role 读写；anon key 打包在前端产物里，不能放开。
REVOKE ALL ON public.class_sessions FROM anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.class_sessions TO service_role;

-- 自检（应返回 1 行）
SELECT table_name FROM information_schema.tables
WHERE table_schema = 'public' AND table_name = 'class_sessions';
