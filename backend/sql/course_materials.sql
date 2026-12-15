-- 课程资料库（方向二）· 2026-12-08
--
-- 课程空间 / 资料 / 版本 / 关联；MVP 用 Postgres 全文与 ILIKE，
-- 不引入向量库。执行方式：Supabase SQL Editor 整段执行；幂等。

CREATE TABLE IF NOT EXISTS public.courses (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id      UUID NOT NULL,
    name         TEXT NOT NULL,
    term         TEXT NOT NULL DEFAULT '',
    teacher      TEXT NOT NULL DEFAULT '',
    color        TEXT NOT NULL DEFAULT '',
    icon         TEXT NOT NULL DEFAULT '',
    status       TEXT NOT NULL DEFAULT 'active',
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_courses_user_created
    ON public.courses (user_id, created_at DESC);

CREATE TABLE IF NOT EXISTS public.materials (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id           UUID NOT NULL,
    course_id         UUID,
    title             TEXT NOT NULL DEFAULT '',
    kind              TEXT NOT NULL DEFAULT '',
    mime              TEXT NOT NULL DEFAULT '',
    size              INT NOT NULL DEFAULT 0,
    hash              TEXT NOT NULL DEFAULT '',
    status            TEXT NOT NULL DEFAULT 'ready',
    summary           TEXT NOT NULL DEFAULT '',
    tags              JSONB NOT NULL DEFAULT '[]'::jsonb,
    knowledge_points  JSONB NOT NULL DEFAULT '[]'::jsonb,
    content_text      TEXT NOT NULL DEFAULT '',
    version           INT NOT NULL DEFAULT 1,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_materials_user_course
    ON public.materials (user_id, course_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_materials_user_hash
    ON public.materials (user_id, hash);

CREATE TABLE IF NOT EXISTS public.material_versions (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    material_id  UUID NOT NULL REFERENCES public.materials(id) ON DELETE CASCADE,
    user_id      UUID NOT NULL,
    version      INT NOT NULL,
    hash         TEXT NOT NULL DEFAULT '',
    title        TEXT NOT NULL DEFAULT '',
    summary      TEXT NOT NULL DEFAULT '',
    content_text TEXT NOT NULL DEFAULT '',
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (material_id, version)
);

CREATE INDEX IF NOT EXISTS idx_material_versions_material
    ON public.material_versions (material_id, version DESC);

CREATE TABLE IF NOT EXISTS public.material_links (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    material_id   UUID NOT NULL REFERENCES public.materials(id) ON DELETE CASCADE,
    user_id       UUID NOT NULL,
    target_type   TEXT NOT NULL,
    target_id     TEXT NOT NULL,
    confidence    REAL NOT NULL DEFAULT 1.0,
    confirmed     BOOLEAN NOT NULL DEFAULT true,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_material_links_material
    ON public.material_links (material_id, created_at DESC);

ALTER TABLE public.courses ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.materials ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.material_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.material_links ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON public.courses FROM anon, authenticated;
REVOKE ALL ON public.materials FROM anon, authenticated;
REVOKE ALL ON public.material_versions FROM anon, authenticated;
REVOKE ALL ON public.material_links FROM anon, authenticated;

GRANT SELECT, INSERT, UPDATE, DELETE ON public.courses TO service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.materials TO service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.material_versions TO service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.material_links TO service_role;

SELECT table_name FROM information_schema.tables
WHERE table_schema = 'public'
  AND table_name IN ('courses', 'materials', 'material_versions', 'material_links');
