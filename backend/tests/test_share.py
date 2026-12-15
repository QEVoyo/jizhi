# -*- coding: utf-8 -*-
"""分享链接接口测试（2026-12-11）。

不连真库：用内存 store 替换 services.supabase.db 的 select/insert/update，
覆盖创建、公开读取、脱敏、过期、撤销、题集 / 笔记 / 漫画 / 视频与缺表 503。
"""
from __future__ import annotations

import io
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient

from routers import share
from services import comic_gen, comic_series

PASS = 0
FAIL = 0


def check(name, ok, detail=""):
    global PASS, FAIL
    if ok:
        PASS += 1
        print(f"  ✓ {name}")
    else:
        FAIL += 1
        print(f"  ✗ {name}  {detail}")


def _resp(status=200, data=None, text=""):
    if text:
        return httpx.Response(status, text=text)
    return httpx.Response(status, json=data if data is not None else [])


class Store:
    def __init__(self):
        self.rows = {
            "share_links": [],
            "questions": [],
            "question_sets": [],
            "class_sessions": [],
            "video_library": [],
        }

    def find(self, table, eq=None, in_=None):
        rows = list(self.rows.get(table, []))
        eq = eq or {}
        if eq:
            rows = [
                r for r in rows
                if all(str(r.get(k)) == str(v) for k, v in eq.items())
            ]
        if in_:
            ids = set(map(str, in_.get("id", [])))
            rows = [r for r in rows if str(r.get("id")) in ids]
        return rows


STORE = Store()


async def fake_select(table, *, eq=None, select="*", order=None, limit=None,
                      offset=None, or_=None, in_=None, use_service_role=False):
    if STORE.rows.get("__missing__") and table == "share_links":
        return _resp(404, {"code": "PGRST205"}, "PGRST205 share_links")
    return _resp(200, STORE.find(table, eq=eq, in_=in_))


async def fake_insert(table, data, *, use_service_role=False):
    if STORE.rows.get("__missing__") and table == "share_links":
        return _resp(404, {"code": "PGRST205"}, "PGRST205 share_links")
    STORE.rows.setdefault(table, []).append(dict(data))
    return _resp(201, [data])


async def fake_update(table, *, eq, data, use_service_role=False):
    for row in STORE.find(table, eq=eq):
        row.update(data)
    return _resp(204, [])


share.db.select = fake_select
share.db.insert = fake_insert
share.db.update = fake_update

USER = "11111111-1111-1111-1111-111111111111"
app = FastAPI()
app.include_router(share.router)
app.dependency_overrides[share.get_current_user] = lambda: USER
share.verify_user_match = lambda *_a, **_k: None
client = TestClient(app)


def _create(type_, target_id):
    return client.post(
        f"/share/links?user_id={USER}",
        json={"type": type_, "target_id": target_id},
    )


print("A. 题目分享：创建 / 公开读取 / 脱敏 / 浏览计数")
qid = str(uuid.uuid4())
STORE.rows["questions"].append({
    "id": qid,
    "user_id": USER,
    "title": "傅里叶变换把信号拆成什么？",
    "question_type": "choice",
    "options": {"A": "频率", "B": "时间"},
    "answer": "A",
    "explanation": "频域视角。",
    "category": "数学",
    "normalized_topic": "傅里叶变换",
    "difficulty_score": 5,
    "mastery_score": 88,
    "is_mistake": True,
})
r = _create("question", qid)
body = r.json()
check("创建 HTTP 200", r.status_code == 200, str(r.status_code))
token = body.get("token", "")
check("返回 token 与 url", bool(token) and body.get("url", "").endswith(f"/s/{token}"), str(body))
pub = client.get(f"/share/{token}")
pb = pub.json()
check("公开读取 200", pub.status_code == 200, str(pub.status_code))
check("公开内容带题目", pb.get("content", {}).get("title") == "傅里叶变换把信号拆成什么？", str(pb))
check("不返回 user_id / 掌握度 / 错题",
      "user_id" not in pb.get("content", {})
      and "mastery_score" not in pb.get("content", {})
      and "is_mistake" not in pb.get("content", {}), str(pb.get("content")))
check("下载地址存在", pb.get("app", {}).get("android", "").endswith("/download/JIZHI-android.apk"),
      str(pb.get("app")))
check("浏览计数 200", client.post(f"/share/{token}/view").status_code == 200)

print("B. 过期 / 撤销")
row = STORE.rows["share_links"][0]
row["expires_at"] = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
check("过期后 404", client.get(f"/share/{token}").status_code == 404)
row["expires_at"] = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
check("恢复后 200", client.get(f"/share/{token}").status_code == 200)
check("撤销 200", client.delete(f"/share/links/{row['id']}?user_id={USER}").status_code == 200)
check("撤销后 404", client.get(f"/share/{token}").status_code == 404)

