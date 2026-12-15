"""考纲漫画书 · 书/章/节纯函数回归（2026-11-24）

守的是：
  [A] 考纲维度 → 章 → 题库小节 → 节 的骨架
  [B] 目录合并只信本地骨架，LLM 不能增删章/节/知识点
  [C] 节脚本必须每页有 narrator 旁白；序章允许空知识卡
  [D] 节 prompt 带逐页计划、旁白规则、知识点
  [E] 章底图模糊输出 1280×720
  [F] 4/5 页自动节奏计划
"""
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + str(detail)) if detail and not cond else ''}")


from PIL import Image  # noqa: E402
from services import comic_gen as cg  # noqa: E402
from services import comic_series as cs  # noqa: E402

SHOTS = ["establishing", "medium", "closeup", "reaction", "detail", "splash"]


def _panel(shot, caption=""):
    bubbles = [{
        "speaker": "xiaogi", "type": "speech", "text": "故事对白，推进剧情。",
        "emotion": "neutral", "slot": "tr",
    }]
    if caption:
        bubbles.append({
            "speaker": "narrator", "type": "caption", "text": caption,
            "emotion": "neutral", "slot": "top",
        })
    return {
        "shot": shot,
        "scene": "明亮教室的上午，小基举手指向黑板，桌上摊开笔记本和一只沙漏",
        "characters": [{"id": "xiaogi", "position": "left", "action": "举手", "emotion": "好奇"}],
        "bubbles": bubbles,
    }


def _raw_script(page_count=4, card=True):
    layouts = cg._page_layouts(cg.AUTO_LAYOUT, page_count)
    beats = cg._page_beats(cg.AUTO_LAYOUT, page_count)
    pages = []
    idx = 0
    for i, (lk, beat) in enumerate(zip(layouts, beats)):
        n = cg.LAYOUTS[lk]["panels"]
        panels = []
        for j in range(n):
            panels.append(_panel(SHOTS[idx % len(SHOTS)], f"第 {i + 1} 页旁白：讲解知识点 {j + 1}。"))
            idx += 1
        pages.append({"page": i + 1, "beat": beat, "panels": panels})
    out = {"title": "测试节", "logline": "一句话", "motif": "沙漏", "pages": pages}
    out["knowledge_card"] = {
        "title": "测试知识卡",
        "points": ["要点一", "要点二", "要点三"],
        "questions": [
            {"q": "题一？", "options": ["a", "b", "c", "d"], "answer": 0, "explain": "解析一"},
            {"q": "题二？", "options": ["a", "b", "c", "d"], "answer": 1, "explain": "解析二"},
        ],
    } if card else {"title": "", "points": [], "questions": []}
    return out


def _section():
    return {
        "id": "sec-1", "title": "近义词辨析", "summary": "区分近义动词",
        "story_goal": "讲清搭配对象", "page_count": 5, "kind": "section",
        "section_no": 1,
        "knowledge_points": [{"key": "k1", "name": "近义动词辨析", "one_line": "看搭配对象"}],
    }


def _chapter():
    return {
        "id": "ch-1", "chapter_no": 1, "title": "第1章 · 词汇森林",
        "summary": "在森林里收集词义", "art_theme": "词汇森林",
    }


def _series():
    return {
        "id": "ser-1", "title": "CET-4 漫画书", "story_goal": "走完考纲",
        "style": "jp_school", "syllabus_id": "cet4",
    }


