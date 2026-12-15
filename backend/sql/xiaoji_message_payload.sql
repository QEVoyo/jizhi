-- ============================================================================
-- xiaoji_messages 补 payload：结构化过题卡历史回填（2026-12-03）
--
-- 背景：/community/xiaoji/evaluate-question-steps 只把 reply 文本存进
--       content，刷新/换设备后四步卡就变回一段普通文字。
-- 方案：把 steps / answer / knowledge_points 一起存进 payload(jsonb)，
--       历史消息接口原样返回，前端据此重建卡片；列不存在时后端回退为
--       只存文本，不影响聊天。
--
-- 幂等：可重复执行。
-- ============================================================================

ALTER TABLE public.xiaoji_messages
  ADD COLUMN IF NOT EXISTS payload jsonb;

COMMENT ON COLUMN public.xiaoji_messages.payload IS
  '结构化消息载荷；目前用于过题卡 {type:"step_eval", steps, answer, knowledge_points}';