print("C. 课堂笔记：只分享摘要，不带转写 / 页面图")
sid = str(uuid.uuid4())
STORE.rows["class_sessions"].append({
    "id": sid,
    "user_id": USER,
    "title": "线性代数第 3 讲",
    "course_name": "线性代数",
    "created_at": "2026-12-11T10:00:00+00:00",
    "notes": {
        "summary": "本课讲傅里叶变换。",
        "outline": ["定义", "频域"],
        "knowledge_points": [{"name": "傅里叶变换", "category": "数学"}],
        "todos": ["复习频域"],
    },
    "transcript": [{"text": "这是不应公开的转写"}],
    "slides": [{"image_url": "data:image/png;base64,xxx"}],
})
r = _create("classroom_note", sid)
check("笔记分享 200", r.status_code == 200, str(r.status_code))
pb = client.get(f"/share/{r.json()['token']}").json()
text = str(pb)
check("笔记带摘要", pb.get("content", {}).get("summary") == "本课讲傅里叶变换。", text)
check("笔记不含转写 / 图片 / user_id",
      "不应公开的转写" not in text
      and "data:image" not in text
      and "user_id" not in pb.get("content", {}), text)

print("D. 题集：带题目与题量，不暴露 user_id")
set_id = str(uuid.uuid4())
q2 = str(uuid.uuid4())
STORE.rows["questions"].append({
    "id": q2, "user_id": USER, "title": "频域是什么？",
    "question_type": "choice", "options": {"A": "频率视角", "B": "时间视角"},
    "answer": "A", "explanation": "略", "difficulty_score": 4,
    "normalized_topic": "频域", "mastery_score": 0,
})
STORE.rows["question_sets"].append({
    "id": set_id, "user_id": USER, "name": "随堂记录 · 线性代数",
    "description": "按课堂知识点生成", "question_ids": [q2],
})
r = _create("question_set", set_id)
check("题集分享 200", r.status_code == 200, str(r.status_code))
pb = client.get(f"/share/{r.json()['token']}").json()
c = pb.get("content", {})
check("题集题量与题目", c.get("question_count") == 1 and len(c.get("questions") or []) == 1, str(c))
check("题集不暴露 user_id", "user_id" not in str(c), str(c))

print("E. 漫画书 / 漫画节 / 视频")

book_id = str(uuid.uuid4())
sec_id = str(uuid.uuid4())


async def fake_book(_book_id):
    return {
        "id": book_id, "title": "三单变化漫画", "knowledge_name": "三单变化",
        "subject": "英语", "status": "ready", "page_count": 2,
        "pages": [{"page": 1, "rows": [[0]], "panels": [{"image_url": "https://x/1.webp"}]}],
        "knowledge_card": {"title": "三单", "points": ["加 s"]},
        "requester_id": USER, "model": "secret-model",
    }


async def fake_section(_sid):
    return {
        "id": sec_id, "title": "近义词大对决", "status": "ready",
        "page_count": 1, "pages": [{"page": 1, "rows": [[0]], "panels": []}],
        "knowledge_card": {}, "kind": "section", "section_no": 1,
        "chapter": {"title": "第 1 章", "backdrop_url": "https://x/bg.webp"},
        "series": {"title": "四级冒险图鉴", "cover_url": "https://x/cover.webp"},
    }


comic_gen.get_book = fake_book
comic_series.section_detail = fake_section
r = _create("comic_book", book_id)
check("漫画书分享 200", r.status_code == 200, str(r.status_code))
pb = client.get(f"/share/{r.json()['token']}").json()
check("漫画书脱敏", "requester_id" not in str(pb) and "model" not in str(pb), str(pb))
r = _create("comic_section", sec_id)
check("漫画节分享 200", r.status_code == 200, str(r.status_code))
pb = client.get(f"/share/{r.json()['token']}").json()
check("漫画节带章 / 书标题",
      pb.get("content", {}).get("chapter_title") == "第 1 章"
      and pb.get("content", {}).get("series_title") == "四级冒险图鉴", str(pb))

vid = str(uuid.uuid4())
STORE.rows["video_library"].append({
    "id": vid, "title": "傅里叶变换讲解", "knowledge_name": "傅里叶变换",
    "knowledge_key": "math/fourier", "subject": "数学", "angle": "concept",
    "template_key": "classic", "status": "ready",
    "audio_url": "https://x/audio.mp3", "audio_duration": 90,
    "script": {"narration": "讲稿"}, "script_text": "讲稿",
    "author_name": "基智", "owner_user_id": "", "publish_status": "public",
})
r = _create("video", vid)
check("视频分享 200", r.status_code == 200, str(r.status_code))
pb = client.get(f"/share/{r.json()['token']}").json()
check("视频带音轨与讲稿",
      pb.get("content", {}).get("audio_url") == "https://x/audio.mp3"
      and pb.get("content", {}).get("script_text") == "讲稿", str(pb))
check("视频不暴露 owner_user_id", "owner_user_id" not in pb.get("content", {}), str(pb))

print("F. 越权与缺表")
other_q = str(uuid.uuid4())
STORE.rows["questions"].append({"id": other_q, "user_id": "other", "title": "别人的题"})
check("不能分享别人的题", _create("question", other_q).status_code == 403)
check("不支持的非法类型", _create("bad_type", qid).status_code == 400)
STORE.rows["__missing__"] = True
r = _create("question", qid)
check("缺表返回 503 并指向 SQL",
      r.status_code == 503 and "share_links.sql" in r.json().get("detail", ""),
      str(r.status_code))
STORE.rows["__missing__"] = False

print(f"\nPASS {PASS} / {PASS + FAIL}")
raise SystemExit(0 if FAIL == 0 else 1)
