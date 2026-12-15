-- ============================================================
-- 漫画库（知识漫画）表 — 2026-11-23 新增
-- 与视频库同构：知识点 × 画风 × 排版 × 角度，一次生成、全题复用
-- 在 Supabase Dashboard → SQL Editor 中执行（可重复执行）
-- ============================================================

-- 1. 漫画书（一本 = 一个知识点格）
CREATE TABLE IF NOT EXISTS comic_books (
    id UUID PRIMARY KEY,
    subject TEXT NOT NULL DEFAULT '',
    knowledge_key TEXT NOT NULL,
    knowledge_name TEXT NOT NULL DEFAULT '',
    stage TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL DEFAULT '',
    style TEXT NOT NULL,
    layout TEXT NOT NULL,
    angle TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'generating',   -- generating / ready / failed
    page_count INTEGER NOT NULL DEFAULT 0,
    cover_url TEXT,
    pages JSONB NOT NULL DEFAULT '[]'::jsonb,
    script JSONB NOT NULL DEFAULT '{}'::jsonb,
    characters JSONB NOT NULL DEFAULT '[]'::jsonb,
    knowledge_card JSONB NOT NULL DEFAULT '{}'::jsonb,
    model TEXT NOT NULL DEFAULT '',
    image_model TEXT NOT NULL DEFAULT '',
    prompt_version INTEGER NOT NULL DEFAULT 1,
    attempts INTEGER NOT NULL DEFAULT 0,
    error TEXT,
    requester_id UUID,
    use_count INTEGER NOT NULL DEFAULT 0,
    views_count INTEGER NOT NULL DEFAULT 0,
    likes_count INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 同知识点同「画风 × 排版 × 角度」只生成一次
CREATE UNIQUE INDEX IF NOT EXISTS uq_comic_books_cell
    ON comic_books(subject, knowledge_key, style, layout, angle);
CREATE INDEX IF NOT EXISTS idx_comic_books_kp
    ON comic_books(knowledge_key, status);
CREATE INDEX IF NOT EXISTS idx_comic_books_status
    ON comic_books(status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_comic_books_subject
    ON comic_books(subject, created_at DESC);

-- 2. 授权（Supabase 手工建表不会自动 GRANT）
GRANT SELECT, INSERT, UPDATE, DELETE ON public.comic_books TO anon, authenticated, service_role;

-- 3. RLS（认证在 API 层，宽松策略；写操作只走 service_role）
ALTER TABLE comic_books ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "Anyone can read comic books" ON comic_books;
CREATE POLICY "Anyone can read comic books" ON comic_books FOR SELECT USING (true);
DROP POLICY IF EXISTS "API can manage comic books" ON comic_books;
CREATE POLICY "API can manage comic books" ON comic_books FOR ALL USING (true) WITH CHECK (true);

-- 4. Storage 公共桶（图片 + TTS 音频）
INSERT INTO storage.buckets (id, name, public)
VALUES ('comic-lib', 'comic-lib', true)
ON CONFLICT (id) DO UPDATE SET public = EXCLUDED.public;

-- 5. 说明
--    - 二期表：comic_characters / comic_likes / user_comic_pushes / comic_exports
--    - 图片路径：comic-lib/{book_id}/p{page:02d}_{panel:02d}.webp
--    - TTS 路径：comic-lib/tts/{sha256}.mp3