def main():
    print("\n[A] 考纲骨架")
    check("考纲文件 17 个", len(cs.SYLLABI) == 17, len(cs.SYLLABI))
    cet4 = cs.SYLLABI_BY_ID["cet4"]
    chapters = cs._chapter_specs(cet4)
    check("CET-4 6 章", len(chapters) == 6, len(chapters))
    check("CET-4 24 节", sum(len(c["sections"]) for c in chapters) == 24)
    check("每节至少 1 个知识点", all(s["knowledge_points"] for c in chapters for s in c["sections"]))
    check("维度名进入章", [c["dimension"] for c in chapters][:3] == ["词汇", "语法", "阅读"])
    check("写作/听力有兜底节", all(len(c["sections"]) >= 1 for c in chapters))

    print("\n[B] 目录合并")
    fb = cs._fallback_outline(cet4, chapters)
    check("兜底序章存在", fb["prologue"]["title"].startswith("序章"))
    check("兜底章数一致", len(fb["chapters"]) == len(chapters))
    check("兜底节数一致", sum(len(c["sections"]) for c in fb["chapters"]) == sum(len(c["sections"]) for c in chapters))
    merged = cs._merge_outline(fb, {
        "title": "四级远征", "chapters": [
            {"no": c["no"], "title": f"故事章{c['no']}", "sections": [
                {"no": s["no"], "title": f"故事节{s['no']}"} for s in c["sections"]
            ]} for c in chapters
        ],
    }, chapters)
    check("LLM 书名被采用", merged["title"] == "四级远征")
    check("LLM 不能增删章", len(merged["chapters"]) == len(chapters))
    check("本地知识点保留", merged["chapters"][0]["sections"][0]["knowledge_points"] == chapters[0]["sections"][0]["knowledge_points"])
    bad = cs._merge_outline(fb, {"chapters": "bad"}, chapters)
    check("坏目录回退兜底", bad["title"] == fb["title"])
    prompt = cs._outline_prompt(cet4, chapters)
    check("目录 prompt 锁结构", "不能改，不要增删" in prompt)

    print("\n[C] 节脚本与旁白")
    spec = {"knowledge_key": "sec-1", "knowledge_name": "近义词辨析", "subject": "cet4", "page_count": 4}
    norm = cg._normalize_script(_raw_script(4), spec, cg.AUTO_LAYOUT)
    check("正节校验通过", cs._validate_section_script(norm, spec, {"kind": "section"}) == [])
    no_cap = cg._normalize_script(_raw_script(4), spec, cg.AUTO_LAYOUT)
    for panel in no_cap["pages"][0]["panels"]:
        panel["bubbles"] = [b for b in panel["bubbles"] if b.get("type") != "caption"]
    check("缺旁白报错", any("旁白" in e for e in cs._validate_section_script(no_cap, spec, {"kind": "section"})))
    pro = cg._normalize_script(_raw_script(4, card=False), spec, cg.AUTO_LAYOUT)
    check("序章允许空知识卡", cs._validate_section_script(pro, spec, {"kind": "prologue"}) == [])

    print("\n[D] 节 prompt")
    p = cs._build_section_prompt(_section(), _chapter(), _series())
    check("prompt 含逐页计划", "第 5 页" in p and "逐页计划" in p)
    check("prompt 含旁白硬规则", "只允许出现在 speaker=narrator" in p)
    check("prompt 含知识点", "近义动词辨析" in p)
    check("prompt 含视觉母题", "词汇森林" in p)
    check("prompt 含知识卡", "3 条要点" in p)

    print("\n[E] 章底图")
    raw = cg._mock_image("1280x720", "backdrop test")
    blurred = cs._blur_backdrop(raw)
    img = Image.open(io.BytesIO(blurred))
    check("底图转 WebP", img.format == "WEBP", img.format)
    check("底图 1280×720", img.size == (1280, 720), img.size)

    print("\n[F] 4/5 页计划")
    check("4 页 12 格", sum(cg.LAYOUTS[k]["panels"] for k in cg._page_layouts(cg.AUTO_LAYOUT, 4)) == 12)
    check("5 页 15 格", sum(cg.LAYOUTS[k]["panels"] for k in cg._page_layouts(cg.AUTO_LAYOUT, 5)) == 15)
    check("4 页首尾 hook/recap", cg._page_beats(cg.AUTO_LAYOUT, 4)[0] == "hook" and cg._page_beats(cg.AUTO_LAYOUT, 4)[-1] == "recap")

    print(f"\n=== COMIC SERIES TEST: {len(PASS)} passed, {len(FAIL)} failed ===")
    if FAIL:
        print("FAILED:", FAIL)
        sys.exit(1)


if __name__ == "__main__":
    main()
