# -*- coding: utf-8 -*-
"""小组项目空间（方向五 MVP）。

项目 / 成员权限 / 共享条目 / 讨论 / 任务 / 成果版本 / 活动流。
MVP 不做实时共同编辑与审批流；AI 只提炼建议，不自动指派、不自动改任务。
"""
import asyncio
import json
import re
from datetime import date, datetime, timedelta, timezone
from typing import Any, List, Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from agents.llm_client import call_llm
from config import settings
from logging_config import logger
from services.supabase import get_supabase_service_headers
from utils.auth_middleware import get_current_user, verify_user_match

router = APIRouter(prefix="/projects", tags=["小组项目"])

ROLES = {"owner", "editor", "viewer"}
TASK_STATUS = {"todo", "doing", "done"}


class ProjectIn(BaseModel):
    name: str
    course: str = ""
    goal: str = ""
    start_at: Optional[str] = None
    end_at: Optional[str] = None
    template_key: str = ""
    creation_mode: str = "template"  # template / ai
    deliverable: str = ""


class ProjectPatch(BaseModel):
    name: Optional[str] = None
    course: Optional[str] = None
    goal: Optional[str] = None
    start_at: Optional[str] = None
    end_at: Optional[str] = None
    status: Optional[str] = None


class MemberIn(BaseModel):
    user_id: str
    role: str = "editor"


class ItemIn(BaseModel):
    type: str
    ref_id: str = ""
    title: str = ""
    snapshot: dict = Field(default_factory=dict)


class CommentIn(BaseModel):
    content: str
    item_id: Optional[str] = None
    parent_id: Optional[str] = None


class TaskIn(BaseModel):
    title: str
    assignee: Optional[str] = None
    due_at: Optional[str] = None
    source_comment_id: Optional[str] = None


class TaskPatch(BaseModel):
    title: Optional[str] = None
    assignee: Optional[str] = None
    due_at: Optional[str] = None
    status: Optional[str] = None


class VersionIn(BaseModel):
    title: str = ""
    content: str = ""
    item_id: Optional[str] = None


def _clean(v: Any, limit: int = 0) -> str:
    s = re.sub(r"\s+", " ", str(v or "")).strip()
    return s[:limit] if limit else s


def _parse_json(text: str) -> Optional[dict]:
    if not text:
        return None
    t = text.strip()
    if t.startswith("```"):
        t = re.sub(r"^```[a-zA-Z]*\s*", "", t)
        t = re.sub(r"\s*```$", "", t)
    m = re.search(r"\{[\s\S]*\}", t)
    if not m:
        return None
    try:
        v = json.loads(m.group())
        return v if isinstance(v, dict) else None
    except Exception:
        return None


async def _db(
    method: str,
    path: str,
    *,
    params: Optional[dict] = None,
    body: Any = None,
    prefer: Optional[str] = None,
) -> httpx.Response:
    headers = get_supabase_service_headers()
    if prefer:
        headers["Prefer"] = prefer
    async with httpx.AsyncClient(timeout=30.0) as client:
        return await client.request(
            method,
            f"{settings.SUPABASE_URL}/rest/v1/{path}",
            headers=headers,
            params=params,
            json=body,
        )


def _missing(res: httpx.Response) -> bool:
    text = (res.text or "").lower()
    return (
        res.status_code == 404
        or "pgrst205" in text
        or "42703" in text
        or ("does not exist" in text)
        or (res.status_code == 400 and ("column" in text or "relation" in text))
    )


def _hint() -> str:
    return "项目表不存在，请先在 Supabase 执行 backend/sql/projects.sql"


def _fail(label: str, res: httpx.Response):
    if _missing(res):
        raise HTTPException(status_code=503, detail=_hint())
    raise HTTPException(status_code=502, detail=f"{label}失败：{res.status_code}")


def _rows(res: httpx.Response) -> List[dict]:
    if res.status_code not in (200, 206):
        _fail("读取项目数据", res)
    return res.json() if res.text else []


async def _role(project_id: str, user_id: str) -> str:
    res = await _db(
        "GET", "project_members",
        params={
            "project_id": f"eq.{project_id}",
            "user_id": f"eq.{user_id}",
            "select": "role",
            "limit": "1",
        },
    )
    rows = _rows(res)
    if not rows:
        raise HTTPException(status_code=403, detail="你不是该项目的成员")
    return str(rows[0].get("role") or "viewer")


def _need(role: str, minimum: str = "editor"):
    rank = {"viewer": 1, "editor": 2, "owner": 3}
    if rank.get(role, 0) < rank[minimum]:
        raise HTTPException(status_code=403, detail="当前角色没有这个操作权限")


async def _activity(project_id: str, actor: str, action: str, target: str = ""):
    try:
        await _db("POST", "project_activity", body={
            "project_id": project_id,
            "actor": actor,
            "action": action,
            "target": target[:200],
        }, prefer="return=minimal")
    except Exception as e:  # noqa: BLE001
        logger.info(f"[projects] 活动写入失败 {project_id}: {e}")


