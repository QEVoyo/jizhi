# -*- coding: utf-8 -*-
"""Agent 项目协作 P1 · 模板 / 计划归一化 / 回退。

跑：python tests/test_project_agent.py
不连库、不调真实模型。
"""
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


def main():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from routers import projects

    print("1) 系统模板")
    keys = [t["key"] for t in projects.PROJECT_TEMPLATES]
    check("8 个模板", len(projects.PROJECT_TEMPLATES) == 8, str(len(projects.PROJECT_TEMPLATES)))
    for k in ("survey", "software", "event", "contest", "research", "content", "study", "blank"):
        check(f"模板 {k}", k in keys)

    print("2) 计划归一化")
    parsed = {
        "summary": "测试",
        "tasks": [
            {"title": "拍摄", "task_type": "human", "ai_action": "draft",
             "due_offset_days": 2, "depends_on": ["统筹"]},
            {"title": "整理", "task_type": "review", "ai_action": "summarize",
             "due_offset_days": "3"},
            {"title": "决策", "task_type": "evil", "due_offset_days": 99},
            {"title": "", "task_type": "human"},
        ],
    }
    plan = projects._normalize_plan(parsed, projects._fallback_plan("目标", "报告"))
    tasks = plan["tasks"]
    check("保留 3 个有效任务", len(tasks) == 3, str(len(tasks)))
    check("human 的 ai_action 清空", tasks[0]["ai_action"] == "")
    check("review 保留 summarize", tasks[1]["ai_action"] == "summarize")
    check("非法类型回退 human", tasks[2]["task_type"] == "human")
    check("offset 截断到 60", tasks[2]["due_offset_days"] == 60)
    check("空标题丢弃", all(t["title"] for t in tasks))

    print("3) 回退计划")
    fb = projects._fallback_plan("完成调研", "调研报告")
    check("回退 6 个任务", len(fb["tasks"]) == 6, str(len(fb["tasks"])))
    types = {t["task_type"] for t in fb["tasks"]}
    check("回退含 decision", "decision" in types)
    check("回退含 human", "human" in types)
    check("回退含 review", "review" in types)

    print("4) 模板接口")
    app = FastAPI()
    app.include_router(projects.router)
    client = TestClient(app)
    res = client.get('/projects/templates/list')
    check("GET templates 200", res.status_code == 200, str(res.status_code))
    check("items 数量", len((res.json() or {}).get("items", [])) == 8)

    print(f"\nPASS {len(PASS)} / {len(PASS) + len(FAIL)}")
    if FAIL:
        print("FAIL:", FAIL)
        sys.exit(1)


if __name__ == '__main__':
    main()
