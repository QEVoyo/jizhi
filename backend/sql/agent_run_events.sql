-- ============================================================
-- 运行事件流（append-only）— 2026-12-02
--
-- 设计见 project1/docs/agent_harness_design.md
-- 在 Supabase Dashboard → SQL Editor 执行；可重复执行。
--
-- 说明：
--   · 只追加、不更新；投影（轨迹/账单/验收）由 API 只读派生。
--   · 代码侧 `agents/runtime/events.py` 是 best-effort：
--     表未建 / RLS 拒绝 / 网络失败时自动降级，不影响 run。
--   · 默认保留 30 天，由定时清理任务删除；本文件不建定时任务。
-- ============================================================

CREATE TABLE IF NOT EXISTS agent_run_events (
    id BIGSERIAL PRIMARY KEY,
    run_id UUID NOT NULL REFERENCES agent_runs(id) ON DELETE CASCADE,
    type TEXT NOT NULL,                 -- run/start, step/end, model/call ...
    node_key TEXT NOT NULL DEFAULT '',
    agent_key TEXT NOT NULL DEFAULT '',
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_run_events_run
    ON agent_run_events(run_id, id);
CREATE INDEX IF NOT EXISTS idx_run_events_type
    ON agent_run_events(run_id, type, id);
CREATE INDEX IF NOT EXISTS idx_run_events_created
    ON agent_run_events(created_at);

ALTER TABLE agent_run_events ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "API can manage run events" ON agent_run_events;
CREATE POLICY "API can manage run events" ON agent_run_events
    FOR ALL USING (true) WITH CHECK (true);

-- API 只需要读+追加；删除只给 service_role（保留期清理/测试清理）。
GRANT SELECT, INSERT ON public.agent_run_events
    TO anon, authenticated;
GRANT SELECT, INSERT, DELETE ON public.agent_run_events
    TO service_role;
GRANT USAGE, SELECT ON SEQUENCE public.agent_run_events_id_seq
    TO anon, authenticated, service_role;

-- 如果之前已执行过旧版本，补这一条即可：
-- GRANT DELETE ON public.agent_run_events TO service_role;

-- ===== 可选：验收/预设补列（与事件流同批上线） =====
ALTER TABLE agent_runs ADD COLUMN IF NOT EXISTS verification JSONB;
ALTER TABLE agent_runs ADD COLUMN IF NOT EXISTS preset_version INT;
ALTER TABLE agent_run_steps ADD COLUMN IF NOT EXISTS latency_ms INT;