@router.post("")
async def create_project(
    body: ProjectIn,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    name = _clean(body.name, 120)
    if not name:
        raise HTTPException(status_code=400, detail="项目名不能为空")
    row = {
        "owner_id": user_id,
        "name": name,
        "course": _clean(body.course, 120),
        "goal": _clean(body.goal, 1000),
        "start_at": body.start_at or None,
        "end_at": body.end_at or None,
    }
    # Agent 字段需要先执行 project_agent.sql；旧库自动退回基础字段。
    agent_row = {
        **row,
        "template_key": _clean(body.template_key, 60),
        "creation_mode": _clean(body.creation_mode, 20) or "template",
        "deliverable": _clean(body.deliverable, 200),
        "flow_status": "draft",
    }
    res = await _db(
        "POST", "projects", body=agent_row, prefer="return=representation"
    )
    if res.status_code == 400 and _agent_missing(res):
        res = await _db(
            "POST", "projects", body=row, prefer="return=representation"
        )
    if res.status_code not in (200, 201):
        _fail("创建项目", res)
    data = res.json() if res.text else []
    if isinstance(data, list):
        data = data[0] if data else None
    if not data:
        raise HTTPException(status_code=502, detail="创建项目失败：没有返回项目")
    mem = await _db("POST", "project_members", body={
        "project_id": data["id"], "user_id": user_id, "role": "owner",
    }, prefer="return=minimal")
    if mem.status_code not in (200, 201, 204):
        _fail("创建项目成员", mem)
    await _activity(data["id"], user_id, "project_created", name)
    return {"success": True, "project": data}


@router.get("")
async def list_projects(
    user_id: str = Query(...),
    limit: int = Query(50, ge=1, le=100),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    mem = await _db(
        "GET", "project_members",
        params={
            "user_id": f"eq.{user_id}",
            "select": "project_id,role",
            "order": "joined_at.desc",
            "limit": "200",
        },
    )
    rows = _rows(mem)
    if not rows:
        return {"items": []}
    ids = [r["project_id"] for r in rows if r.get("project_id")]
    if not ids:
        return {"items": []}
    res = await _db(
        "GET", "projects",
        params={
            "id": f"in.({','.join(ids)})",
            "select": "*",
            "order": "created_at.desc",
            "limit": str(limit),
        },
    )
    return {"items": _rows(res)}


@router.get("/{project_id}")
async def get_project(
    project_id: str,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    role = await _role(project_id, user_id)
    res = await _db(
        "GET", "projects",
        params={"id": f"eq.{project_id}", "select": "*", "limit": "1"},
    )
    rows = _rows(res)
    if not rows:
        raise HTTPException(status_code=404, detail="项目不存在")
    members = await _db(
        "GET", "project_members",
        params={
            "project_id": f"eq.{project_id}",
            "select": "*",
            "order": "joined_at.asc",
            "limit": "200",
        },
    )
    activity = await _db(
        "GET", "project_activity",
        params={
            "project_id": f"eq.{project_id}",
            "select": "*",
            "order": "created_at.desc",
            "limit": "30",
        },
    )
    return {
        "project": rows[0],
        "role": role,
        "members": _rows(members),
        "activity": _rows(activity),
    }


@router.patch("/{project_id}")
async def patch_project(
    project_id: str,
    body: ProjectPatch,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    role = await _role(project_id, user_id)
    _need(role, "editor")
    updates: dict = {}
    for k in ("name", "course", "goal", "start_at", "end_at", "status"):
        v = getattr(body, k)
        if v is not None:
            updates[k] = _clean(v, 120 if k in ("name", "course") else 1000)
    if not updates:
        raise HTTPException(status_code=400, detail="没有要更新的字段")
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    res = await _db(
        "PATCH", "projects",
        params={"id": f"eq.{project_id}"},
        body=updates,
        prefer="return=representation",
    )
    if res.status_code not in (200, 201):
        _fail("更新项目", res)
    data = res.json() if res.text else []
    if isinstance(data, list):
        data = data[0] if data else None
    await _activity(project_id, user_id, "project_updated", ",".join(updates.keys()))
    return {"success": True, "project": data}


@router.delete("/{project_id}")
async def delete_project(
    project_id: str,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    role = await _role(project_id, user_id)
    if role != "owner":
        raise HTTPException(status_code=403, detail="只有 owner 能删除项目")
    res = await _db("DELETE", "projects", params={"id": f"eq.{project_id}"})
    if res.status_code not in (200, 204):
        _fail("删除项目", res)
    return {"success": True}


@router.post("/{project_id}/members")
async def add_member(
    project_id: str,
    body: MemberIn,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    role = await _role(project_id, user_id)
    if role != "owner":
        raise HTTPException(status_code=403, detail="只有 owner 能添加成员")
    target = _clean(body.user_id, 64)
    if not target:
        raise HTTPException(status_code=400, detail="成员 user_id 不能为空")
    if body.role not in ROLES:
        raise HTTPException(status_code=400, detail="角色只能是 owner / editor / viewer")
    res = await _db("POST", "project_members", body={
        "project_id": project_id, "user_id": target, "role": body.role,
    }, prefer="return=representation")
    if res.status_code not in (200, 201):
        _fail("添加成员", res)
    data = res.json() if res.text else []
    if isinstance(data, list):
        data = data[0] if data else None
    await _activity(project_id, user_id, "member_added", target)
    return {"success": True, "member": data}


@router.get("/{project_id}/members")
async def list_members(
    project_id: str,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    await _role(project_id, user_id)
    res = await _db(
        "GET", "project_members",
        params={
            "project_id": f"eq.{project_id}",
            "select": "*",
            "order": "joined_at.asc",
            "limit": "200",
        },
    )
    return {"items": _rows(res)}


@router.post("/{project_id}/items")
async def add_item(
    project_id: str,
    body: ItemIn,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    role = await _role(project_id, user_id)
    _need(role, "editor")
    if body.type not in ("note", "material", "class_session", "question_set"):
        raise HTTPException(status_code=400, detail="不支持的共享条目类型")
    res = await _db("POST", "project_items", body={
        "project_id": project_id,
        "type": body.type,
        "ref_id": _clean(body.ref_id, 160),
        "title": _clean(body.title, 200),
        "snapshot": body.snapshot or {},
        "created_by": user_id,
    }, prefer="return=representation")
    if res.status_code not in (200, 201):
        _fail("添加共享条目", res)
    data = res.json() if res.text else []
    if isinstance(data, list):
        data = data[0] if data else None
    await _activity(project_id, user_id, "item_added", body.type)
    return {"success": True, "item": data}


@router.get("/{project_id}/items")
async def list_items(
    project_id: str,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    await _role(project_id, user_id)
    res = await _db(
        "GET", "project_items",
        params={
            "project_id": f"eq.{project_id}",
            "select": "*",
            "order": "created_at.desc",
            "limit": "200",
        },
    )
    return {"items": _rows(res)}


@router.post("/{project_id}/comments")
async def add_comment(
    project_id: str,
    body: CommentIn,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    role = await _role(project_id, user_id)
    _need(role, "editor")
    content = _clean(body.content, 4000)
    if not content:
        raise HTTPException(status_code=400, detail="评论不能为空")
    res = await _db("POST", "project_comments", body={
        "project_id": project_id,
        "item_id": body.item_id or None,
        "parent_id": body.parent_id or None,
        "user_id": user_id,
        "content": content,
    }, prefer="return=representation")
    if res.status_code not in (200, 201):
        _fail("添加评论", res)
    data = res.json() if res.text else []
    if isinstance(data, list):
        data = data[0] if data else None
    await _activity(project_id, user_id, "comment_added", content[:80])
    return {"success": True, "comment": data}


@router.get("/{project_id}/comments")
async def list_comments(
    project_id: str,
    user_id: str = Query(...),
    limit: int = Query(200, ge=1, le=500),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    await _role(project_id, user_id)
    res = await _db(
        "GET", "project_comments",
        params={
            "project_id": f"eq.{project_id}",
            "select": "*",
            "order": "created_at.asc",
            "limit": str(limit),
        },
    )
    return {"items": _rows(res)}


@router.post("/{project_id}/tasks")
async def add_task(
    project_id: str,
    body: TaskIn,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    role = await _role(project_id, user_id)
    _need(role, "editor")
    title = _clean(body.title, 200)
    if not title:
        raise HTTPException(status_code=400, detail="任务标题不能为空")
    res = await _db("POST", "project_tasks", body={
        "project_id": project_id,
        "title": title,
        "assignee": body.assignee or None,
        "due_at": body.due_at or None,
        "status": "todo",
        "source_comment_id": body.source_comment_id or None,
        "created_by": user_id,
    }, prefer="return=representation")
    if res.status_code not in (200, 201):
        _fail("创建任务", res)
    data = res.json() if res.text else []
    if isinstance(data, list):
        data = data[0] if data else None
    await _activity(project_id, user_id, "task_added", title)
    return {"success": True, "task": data}


@router.get("/{project_id}/tasks")
async def list_tasks(
    project_id: str,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    await _role(project_id, user_id)
    res = await _db(
        "GET", "project_tasks",
        params={
            "project_id": f"eq.{project_id}",
            "select": "*",
            "order": "created_at.desc",
            "limit": "300",
        },
    )
    return {"items": _rows(res)}


@router.patch("/{project_id}/tasks/{task_id}")
async def patch_task(
    project_id: str,
    task_id: str,
    body: TaskPatch,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    role = await _role(project_id, user_id)
    _need(role, "editor")
    updates: dict = {}
    if body.title is not None:
        updates["title"] = _clean(body.title, 200) or "未命名任务"
    if body.assignee is not None:
        updates["assignee"] = body.assignee or None
    if body.due_at is not None:
        updates["due_at"] = body.due_at or None
    if body.status is not None:
        if body.status not in TASK_STATUS:
            raise HTTPException(status_code=400, detail="任务状态只能是 todo / doing / done")
        updates["status"] = body.status
    if not updates:
        raise HTTPException(status_code=400, detail="没有要更新的字段")
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    res = await _db(
        "PATCH", "project_tasks",
        params={"id": f"eq.{task_id}", "project_id": f"eq.{project_id}"},
        body=updates,
        prefer="return=representation",
    )
    if res.status_code not in (200, 201):
        _fail("更新任务", res)
    data = res.json() if res.text else []
    if isinstance(data, list):
        data = data[0] if data else None
    if not data:
        raise HTTPException(status_code=404, detail="任务不存在")
    await _activity(project_id, user_id, "task_updated", str(data.get("id")))
    return {"success": True, "task": data}


@router.post("/{project_id}/versions")
async def add_version(
    project_id: str,
    body: VersionIn,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    role = await _role(project_id, user_id)
    _need(role, "editor")
    res = await _db("POST", "project_versions", body={
        "project_id": project_id,
        "item_id": body.item_id or None,
        "title": _clean(body.title, 200),
        "content": body.content or "",
        "created_by": user_id,
    }, prefer="return=representation")
    if res.status_code not in (200, 201):
        _fail("保存版本", res)
    data = res.json() if res.text else []
    if isinstance(data, list):
        data = data[0] if data else None
    await _activity(project_id, user_id, "version_added", _clean(body.title, 120))
    return {"success": True, "version": data}


@router.get("/{project_id}/versions")
async def list_versions(
    project_id: str,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    await _role(project_id, user_id)
    res = await _db(
        "GET", "project_versions",
        params={
            "project_id": f"eq.{project_id}",
            "select": "*",
            "order": "created_at.desc",
            "limit": "50",
        },
    )
    return {"items": _rows(res)}


@router.get("/{project_id}/activity")
async def list_activity(
    project_id: str,
    user_id: str = Query(...),
    limit: int = Query(50, ge=1, le=200),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    await _role(project_id, user_id)
    res = await _db(
        "GET", "project_activity",
        params={
            "project_id": f"eq.{project_id}",
            "select": "*",
            "order": "created_at.desc",
            "limit": str(limit),
        },
    )
    return {"items": _rows(res)}


_SUM_PROMPT = """你是小组项目助手。根据讨论评论提炼：
{"summary":"80-150 字进展摘要","decisions":["已决定的事"],"todos":[{"title":"待办","owner":"负责人","due":"截止"}],"open_questions":["还没解决的问题"]}
要求：只使用评论里出现的信息；负责人只能来自评论里出现的名字或 user id；
没有就留空数组；只输出 JSON，不要其他文字。"""


@router.post("/{project_id}/ai/summarize")
async def summarize_project(
    project_id: str,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    await _role(project_id, user_id)
    res = await _db(
        "GET", "project_comments",
        params={
            "project_id": f"eq.{project_id}",
            "select": "user_id,content,created_at",
            "order": "created_at.desc",
            "limit": "100",
        },
    )
    comments = _rows(res)
    if not comments:
        return {
            "summary": "还没有讨论",
            "decisions": [],
            "todos": [],
            "open_questions": [],
            "source_comment_count": 0,
        }
    lines = [
        f"- {c.get('user_id')}: {_clean(c.get('content'), 500)}"
        for c in reversed(comments)
    ]
    fallback = {
        "summary": "最近讨论：" + "；".join(
            _clean(c.get("content"), 80) for c in comments[:3]
        ),
        "decisions": [],
        "todos": [],
        "open_questions": [],
        "source_comment_count": len(comments),
    }
    try:
        raw = await asyncio.to_thread(
            call_llm,
            [
                {"role": "system", "content": "你只输出 JSON，不编造。"},
                {"role": "user", "content": _SUM_PROMPT + "\n\n评论：\n" + "\n".join(lines)},
            ],
            0.2,
            False,
            "project_summary",
        )
        parsed = _parse_json(raw) or {}
        return {
            "summary": _clean(parsed.get("summary") or fallback["summary"], 1000),
            "decisions": [str(x)[:300] for x in (parsed.get("decisions") or [])][:12],
            "todos": [
                {
                    "title": _clean(x.get("title"), 200),
                    "owner": _clean(x.get("owner"), 120),
                    "due": _clean(x.get("due"), 40),
                }
                for x in (parsed.get("todos") or [])
                if isinstance(x, dict) and _clean(x.get("title"))
            ][:12],
            "open_questions": [str(x)[:300] for x in (parsed.get("open_questions") or [])][:12],
            "source_comment_count": len(comments),
        }
    except Exception as e:  # noqa: BLE001
        logger.info(f"[projects] 讨论提炼失败 {project_id}: {e}")
        return fallback


# ============================================================
# Agent 项目协作（2026-12-09 P1）
# 模板 / AI 拆解 / 流程状态 / 任务审核
# ============================================================

PROJECT_TEMPLATES = [
    {
        "key": "survey",
        "name": "社会实践 / 调研",
        "description": "访谈、问卷、拍摄、整理成调研报告",
        "deliverables": ["调研报告", "访谈纪要", "PPT"],
        "stages": ["定义", "调研", "整理", "分析", "报告", "答辩"],
        "task_patterns": ["采集", "整理", "分析", "创作", "验证", "提交"],
        "roles": ["组长", "主问", "记录", "拍摄", "校对", "PPT"],
    },
    {
        "key": "software",
        "name": "课程设计 / 软件开发",
        "description": "需求、设计、编码、测试、文档与演示",
        "deliverables": ["程序", "文档", "演示"],
        "stages": ["需求", "设计", "实现", "测试", "文档", "演示"],
        "task_patterns": ["采集", "实现", "验证", "创作", "提交"],
        "roles": ["组长", "开发", "测试", "文档"],
    },
    {
        "key": "event",
        "name": "活动策划",
        "description": "策划、筹备、宣传、执行与复盘",
        "deliverables": ["策划案", "物料清单", "复盘"],
        "stages": ["策划", "筹备", "宣传", "执行", "复盘"],
        "task_patterns": ["创作", "协作", "采集", "验证"],
        "roles": ["组长", "策划", "物料", "宣传", "执行"],
    },
    {
        "key": "contest",
        "name": "竞赛 / 答辩",
        "description": "作品、材料、PPT 与现场答辩",
        "deliverables": ["作品", "材料", "PPT", "讲稿"],
        "stages": ["选题", "调研", "实现", "实验", "材料", "答辩"],
        "task_patterns": ["采集", "实现", "分析", "创作", "验证", "提交"],
        "roles": ["组长", "实现", "实验", "材料", "答辩"],
    },
    {
        "key": "research",
        "name": "实验 / 科研",
        "description": "实验记录、数据分析与论文写作",
        "deliverables": ["实验记录", "数据", "论文"],
        "stages": ["方案", "实验", "数据", "分析", "写作"],
        "task_patterns": ["采集", "整理", "分析", "验证", "创作"],
        "roles": ["组长", "实验", "数据", "写作"],
    },
    {
        "key": "content",
        "name": "内容创作",
        "description": "文章、海报、视频脚本与发布",
        "deliverables": ["文章 / 海报 / 视频脚本"],
        "stages": ["选题", "素材", "初稿", "设计", "发布"],
        "task_patterns": ["采集", "创作", "验证", "提交"],
        "roles": ["组长", "文案", "设计", "发布"],
    },
    {
        "key": "study",
        "name": "学习 / 备考",
        "description": "诊断、计划、练习、错题与模拟",
        "deliverables": ["学习计划", "错题本", "模拟成绩"],
        "stages": ["诊断", "计划", "练习", "错题", "模拟"],
        "task_patterns": ["整理", "分析", "验证", "协作"],
        "roles": ["组长", "学习委员", "记录"],
    },
    {
        "key": "blank",
        "name": "空白项目",
        "description": "从零自定义",
        "deliverables": [],
        "stages": ["定义", "执行", "审核", "提交"],
        "task_patterns": [],
        "roles": ["组长", "成员"],
    },
]

TASK_TYPES = {"ai", "human", "review", "decision"}
AI_ACTIONS = {
    "summarize", "extract", "outline", "draft",
    "ppt_outline", "poster_copy", "assemble", "verify", "",
}
_TASK_PATTERNS = ["采集", "整理", "分析", "创作", "实现", "验证", "协作", "提交"]

_PLAN_PROMPT = """你是 AI 项目经理。根据项目目标、截止、交付物、成员人数和模板，
把大任务拆成可执行的小任务。只输出 JSON：
{"summary":"一句话理解项目","tasks":[{"title":"任务名","description":"做什么、怎么做","task_type":"ai|human|review|decision","ai_action":"summarize|extract|outline|draft|ppt_outline|poster_copy|verify|","assignee_role":"角色","due_offset_days":2,"depends_on":["前置任务标题"],"deliverable":"产出","acceptance":"验收标准"}]}

规则：
1. 6-12 个任务；一个任务一个明确产出，颗粒度约一个人 0.5-2 天。
2. 物理动作（到场、拍摄、访谈、问卷、实验操作、签字、最终提交）必须 human。
3. 文本整理、摘要、校对、提纲、PPT 逐页、海报文案用 review（AI 打底+人审）；
   低风险纯整理可用 ai。
4. 选题、预算、最终取舍用 decision。
5. depends_on 用任务标题；按执行顺序排。
6. 不要照抄示例项目，按本项目实际类型拆解；模板只是参考。
7. 只输出 JSON，不要其他文字。"""


class AgentPlanIn(BaseModel):
    goal: str = ""
    deadline: Optional[str] = None
    deliverable: str = ""
    template_key: str = ""
    feedback: str = ""
    context_text: str = ""


class FlowIn(BaseModel):
    action: str


class ReviewIn(BaseModel):
    action: str = "approve"  # approve / changes
    note: str = ""
    feedback: str = ""


def _agent_hint() -> str:
    return "项目协作字段不存在，请先在 Supabase 执行 backend/sql/project_agent.sql"


def _agent_missing(res: httpx.Response) -> bool:
    text = (res.text or "").lower()
    return res.status_code == 400 and (
        "pgrst204" in text
        or "42703" in text
        or "does not exist" in text
        or "could not find the" in text
    )


def _agent_fail(label: str, res: httpx.Response):
    logger.error(
        f"[projects] {label} 失败 {res.status_code}: {(res.text or '')[:800]}"
    )
    if _agent_missing(res) or res.status_code in (404, 406):
        raise HTTPException(status_code=503, detail=_agent_hint())
    raise HTTPException(status_code=502, detail=f"{label}失败：{res.status_code}")


def _template(key: str) -> Optional[dict]:
    for t in PROJECT_TEMPLATES:
        if t["key"] == key:
            return t
    return None


def _fallback_plan(goal: str, deliverable: str) -> dict:
    d = deliverable or "项目成果"
    return {
        "summary": f"围绕「{goal or '项目目标'}」完成 {d}",
        "tasks": [
            {"title": "明确目标与分工", "description": "确认交付物、成员与截止时间",
             "task_type": "decision", "ai_action": "", "assignee_role": "组长",
             "due_offset_days": 0, "depends_on": [], "deliverable": "项目计划",
             "acceptance": "目标、分工、截止明确"},
            {"title": "收集资料与素材", "description": "按项目需要收集资料、照片或数据",
             "task_type": "human", "ai_action": "", "assignee_role": "成员",
             "due_offset_days": 2, "depends_on": ["明确目标与分工"],
             "deliverable": "素材清单", "acceptance": "素材可读、覆盖主题"},
            {"title": "整理与摘要", "description": "把收集到的材料整理成结构化笔记",
             "task_type": "review", "ai_action": "summarize", "assignee_role": "记录",
             "due_offset_days": 3, "depends_on": ["收集资料与素材"],
             "deliverable": "整理稿", "acceptance": "要点完整、无编造"},
            {"title": "形成初稿", "description": f"根据整理稿起草 {d} 初稿",
             "task_type": "review", "ai_action": "draft", "assignee_role": "创作",
             "due_offset_days": 4, "depends_on": ["整理与摘要"],
             "deliverable": f"{d}初稿", "acceptance": "结构完整、可审核"},
            {"title": "校对与事实核查", "description": "检查数据、引用、错别字与一致性",
             "task_type": "review", "ai_action": "verify", "assignee_role": "校对",
             "due_offset_days": 5, "depends_on": ["形成初稿"],
             "deliverable": "校对稿", "acceptance": "无事实错误与明显语病"},
            {"title": "最终审核与提交", "description": "负责人确认最终文件并提交",
             "task_type": "human", "ai_action": "", "assignee_role": "组长",
             "due_offset_days": 6, "depends_on": ["校对与事实核查"],
             "deliverable": "最终文件", "acceptance": "符合提交要求"},
        ],
    }


def _normalize_plan(parsed: dict, fallback: dict) -> dict:
    raw_tasks = parsed.get("tasks") if isinstance(parsed, dict) else None
    if not isinstance(raw_tasks, list):
        return fallback
    tasks = []
    for t in raw_tasks[:16]:
        if not isinstance(t, dict):
            continue
        title = _clean(t.get("title"), 120)
        if not title:
            continue
        task_type = _clean(t.get("task_type"), 20) or "human"
        if task_type not in TASK_TYPES:
            task_type = "human"
        action = _clean(t.get("ai_action"), 40)
        if action not in AI_ACTIONS:
            action = ""
        if task_type == "human" or task_type == "decision":
            action = ""
        offset = t.get("due_offset_days")
        try:
            offset = max(0, min(60, int(offset)))
        except Exception:
            offset = 1
        deps = t.get("depends_on") or []
        tasks.append({
            "title": title,
            "description": _clean(t.get("description"), 1000),
            "task_type": task_type,
            "ai_action": action,
            "assignee_role": _clean(t.get("assignee_role"), 40),
            "due_offset_days": offset,
            "depends_on": [_clean(x, 120) for x in deps if _clean(x)][:8],
            "deliverable": _clean(t.get("deliverable"), 200),
            "acceptance": _clean(t.get("acceptance"), 300),
        })
    if len(tasks) < 2:
        return fallback
    return {
        "summary": _clean(parsed.get("summary"), 300) or fallback["summary"],
        "tasks": tasks,
    }


async def _make_plan(
    goal: str,
    deadline: str,
    deliverable: str,
    template: Optional[dict],
    members: int,
    feedback: str,
    context_text: str = "",
) -> dict:
    fallback = _fallback_plan(goal, deliverable)
    template_info = ""
    if template:
        template_info = (
            f"\n项目模板：{template['name']}；阶段：{' / '.join(template['stages'])}；"
            f"交付物：{'、'.join(template['deliverables']) or '自定义'}；"
            f"任务模式：{'、'.join(template['task_patterns']) or '自定义'}；"
            f"角色：{'、'.join(template['roles'])}"
        )
    prompt = (
        _PLAN_PROMPT
        + f"\n\n项目目标：{goal or '未填写'}"
        + f"\n截止：{deadline or '未填写'}"
        + f"\n交付物：{deliverable or '未填写'}"
        + f"\n成员人数：{members}"
        + f"\n可用任务模式：{'、'.join(_TASK_PATTERNS)}"
        + template_info
    )
    if context_text:
        prompt += "\n\n项目参考资料（节选，可作为拆解依据）：\n" + context_text
    if feedback:
        prompt += "\n\n上一版计划的修改意见：\n" + feedback
    try:
        raw = await asyncio.to_thread(
            call_llm,
            [
                {"role": "system", "content": "你是严谨的 AI 项目经理，只输出 JSON。"},
                {"role": "user", "content": prompt},
            ],
            0.3,
            False,
            "project_plan",
        )
        parsed = _parse_json(raw) or {}
        return _normalize_plan(parsed, fallback)
    except Exception as e:  # noqa: BLE001
        logger.info(f"[projects] AI 拆解失败: {e}")
        return fallback


def _assignee_list(rows: List[dict]) -> List[str]:
    out = []
    for m in rows:
        if m.get("role") == "viewer":
            continue
        uid = _clean(m.get("user_id"), 64)
        if uid and uid not in out:
            out.append(uid)
    return out


@router.get("/templates/list")
async def project_templates():
    return {"items": PROJECT_TEMPLATES}


@router.post("/{project_id}/ai/plan")
async def ai_plan(
    project_id: str,
    body: AgentPlanIn,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    role = await _role(project_id, user_id)
    _need(role, "editor")

    pres = await _db(
        "GET", "projects",
        params={"id": f"eq.{project_id}", "select": "*", "limit": "1"},
    )
    rows = _rows(pres)
    if not rows:
        raise HTTPException(status_code=404, detail="项目不存在")
    project = rows[0]
    mres = await _db(
        "GET", "project_members",
        params={"project_id": f"eq.{project_id}", "select": "user_id,role"},
    )
    members = _assignee_list(_rows(mres)) or [_clean(project.get("owner_id"))]
    member_count = max(1, len(members))

    goal = _clean(body.goal or project.get("goal"), 1000)
    deadline = (
        _clean(body.deadline, 40)
        or _clean(project.get("end_at"), 40)
        or (date.today() + timedelta(days=7)).isoformat()
    )
    deliverable = _clean(body.deliverable or project.get("deliverable"), 200)
    template = _template(_clean(body.template_key, 60))
    # 文件理解：优先用客户端解析好的正文；否则读项目里已挂的资料快照。
    context_text = _clean(body.context_text, 6000)
    if not context_text:
        ires = await _db(
            "GET", "project_items",
            params={
                "project_id": f"eq.{project_id}",
                "select": "title,snapshot",
                "order": "created_at.asc",
                "limit": "8",
            },
        )
        parts = []
        for item in _rows(ires):
            snap = item.get("snapshot") or {}
            text = snap.get("text") if isinstance(snap, dict) else ""
            if _clean(text):
                parts.append(
                    f"[{_clean(item.get('title'), 80)}]\n{_clean(text, 1500)}"
                )
        context_text = "\n\n".join(parts)[:6000]
    plan = await _make_plan(
        goal,
        deadline,
        deliverable,
        template,
        member_count,
        body.feedback,
        context_text,
    )

    # 版本号
    vres = await _db(
        "GET", "project_plan_versions",
        params={
            "project_id": f"eq.{project_id}",
            "select": "version",
            "order": "version.desc",
            "limit": "1",
        },
    )
    if _agent_missing(vres):
        raise HTTPException(status_code=503, detail=_agent_hint())
    vrows = _rows(vres)
    version = (int(vrows[0].get("version") or 0) + 1) if vrows else 1

    try:
        base = date.fromisoformat(deadline[:10])
    except Exception:
        base = date.today() + timedelta(days=7)
    tasks = plan["tasks"]
    max_offset = max((t["due_offset_days"] for t in tasks), default=0) or 1

    # 删除旧任务，重新生成（计划版本保留在 project_plan_versions）
    dres = await _db(
        "DELETE", "project_tasks", params={"project_id": f"eq.{project_id}"}
    )
    if dres.status_code not in (200, 204):
        _agent_fail("清理旧任务", dres)

    human_idx = 0
    task_rows = []
    for i, t in enumerate(tasks):
        ttype = t["task_type"]
        assignee = None
        if ttype in ("human", "review", "decision"):
            assignee = members[human_idx % len(members)]
            human_idx += 1
        due = base - timedelta(days=max(0, max_offset - t["due_offset_days"]))
        task_rows.append({
            "project_id": project_id,
            "title": t["title"],
            "description": t["description"],
            "task_type": ttype,
            "ai_action": t["ai_action"] or None,
            "assignee": assignee,
            "due_at": due.isoformat(),
            "status": "todo",
            "review_status": "none",
            "depends_on": t["depends_on"],
            "deliverable": t["deliverable"],
            "acceptance": t["acceptance"],
            "sort_order": i,
            "plan_version": version,
            "created_by": user_id,
        })
    ires = await _db(
        "POST", "project_tasks",
        body=task_rows,
        prefer="return=representation",
    )
    if ires.status_code not in (200, 201):
        _agent_fail("写入任务", ires)

    await _db(
        "POST", "project_plan_versions",
        body={
            "project_id": project_id,
            "version": version,
            "goal": goal,
            "deadline": deadline[:10],
            "deliverable": deliverable,
            "template_key": (template or {}).get("key", ""),
            "feedback": _clean(body.feedback, 2000),
            "tasks": tasks,
            "created_by": user_id,
        },
        prefer="return=minimal",
    )
    await _db(
        "PATCH", "projects",
        params={"id": f"eq.{project_id}"},
        body={
            "flow_status": "plan_review",
            "goal": goal,
            "deliverable": deliverable,
            "template_key": (template or {}).get("key", ""),
        },
        prefer="return=minimal",
    )
    created = ires.json() if ires.text else []
    await _activity(project_id, user_id, "plan_generated", f"v{version}")
    return {
        "success": True,
        "plan_version": version,
        "summary": plan["summary"],
        "tasks": created,
        "flow_status": "plan_review",
    }


@router.get("/{project_id}/flow")
async def get_flow(
    project_id: str,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    await _role(project_id, user_id)
    pres = await _db(
        "GET", "projects",
        params={"id": f"eq.{project_id}", "select": "*", "limit": "1"},
    )
    rows = _rows(pres)
    if not rows:
        raise HTTPException(status_code=404, detail="项目不存在")
    project = rows[0]
    tres = await _db(
        "GET", "project_tasks",
        params={
            "project_id": f"eq.{project_id}",
            "select": "status,task_type,review_status",
            "limit": "500",
        },
    )
    tasks = _rows(tres)
    total = len(tasks)
    done = sum(1 for t in tasks if t.get("status") == "done")
    pending_review = sum(
        1 for t in tasks if t.get("review_status") == "pending_review"
    )
    changes = sum(
        1 for t in tasks if t.get("review_status") == "changes_requested"
    )
    flow = _clean(project.get("flow_status"), 30) or "draft"
    if not tasks and flow in ("", "draft"):
        flow = "planning"
    gates = {
        "g1_plan": total > 0,
        "g2_pending": pending_review + changes,
        "g3_final": flow in ("assembling", "final_review", "completed"),
    }
    next_action = {
        "draft": "生成 AI 计划",
        "planning": "生成 AI 计划",
        "plan_review": "审核计划并派发",
        "ready": "开始执行",
        "in_progress": "执行任务 / 审核产出",
        "assembling": "汇总成果",
        "final_review": "最终审核",
        "completed": "已提交",
    }.get(flow, "继续")
    return {
        "success": True,
        "flow_status": flow,
        "stage": flow,
        "counts": {
            "total": total,
            "done": done,
            "pending_review": pending_review,
            "changes_requested": changes,
        },
        "gates": gates,
        "next_action": next_action,
    }


@router.post("/{project_id}/flow/transition")
async def transition_flow(
    project_id: str,
    body: FlowIn,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    role = await _role(project_id, user_id)
    _need(role, "editor")
    action = _clean(body.action, 30)
    mapping = {
        "dispatch": "in_progress",
        "approve_plan": "in_progress",
        "replan": "planning",
        "assemble": "assembling",
        "final_review": "final_review",
        "submit": "completed",
    }
    if action not in mapping:
        raise HTTPException(status_code=400, detail="未知流程动作")
    body = {"flow_status": mapping[action]}
    if action == "submit":
        body["status"] = "completed"
    elif action == "dispatch":
        body["status"] = "active"
    res = await _db(
        "PATCH", "projects",
        params={"id": f"eq.{project_id}"},
        body=body,
        prefer="return=representation",
    )
    if res.status_code not in (200, 201):
        _agent_fail("更新流程", res)
    await _activity(project_id, user_id, f"flow_{action}", mapping[action])
    data = res.json() if res.text else []
    if isinstance(data, list):
        data = data[0] if data else None
    return {"success": True, "flow_status": mapping[action], "project": data}


@router.post("/{project_id}/tasks/{task_id}/review")
async def review_task(
    project_id: str,
    task_id: str,
    body: ReviewIn,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    role = await _role(project_id, user_id)
    _need(role, "editor")
    action = _clean(body.action, 20) or "approve"
    if action not in ("approve", "changes"):
        raise HTTPException(status_code=400, detail="审核动作只能是 approve / changes")
    updates = {
        "review_status": "approved" if action == "approve" else "changes_requested",
        "review_note": _clean(body.note, 2000),
        "review_feedback": _clean(body.feedback, 2000),
        "reviewer": user_id,
        "status": "done" if action == "approve" else "doing",
    }
    res = await _db(
        "PATCH", "project_tasks",
        params={"id": f"eq.{task_id}", "project_id": f"eq.{project_id}"},
        body=updates,
        prefer="return=representation",
    )
    if res.status_code not in (200, 201):
        _agent_fail("审核任务", res)
    data = res.json() if res.text else []
    if isinstance(data, list):
        data = data[0] if data else None
    await _activity(project_id, user_id, f"task_review_{action}", task_id)
    return {"success": True, "task": data}


@router.post("/{project_id}/tasks/{task_id}/ai-run")
async def run_task_ai(
    project_id: str,
    task_id: str,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    role = await _role(project_id, user_id)
    _need(role, "editor")
    tres = await _db(
        "GET", "project_tasks",
        params={
            "id": f"eq.{task_id}",
            "project_id": f"eq.{project_id}",
            "select": "*",
            "limit": "1",
        },
    )
    rows = _rows(tres)
    if not rows:
        raise HTTPException(status_code=404, detail="任务不存在")
    task = rows[0]
    if task.get("task_type") in ("human", "decision"):
        raise HTTPException(status_code=400, detail="人工任务不能由 AI 执行")
    pres = await _db(
        "GET", "projects",
        params={"id": f"eq.{project_id}", "select": "goal,deliverable", "limit": "1"},
    )
    project = (_rows(pres) or [{}])[0]
    ires = await _db(
        "GET", "project_items",
        params={
            "project_id": f"eq.{project_id}",
            "select": "title,snapshot",
            "order": "created_at.asc",
            "limit": "8",
        },
    )
    parts = []
    for item in _rows(ires):
        snap = item.get("snapshot") or {}
        text = snap.get("text") if isinstance(snap, dict) else ""
        if _clean(text):
            parts.append(
                f"[{_clean(item.get('title'), 80)}]\n{_clean(text, 1500)}"
            )
    context_text = "\n\n".join(parts)[:6000]
    prompt = (
        "你在协助一个学生项目。根据项目目标、任务说明和参考资料，产出一份可直接审核的草稿。\n"
        f"项目目标：{project.get('goal') or ''}\n"
        f"交付物：{project.get('deliverable') or ''}\n"
        f"任务：{task.get('title')}\n"
        f"说明：{task.get('description') or ''}\n"
        f"验收：{task.get('acceptance') or ''}\n"
        f"上一轮修改意见：{task.get('review_feedback') or '无'}\n"
        + (f"\n参考资料（节选）：\n{context_text}\n" if context_text else "")
        + "只输出草稿正文，不要解释过程。"
    )
    try:
        text = await asyncio.to_thread(
            call_llm,
            [
                {"role": "system", "content": "你是严谨的项目助理，不编造事实。"},
                {"role": "user", "content": prompt},
            ],
            0.3,
            False,
            "project_task",
        )
    except Exception as e:  # noqa: BLE001
        logger.info(f"[projects] 任务生成失败 {task_id}: {e}")
        raise HTTPException(status_code=503, detail="AI 暂不可用，请稍后重试")
    res = await _db(
        "PATCH", "project_tasks",
        params={"id": f"eq.{task_id}", "project_id": f"eq.{project_id}"},
        body={
            "output_json": {"text": (text or "").strip()},
            "review_status": "pending_review",
            "status": "doing",
            "ai_run_id": _clean(task.get("id"), 64),
        },
        prefer="return=representation",
    )
    if res.status_code not in (200, 201):
        _agent_fail("保存 AI 草稿", res)
    data = res.json() if res.text else []
    if isinstance(data, list):
        data = data[0] if data else None
    await _activity(project_id, user_id, "task_ai_run", task_id)
    return {"success": True, "task": data, "text": (text or "").strip()}


@router.post("/{project_id}/assemble")
async def assemble_project(
    project_id: str,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    role = await _role(project_id, user_id)
    _need(role, "editor")
    tres = await _db(
        "GET", "project_tasks",
        params={
            "project_id": f"eq.{project_id}",
            "select": "title,deliverable,output_json,review_status",
            "order": "sort_order.asc",
            "limit": "200",
        },
    )
    tasks = [
        t for t in _rows(tres)
        if t.get("review_status") == "approved"
        and isinstance(t.get("output_json"), dict)
        and _clean((t.get("output_json") or {}).get("text"))
    ]
    if not tasks:
        raise HTTPException(status_code=409, detail="还没有审核通过的产出")
    parts = []
    for i, t in enumerate(tasks, 1):
        text = _clean((t.get("output_json") or {}).get("text"), 6000)
        parts.append(f"## {i}. {t.get('title')}\n{text}")
    body = "\n\n".join(parts)
    pres = await _db(
        "GET", "projects",
        params={"id": f"eq.{project_id}", "select": "name,goal,deliverable", "limit": "1"},
    )
    project = (_rows(pres) or [{}])[0]
    prompt = (
        "把下面已审核的项目产出汇总成一份交付物初稿。保留事实，不要编造。\n"
        f"项目：{project.get('name') or ''}\n目标：{project.get('goal') or ''}\n"
        f"交付物：{project.get('deliverable') or '项目成果'}\n\n{body}"
    )
    try:
        content = await asyncio.to_thread(
            call_llm,
            [
                {"role": "system", "content": "你是严谨的项目汇总助手，只输出正文。"},
                {"role": "user", "content": prompt},
            ],
            0.3,
            False,
            "project_assemble",
        )
    except Exception:  # noqa: BLE001
        content = body
    res = await _db(
        "POST", "project_versions",
        body={
            "project_id": project_id,
            "title": f"AI 汇总初稿 · {datetime.now().strftime('%m-%d %H:%M')}",
            "content": (content or body)[:20000],
            "created_by": user_id,
        },
        prefer="return=representation",
    )
    if res.status_code not in (200, 201):
        _agent_fail("保存汇总", res)
    await _db(
        "PATCH", "projects",
        params={"id": f"eq.{project_id}"},
        body={"flow_status": "final_review"},
        prefer="return=minimal",
    )
    await _activity(project_id, user_id, "assemble", "AI 汇总")
    data = res.json() if res.text else []
    if isinstance(data, list):
        data = data[0] if data else None
    return {"success": True, "version": data, "flow_status": "final_review"}
