"""漫画库 · 纯函数回归测试（2026-11-23）

守的是生成流水线里最容易悄悄坏、又不需要联网的四件事：
  [A] 分镜 JSON 收紧：未知角色/类型/槽位要降级，不能把坏数据带进渲染
  [B] 质检：页数/每页格数/气泡/知识卡不达标必须报错
  [C] 气泡落位：框必须在画面内、互不重叠、尾巴指回说话人
  [D] 排版映射：模板格数与行结构稳定；显式指定的变体必须被尊重

跑：python tests/test_comic.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + str(detail)) if detail and not cond else ''}")


from services import comic_gen as cg  # noqa: E402


SHOTS_CYCLE = ["establishing", "medium", "closeup", "reaction", "detail", "splash"]
BEATS_CYCLE = ["hook", "attempt", "explain", "detail", "example", "pitfall", "mnemonic", "recap"]


def _panel(speaker="xiaogi", position="left", slot="tr", typ="speech",
           text="老师，一般现在时怎么用？", shot="medium",
           scene="明亮教室的上午，小基举手指向黑板，桌上摊开浅黄色笔记本"):
    return {
        "shot": shot,
        "scene": scene,
        "characters": [
            {"id": speaker, "position": position, "action": "举手提问", "emotion": "好奇"}
        ] if speaker != "narrator" else [],
        "bubbles": [
            {"speaker": speaker, "type": typ, "text": text, "emotion": "curious", "slot": slot},
            {"speaker": "xiaozhi", "type": "thought", "text": "先听听老师怎么讲。",
             "emotion": "neutral", "slot": "bl"},
        ],
    }


def _script(pages, per_page, layout_key="L2", beats=None):
    out = {"title": "测试漫画", "logline": "一句话", "motif": "一只挂钟", "pages": []}
    for i in range(pages):
        panels = []
        for j in range(per_page):
            panels.append(_panel(shot=SHOTS_CYCLE[(i * per_page + j) % len(SHOTS_CYCLE)]))
        out["pages"].append({
            "page": i + 1,
            "beat": (beats or BEATS_CYCLE)[i % len(beats or BEATS_CYCLE)],
            "panels": panels,
        })
    out["knowledge_card"] = {
        "title": "一般现在时",
        "points": ["表示习惯或规律", "第三人称单数动词加 s", "关键词 every day / often", "否定用 don't / doesn't"],
        "questions": [
            {"q": "He ___ to school.", "options": ["go", "goes", "going", "went"],
             "answer": 1, "explain": "第三人称单数"},
            {"q": "They ___ football every day.", "options": ["plays", "play", "playing", "played"],
             "answer": 1, "explain": "复数主语用原形"},
            {"q": "She ___ like coffee.", "options": ["don't", "doesn't", "isn't", "not"],
             "answer": 1, "explain": "第三人称单数否定用 doesn't"},
        ],
    }
    return out


def _script_auto(page_count=8):
    """按自动节奏的真实逐页计划造一份合法脚本。"""
    layouts = cg._page_layouts(cg.AUTO_LAYOUT, page_count)
    beats = cg._page_beats(cg.AUTO_LAYOUT, page_count)
    out = {"title": "自动节奏测试", "logline": "一句话", "motif": "一只挂钟", "pages": []}
    idx = 0
    for i, (lk, beat) in enumerate(zip(layouts, beats)):
        per_page = cg.LAYOUTS[lk]["panels"]
        panels = []
        for _ in range(per_page):
            panels.append(_panel(shot=SHOTS_CYCLE[idx % len(SHOTS_CYCLE)]))
            idx += 1
        out["pages"].append({"page": i + 1, "beat": beat, "panels": panels})
    out["knowledge_card"] = _script(1, 1)["knowledge_card"]
    return out


def main():
    print("\n[A] 分镜收紧")
    spec = {"knowledge_key": "demo", "knowledge_name": "一般现在时", "subject": "cet4", "page_count": 2}
    raw = _script(2, cg.LAYOUTS["L2"]["panels"])
    # 坏数据：未知角色、未知类型、未知槽位、超长文字、第 4 条气泡
    raw["pages"][0]["panels"][0]["characters"].append({"id": "nobody", "position": "up"})
    raw["pages"][0]["panels"][0]["bubbles"] = [
        {"speaker": "nobody", "type": "weird", "text": "x" * 80, "slot": "nowhere"},
        {"speaker": "xiaozhi", "type": "thought", "text": "嗯", "slot": "tr"},
        {"speaker": "teacher", "type": "speech", "text": "好", "slot": "tl"},
        {"speaker": "xiaogi", "type": "speech", "text": "被截断", "slot": "br"},
    ]
    norm = cg._normalize_script(raw, spec, "L2")
    p0 = norm["pages"][0]["panels"][0]
    check("保留 2 页", len(norm["pages"]) == 2)
    check("未知角色被丢弃", all(c["id"] in cg.CAST_BY_ID for c in p0["characters"]))
    check("气泡最多 3 条", len(p0["bubbles"]) == 3)
    check("未知说话人降级为旁白", p0["bubbles"][0]["speaker"] == "narrator")
    check("未知类型降级为 caption", p0["bubbles"][0]["type"] == "caption")
    check("未知槽位被替换", p0["bubbles"][0]["slot"] in cg.SLOTS)
    check("长文字截到 60 字", len(p0["bubbles"][0]["text"]) <= 60)
    # 知识卡容错：options 是 A-D 字典、answer 是字母
    raw["knowledge_card"]["questions"] = [
        {"q": "He ___ to school.",
         "options": {"A": "go", "B": "goes", "C": "going", "D": "went"},
         "answer": "B", "explain": "第三人称单数"},
    ]
    norm2 = cg._normalize_script(raw, spec, "L2")
    q = norm2["knowledge_card"]["questions"][0]
    check("options 字典转列表", q["options"] == ["go", "goes", "going", "went"])
    check("answer 字母转索引", q["answer"] == 1)

    print("\n[B] 质检")
    good = cg._normalize_script(_script(2, cg.LAYOUTS["L2"]["panels"]), spec, "L2")
    check("合法脚本无错误", cg._validate_script(good, spec, "L2") == [])
    bad_pages = cg._normalize_script(_script(1, cg.LAYOUTS["L2"]["panels"]), spec, "L2")
    check("页数不足报错", any("页" in e for e in cg._validate_script(bad_pages, spec, "L2")))
    bad_panels = cg._normalize_script(_script(2, 2), spec, "L2")
    check("格数不符报错", any("格" in e for e in cg._validate_script(bad_panels, spec, "L2")))
    no_card = cg._normalize_script(_script(2, cg.LAYOUTS["L2"]["panels"]), spec, "L2")
    no_card["knowledge_card"] = {"title": "x", "points": [], "questions": []}
    check("知识卡不足报错", len(cg._validate_script(no_card, spec, "L2")) >= 2)

    print("\n[C] 气泡落位")
    img = cg._mock_image("1280x720", "bubble test")
    panel = cg._normalize_script(_script(1, cg.LAYOUTS["L2"]["panels"]), spec, "L2")["pages"][0]["panels"][0]
    panel = {**panel, "bubbles": panel["bubbles"][:1]}
    bubbles = cg._place_bubbles(img, panel)
    check("至少落一个气泡", len(bubbles) == 1)
    b = bubbles[0]
    box = b["box"]
    check("框在 [0,1] 内", 0 <= box["x"] <= 1 and 0 <= box["y"] <= 1
          and 0 < box["w"] <= 1 and 0 < box["h"] <= 1
          and box["x"] + box["w"] <= 1.0001 and box["y"] + box["h"] <= 1.0001)
    check("气泡在说话人对侧（x>0.5）", box["x"] > 0.5)
    check("尾巴指回左侧说话人", b["tail"] == "left")
    check("角色声线绑定", b["voice_key"] == "warm_female" and b["color"] == "#5aa9ff")

    two = dict(panel)
    two["bubbles"] = [panel["bubbles"][0], dict(panel["bubbles"][0], text="第二句")]
    bubbles2 = cg._place_bubbles(img, two)
    check("两个气泡都落位", len(bubbles2) == 2)
    if len(bubbles2) == 2:
        a, c = bubbles2[0]["box"], bubbles2[1]["box"]
        ix = max(0, min(a["x"] + a["w"], c["x"] + c["w"]) - max(a["x"], c["x"]))
        iy = max(0, min(a["y"] + a["h"], c["y"] + c["h"]) - max(a["y"], c["y"]))
        check("两个气泡不重叠", ix * iy <= 0.0001)

    print("\n[D] 场景文字剥离")
    cleaned = cg._clean_scene("小基低头看笔记本，本上写着「I get up at 7」")
    check("引号文字被去掉", "I get up" not in cleaned and "写着" not in cleaned)
    check("保留空间/动作", "笔记本" in cleaned)
    dirty_panel = dict(panel)
    dirty_panel["scene"] = "小基低头看笔记本，本上写着「I get up at 7」"
    prompt = cg._build_panel_prompt(dirty_panel, cg._style("jp_school"), "16:9")
    check("prompt 不含具体文字", "I get up" not in prompt)
    check("prompt 仍包含无字要求", "无任何文字" in prompt)

    print("\n[E] 角色一致性")
    check("小基固定蓝连帽衫", "蓝色" in cg.CAST_BY_ID["xiaogi"]["wardrobe"])
    check("小知固定白外套", "白色长袖校服外套" in cg.CAST_BY_ID["xiaozhi"]["wardrobe"])
    check("老师固定棕色风衣", "棕色长风衣" in cg.CAST_BY_ID["teacher"]["wardrobe"])
    change = cg._clean_scene("小知换上深色外套，走进教室")
    check("换装动作被去掉", "换上" not in change and "深色外套" not in change)
    check("场景保留", "走进教室" in change)
    consistency_prompt = cg._build_panel_prompt(panel, cg._style("jp_school"), "16:9")
    check("prompt 含固定着装", "固定着装" in consistency_prompt)
    check("prompt 含不得换装", "不得换装" in consistency_prompt)
    check("负面词含不同服装", "different outfit" in cg._negative(cg._style("jp_school")))

    print("\n[F] 排版与变体")
    check("L1 = 4 格", cg.LAYOUTS["L1"]["panels"] == 4)
    check("L2 行结构 [[0],[1,2]]", cg._rows_for_page("L2", 3) == [[0], [1, 2]])
    check("L5 两格并排", cg._rows_for_page("L5", 2) == [[0, 1]])
    check("L4 第二格 21:9", cg._ratio_for_panel(1, "L4") == "21:9")
    explicit = cg._choose_variant([], "cn_ink", "L5", "exam")
    check("显式变体被尊重", explicit == ("cn_ink", "L5", "exam"))
    filtered = cg._choose_variant([], "cn_ink", "", "")
    check("只指定画风时仍守画风", filtered[0] == "cn_ink")
    pools = cg.pools()
    check("画风 8 种", len(pools["styles"]) == 8)
    check("排版 7 套（含自动节奏）", len(pools["layouts"]) == 7)
    check("自动节奏在池里", any(l["key"] == "auto" for l in pools["layouts"]))
    check("默认排版自动节奏", pools["defaults"]["layout"] == cg.AUTO_LAYOUT)
    check("默认 10 页", pools["defaults"]["pages"] == 10)
    check("角度 6 个", len(pools["angles"]) == 6)
    check("声线 4 条", len(pools["voices"]) == 4)

    print("\n[G] 自动节奏与密度")
    plan8 = cg._page_layouts(cg.AUTO_LAYOUT, 8)
    beats8 = cg._page_beats(cg.AUTO_LAYOUT, 8)
    panels8 = sum(cg.LAYOUTS[k]["panels"] for k in plan8)
    check("8 页计划 8 项", len(plan8) == 8)
    check("8 页共 28 格", panels8 == 28, panels8)
    check("第 1 页建立镜头", plan8[0] == "L2")
    check("最后 1 页大揭示", plan8[-1] == "L4")
    check("版式至少 4 种", len(set(plan8)) >= 4, set(plan8))
    check("节拍首尾 hook/recap", beats8[0] == "hook" and beats8[-1] == "recap")
    check("节拍不连续重复", all(a != b for a, b in zip(beats8, beats8[1:])))
    plan10 = cg._page_layouts(cg.AUTO_LAYOUT, 10)
    check("10 页共 35 格", sum(cg.LAYOUTS[k]["panels"] for k in plan10) == 35)
    check("6 页共 21 格", sum(cg.LAYOUTS[k]["panels"] for k in cg._page_layouts(cg.AUTO_LAYOUT, 6)) == 21)

    spec8 = {"knowledge_key": "demo", "knowledge_name": "一般现在时", "subject": "cet4", "page_count": 8}
    raw_auto = _script_auto(8)
    norm_auto = cg._normalize_script(raw_auto, spec8, cg.AUTO_LAYOUT)
    check("自动节奏保留 8 页", len(norm_auto["pages"]) == 8)
    check("逐页版式写入 pages", [p["layout"] for p in norm_auto["pages"]] == plan8)
    check("逐页节拍写入 pages", [p["beat"] for p in norm_auto["pages"]] == beats8)
    check("视觉母题保留", norm_auto["motif"] == "一只挂钟")
    check("自动节奏合法脚本无错误", cg._validate_script(norm_auto, spec8, cg.AUTO_LAYOUT) == [])
    total_bubbles = sum(len(pn.get("bubbles") or []) for p in norm_auto["pages"] for pn in p["panels"])
    check("全书气泡密度 ≥ 3.5/页", total_bubbles >= 8 * 3.5, total_bubbles)
    thin = cg._normalize_script(_script_auto(8), spec8, cg.AUTO_LAYOUT)
    for pn in thin["pages"][0]["panels"]:
        pn["bubbles"] = []
    check("气泡太稀报错", any("气泡" in e for e in cg._validate_script(thin, spec8, cg.AUTO_LAYOUT)))
    same_beat = cg._normalize_script(_script_auto(8), spec8, cg.AUTO_LAYOUT)
    same_beat["pages"][1]["beat"] = same_beat["pages"][0]["beat"]
    check("连续同节拍报错", any("节拍" in e for e in cg._validate_script(same_beat, spec8, cg.AUTO_LAYOUT)))
    motif_prompt = cg._build_panel_prompt(panel, cg._style("jp_school"), "16:9", "一只挂钟")
    check("单格 prompt 含视觉母题", "一只挂钟" in motif_prompt and "视觉母题" in motif_prompt)
    check("单格 prompt 含画面丰富度", "画面丰富度" in motif_prompt)
    prompt_auto = cg._build_script_prompt(spec8, "jp_school", cg.AUTO_LAYOUT, "story")
    check("自动节奏 prompt 含逐页计划", "逐页计划" in prompt_auto and "第 8 页：L4" in prompt_auto)
    check("自动节奏 prompt 含节拍", "节拍：钩子" in prompt_auto and "节拍：收束" in prompt_auto)
    prompt_fixed = cg._build_script_prompt(spec8, "jp_school", "L2", "story")
    check("固定排版 prompt 写死 3 格", "每页必须正好 3 格" in prompt_fixed)
    check("固定排版 prompt 不带逐页计划", "逐页计划" not in prompt_fixed)

    print(f"\n=== COMIC TEST: {len(PASS)} passed, {len(FAIL)} failed ===")
    if FAIL:
        print("FAILED:", FAIL)
        sys.exit(1)


if __name__ == "__main__":
    main()
