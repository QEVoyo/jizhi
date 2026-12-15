-- 小组项目空间（方向五 MVP）· 2026-12-08
--
-- 项目 / 成员 / 共享条目 / 讨论 / 任务 / 成果版本 / 活动流。
-- MVP 不做实时共同编辑与审批流；权限按 owner / editor / viewer 三档。
-- 执行方式：Supabase SQL Editor 整段执行；幂等。

CREATE TABLE IF NOT EXISTS public.projects (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id    UUID NOT NULL,
    name        TEXT NOT NULL,
    course      TEXT NOT NULL DEFAULT '',
    goal        TEXT NOT NULL DEFAULT '',
    start_at    DATE,
    end_at      DATE,
    status      TEXT NOT NULL DEFAULT 'active',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_projects_owner
    ON public.projects (owner_id, created_at DESC);

CREATE TABLE IF NOT EXISTS public.project_members (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id  UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    user_id     UUID NOT NULL,
    role        TEXT NOT NULL DEFAULT 'viewer',
    joined_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (project_id, user_id)
);

CREATE INDEX IF NOT EXISTS idx_project_members_user
    ON public.project_members (user_id, joined_at DESC);

CREATE TABLE IF NOT EXISTS public.project_items (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id  UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    type        TEXT NOT NULL,
    ref_id      TEXT NOT NULL DEFAULT '',
    title       TEXT NOT NULL DEFAULT '',
    snapshot    JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_by  UUID NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_project_items_project
    ON public.project_items (project_id, created_at DESC);

CREATE TABLE IF NOT EXISTS public.project_comments (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id  UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    item_id     UUID,
    parent_id   UUID,
    user_id     UUID NOT NULL,
    content     TEXT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_project_comments_project
    ON public.project_comments (project_id, created_at DESC);

CREATE TABLE IF NOT EXISTS public.project_tasks (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id         UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    title              TEXT NOT NULL,
    assignee           UUID,
    due_at             DATE,
    status             TEXT NOT NULL DEFAULT 'todo',
    source_comment_id  UUID,
    created_by         UUID NOT NULL,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_project_tasks_project
    ON public.project_tasks (project_id, status, created_at DESC);

CREATE TABLE IF NOT EXISTS public.project_versions (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id  UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    item_id     UUID,
    title       TEXT NOT NULL DEFAULT '',
    content     TEXT NOT NULL DEFAULT '',
    created_by  UUID NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_project_versions_project
    ON public.project_versions (project_id, created_at DESC);

CREATE TABLE IF NOT EXISTS public.project_activity (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id  UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    actor       UUID NOT NULL,
    action      TEXT NOT NULL,
    target      TEXT NOT NULL DEFAULT '',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_project_activity_project
    ON public.project_activity (project_id, created_at DESC);

ALTER TABLE public.projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.project_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.project_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.project_comments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.project_tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.project_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.project_activity ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON public.projects FROM anon, authenticated;
REVOKE ALL ON public.project_members FROM anon, authenticated;
REVOKE ALL ON public.project_items FROM anon, authenticated;
REVOKE ALL ON public.project_comments FROM anon, authenticated;
REVOKE ALL ON public.project_tasks FROM anon, authenticated;
REVOKE ALL ON public.project_versions FROM anon, authenticated;
REVOKE ALL ON public.project_activity FROM anon, authenticated;

GRANT SELECT, INSERT, UPDATE, DELETE ON public.projects TO service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.project_members TO service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.project_items TO service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.project_comments TO service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.project_tasks TO service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.project_versions TO service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.project_activity TO service_role;

SELECT table_name FROM information_schema.tables
WHERE table_schema = 'public'
  AND table_name IN ('projects', 'project_members', 'project_items',
                     'project_comments', 'project_tasks', 'project_versions',
                     'project_activity');
