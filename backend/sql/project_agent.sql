-- 项目协作 · Agent 项目空间（2026-12-09，幂等）
-- 在 Supabase SQL Editor 整段执行。

-- 项目：模板 / 创建方式 / 交付物 / 流程状态
ALTER TABLE public.projects ADD COLUMN IF NOT EXISTS template_key TEXT DEFAULT '';
ALTER TABLE public.projects ADD COLUMN IF NOT EXISTS creation_mode TEXT DEFAULT 'template';
ALTER TABLE public.projects ADD COLUMN IF NOT EXISTS deliverable TEXT DEFAULT '';
ALTER TABLE public.projects ADD COLUMN IF NOT EXISTS flow_status TEXT DEFAULT 'draft';

-- 任务：类型 / AI 动作 / 审核 / 依赖 / 验收
ALTER TABLE public.project_tasks ADD COLUMN IF NOT EXISTS description TEXT;
ALTER TABLE public.project_tasks ADD COLUMN IF NOT EXISTS task_type TEXT DEFAULT 'human';
ALTER TABLE public.project_tasks ADD COLUMN IF NOT EXISTS ai_action TEXT;
ALTER TABLE public.project_tasks ADD COLUMN IF NOT EXISTS ai_prompt TEXT;
ALTER TABLE public.project_tasks ADD COLUMN IF NOT EXISTS ai_run_id TEXT;
ALTER TABLE public.project_tasks ADD COLUMN IF NOT EXISTS review_status TEXT DEFAULT 'none';
ALTER TABLE public.project_tasks ADD COLUMN IF NOT EXISTS reviewer TEXT;
ALTER TABLE public.project_tasks ADD COLUMN IF NOT EXISTS review_note TEXT;
ALTER TABLE public.project_tasks ADD COLUMN IF NOT EXISTS review_feedback TEXT;
ALTER TABLE public.project_tasks ADD COLUMN IF NOT EXISTS depends_on JSONB DEFAULT '[]'::jsonb;
ALTER TABLE public.project_tasks ADD COLUMN IF NOT EXISTS deliverable TEXT;
ALTER TABLE public.project_tasks ADD COLUMN IF NOT EXISTS acceptance TEXT;
ALTER TABLE public.project_tasks ADD COLUMN IF NOT EXISTS output_json JSONB DEFAULT '{}'::jsonb;
ALTER TABLE public.project_tasks ADD COLUMN IF NOT EXISTS sort_order INT DEFAULT 0;
ALTER TABLE public.project_tasks ADD COLUMN IF NOT EXISTS plan_version INT DEFAULT 1;

-- 计划版本
CREATE TABLE IF NOT EXISTS public.project_plan_versions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
  version INT NOT NULL,
  goal TEXT,
  deadline DATE,
  deliverable TEXT,
  template_key TEXT DEFAULT '',
  feedback TEXT,
  tasks JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_by TEXT,
  created_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_project_plan_versions_project
  ON public.project_plan_versions (project_id, version DESC);

ALTER TABLE public.project_plan_versions ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.project_plan_versions FROM anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.project_plan_versions TO service_role;

NOTIFY pgrst, 'reload schema';
