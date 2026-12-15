-- ============================================================
-- 考纲漫画书 / 章 / 节表 — 2026-11-24 新增
-- 书(考纲) → 章(维度) → 节(最小生成/阅读单位)
-- 序章 = chapter_no 0 的一章，下面同样挂一节。
-- 在 Supabase Dashboard → SQL Editor 中执行（可重复执行）
-- ============================================================

-- 1. 漫画书（一本 = 一个考纲）
CREATE TABLE IF NOT EXISTS comic_series (
    id UUID PRIMARY KEY,
    syllabus_id TEXT NOT NULL,
    syllabus_name TEXT NOT NULL DEFAULT '',
    subject TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL DEFAULT '',
    subtitle TEXT NOT NULL DEFAULT '',
    synopsis TEXT NOT NULL DEFAULT '',
    story_goal TEXT NOT NULL DEFAULT '',
    style TEXT NOT NULL DEFAULT 'jp_school',
    angle TEXT NOT NULL DEFAULT 'story',
    status TEXT NOT NULL DEFAULT 'outline',   -- outline / generating / ready / failed
    cover_url TEXT,
    outline JSONB NOT NULL DEFAULT '{}'::jsonb,
    chapter_count INTEGER NOT NULL DEFAULT 0,
    section_count INTEGER NOT NULL DEFAULT 0,
    ready_sections INTEGER NOT NULL DEFAULT 0,
    views_count INTEGER NOT NULL DEFAULT 0,
    model TEXT NOT NULL DEFAULT '',
    image_model TEXT NOT NULL DEFAULT '',
    error TEXT,
    requester_id UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 同一考纲同「画风 × 角度」只建一本
CREATE UNIQUE INDEX IF NOT EXISTS uq_comic_series_cell
    ON comic_series(syllabus_id, style, angle);
CREATE INDEX IF NOT EXISTS idx_comic_series_subject
    ON comic_series(subject, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_comic_series_status
    ON comic_series(status, created_at DESC);

-- 2. 章（容器；chapter_no=0 为序章）
--    底图按章一张，本章所有节共用；第一节点生成时补底图。
CREATE TABLE IF NOT EXISTS comic_chapters (
    id UUID PRIMARY KEY,
    series_id UUID NOT NULL REFERENCES comic_series(id) ON DELETE CASCADE,
    chapter_no INTEGER NOT NULL,
    kind TEXT NOT NULL DEFAULT 'chapter',      -- prologue / chapter / epilogue
    dimension TEXT NOT NULL DEFAULT '',        -- 对应考纲维度（词汇/语法/...）
    title TEXT NOT NULL DEFAULT '',
    summary TEXT NOT NULL DEFAULT '',
    story_goal TEXT NOT NULL DEFAULT '',
    art_theme TEXT NOT NULL DEFAULT '',
    backdrop_url TEXT,                         -- 模糊后的章级阅读背景
    backdrop_raw_url TEXT,                     -- 未模糊底图
    section_count INTEGER NOT NULL DEFAULT 0,
    ready_sections INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_comic_chapters_no
    ON comic_chapters(series_id, chapter_no);
CREATE INDEX IF NOT EXISTS idx_comic_chapters_series
    ON comic_chapters(series_id, chapter_no);

-- 3. 节（最小生成/阅读单位）
CREATE TABLE IF NOT EXISTS comic_sections (
    id UUID PRIMARY KEY,
    chapter_id UUID NOT NULL REFERENCES comic_chapters(id) ON DELETE CASCADE,
    section_no INTEGER NOT NULL,
    kind TEXT NOT NULL DEFAULT 'section',      -- prologue / section / epilogue
    title TEXT NOT NULL DEFAULT '',
    summary TEXT NOT NULL DEFAULT '',
    story_goal TEXT NOT NULL DEFAULT '',
    knowledge_points JSONB NOT NULL DEFAULT '[]'::jsonb,  -- [{key,name,one_line}]
    status TEXT NOT NULL DEFAULT 'pending',    -- pending / generating / ready / failed
    page_count INTEGER NOT NULL DEFAULT 0,
    cover_url TEXT,
    pages JSONB NOT NULL DEFAULT '[]'::jsonb,
    script JSONB NOT NULL DEFAULT '{}'::jsonb,
    knowledge_card JSONB NOT NULL DEFAULT '{}'::jsonb,
    model TEXT NOT NULL DEFAULT '',
    image_model TEXT NOT NULL DEFAULT '',
    attempts INTEGER NOT NULL DEFAULT 0,
    error TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_comic_sections_no
    ON comic_sections(chapter_id, section_no);
CREATE INDEX IF NOT EXISTS idx_comic_sections_status
    ON comic_sections(status, created_at);

-- 4. 授权
GRANT SELECT, INSERT, UPDATE, DELETE ON public.comic_series TO anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.comic_chapters TO anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.comic_sections TO anon, authenticated, service_role;

-- 5. RLS（认证在 API 层，宽松读；写只走 service_role）
ALTER TABLE comic_series ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "Anyone can read comic series" ON comic_series;
CREATE POLICY "Anyone can read comic series" ON comic_series FOR SELECT USING (true);
DROP POLICY IF EXISTS "API can manage comic series" ON comic_series;
CREATE POLICY "API can manage comic series" ON comic_series FOR ALL USING (true) WITH CHECK (true);

ALTER TABLE comic_chapters ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "Anyone can read comic chapters" ON comic_chapters;
CREATE POLICY "Anyone can read comic chapters" ON comic_chapters FOR SELECT USING (true);
DROP POLICY IF EXISTS "API can manage comic chapters" ON comic_chapters;
CREATE POLICY "API can manage comic chapters" ON comic_chapters FOR ALL USING (true) WITH CHECK (true);

ALTER TABLE comic_sections ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "Anyone can read comic sections" ON comic_sections;
CREATE POLICY "Anyone can read comic sections" ON comic_sections FOR SELECT USING (true);
DROP POLICY IF EXISTS "API can manage comic sections" ON comic_sections;
CREATE POLICY "API can manage comic sections" ON comic_sections FOR ALL USING (true) WITH CHECK (true);

-- 6. 说明
--    - 图片路径：comic-lib/{section_id}/p{page:02d}_{panel:02d}.webp
--    - 章底图：comic-lib/{chapter_id}/backdrop.webp（原图）
--              comic-lib/{chapter_id}/backdrop_blur.webp（模糊阅读背景）
--    - 封面：comic-lib/series/{series_id}/cover.webp
--    - 旧表 comic_books 保留，作为「单篇知识漫画」兼容，不影响新书。
