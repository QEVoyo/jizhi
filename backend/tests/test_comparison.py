"""同源运行对比 · 回归测试（2026-12-02）

锁住：
  · run 行 → 对比摘要的字段口径；
  · 验收 verdict 从 verification 取；
  · 长消息截断、缺字段兜底；
  · 按创建时间排序、当前 run 标记、无 id 行被忽略。

跑：python tests/test_comparison.py
"""
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from agents.runtime.comparison import build_comparison, summarize_run

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


def main():
    print('A. 摘要字段')
    run = {
        "id": "run-1", "title": "团队出题", "workflow_key": "question_gen",
        "status": "completed",
        "created_at": "2026-12-02T10:00:00+00:00",
        "finished_at": "2026-12-02T10:00:05+00:00",
        "latency_ms": 5200, "llm_calls": 5, "tokens": 1200,
        "cost": 0.012345678, "confidence": 0.88,
        "verification": {"verdict": "partial"},
        "output": {"message": "落库 2 道"},
        "retry_of": "run-0",
    }
    s = summarize_run(run, "run-1")
    check('id/title/status', s["id"] == "run-1" and s["title"] == "团队出题"
          and s["status"] == "completed")
    check('成本保留 6 位', s["cost"] == 0.012346, str(s["cost"]))
    check('验收结论', s["verdict"] == "partial", s["verdict"])
    check('最终消息', s["message"] == "落库 2 道", s["message"])
    check('is_current', s["is_current"] is True)
    check('retry_of', s["retry_of"] == "run-0")

    print('B. 缺字段与截断')
    empty = summarize_run({"id": "r2"})
    check('缺字段兜底', empty["title"] == "" and empty["status"] == ""
          and empty["cost"] == 0.0 and empty["tokens"] == 0)
    check('没有 verdict 为空', empty["verdict"] == "")
    long = summarize_run({"id": "r3", "output": {"message": "长" * 300}})
    check('消息截到 200 字', len(long["message"]) == 201
          and long["message"].endswith("…"), str(len(long["message"])))
    bad_ver = summarize_run({"id": "r4", "verification": "not-a-dict"})
    check('verification 非 dict 不炸', bad_ver["verdict"] == "")

    print('C. 家族排序与当前标记')
    runs = [
        {"id": "b", "created_at": "2026-12-02T10:10:00+00:00", "status": "failed"},
        {"id": "a", "created_at": "2026-12-02T10:00:00+00:00", "status": "completed"},
        {"id": "", "created_at": "2026-12-02T10:20:00+00:00", "status": "queued"},
        {"id": "c", "created_at": "2026-12-02T10:05:00+00:00", "status": "completed"},
    ]
    data = build_comparison(runs, "b")
    check('忽略无 id 行', data["total"] == 3, str(data["total"]))
    check('按创建时间升序', [i["id"] for i in data["items"]] == ["a", "c", "b"],
          str([i["id"] for i in data["items"]]))
    current = [i for i in data["items"] if i["is_current"]]
    check('当前 run 唯一', len(current) == 1 and current[0]["id"] == "b",
          str(current))
    check('current_id 回传', data["current_id"] == "b")
    check('空输入', build_comparison([], "x") == {
        "current_id": "x", "items": [], "total": 0})

    print('D. 相对当前 run 的差值')
    family = [
        {"id": "old", "created_at": "2026-12-02T10:00:00+00:00",
         "status": "completed", "cost": 0.01, "latency_ms": 4000,
         "tokens": 800, "verification": {"verdict": "pass"}},
        {"id": "cur", "created_at": "2026-12-02T10:05:00+00:00",
         "status": "completed", "cost": 0.03, "latency_ms": 5000,
         "tokens": 1200, "verification": {"verdict": "partial"}},
    ]
    d = build_comparison(family, "cur")
    old = next(i for i in d["items"] if i["id"] == "old")
    cur = next(i for i in d["items"] if i["id"] == "cur")
    check('成本差（旧-当前）', old["delta_cost"] == -0.02, str(old["delta_cost"]))
    check('耗时差', old["delta_latency_ms"] == -1000,
          str(old["delta_latency_ms"]))
    check('tokens 差', old["delta_tokens"] == -400, str(old["delta_tokens"]))
    check('验收变化', old["verdict_changed"] is True)
    check('当前项差值为 0',
          cur["delta_cost"] == 0 and cur["delta_latency_ms"] == 0
          and cur["delta_tokens"] == 0 and cur["verdict_changed"] is False,
          str(cur))
    no_current = build_comparison(family, "nope")
    check('没有当前项时差值为 0',
          all(i["delta_cost"] == 0 and i["verdict_changed"] is False
              for i in no_current["items"]), str(no_current))

    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
