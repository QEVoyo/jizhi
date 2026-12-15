"""
鉴权加固 · 回归测试（2026-10-15）

背景：盘点时发现 video_social.py **全部 17 个端点无鉴权**，身份只认请求体里
自报的 user_id。后果不是"权限粒度粗"，是任何人写一个别人的 id
就能点赞/评论/举报/发布/重试，**甚至删除别人的视频和评论**。
另外还有两个 PII 口（返回任意用户的 email / wechat_openid）和几个匿名可打的
LLM / 沙箱口。

本文件锁四组：

  [A] verify_user_match_logged 的行为：一致放行、不一致 403
  [B] ★ 不一致时**必须留下事件**（灵敏度：证明不是悄悄返回了 403）
  [C] ★ 记事件失败**不能改变**鉴权结果（403 照发）——
      这是它被塞进请求主路径的唯一理由，写反了就是"日志服务一挂全站 403"
  [D] ★ 结构性护栏：扫描 routers/video_social.py，任何**写方法**都必须挂
      get_current_user。这条不是测当前代码，是防以后有人加接口时忘掉。
      公开的只读端点要在 ALLOW_PUBLIC 里显式登记 —— 想放开就得改测试，
      改的时候会被迫想一遍"这个真的该公开吗"。

跑：python tests/test_auth_hardening.py
"""
import asyncio

import logging
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

logging.disable(logging.CRITICAL)

from fastapi import HTTPException

from utils import auth_middleware as am
from utils import security_log as sl

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


# ============================================================
# 故意公开的只读端点 —— 想加新的必须改这里（见文件头 [D]）
# ============================================================
ALLOW_PUBLIC = {
    ("GET", "/square"),               # 广场，游客可浏览
    ("GET", "/subjects"),             # 学科 chips
    ("GET", "/{video_id}/detail"),    # 视频详情
    ("GET", "/{video_id}/interactions"),  # 该视频的互动计数
    ("GET", "/{video_id}/comments"),  # 评论列表
}


async def main():
    captured = []

    async def fake_record(event_type, **kw):
        captured.append((event_type, kw))

    orig_record = sl.record_event
    sl.record_event = fake_record

    try:
        print("\n[A] 一致放行 / 不一致 403")
        raised = None
        try:
            await am.verify_user_match_logged("u-1", "u-1", None, "video.like")
        except Exception as e:
            raised = e
        check("一致时不抛", raised is None, f"抛了 {raised!r}")
        check("一致时不记事件", len(captured) == 0, f"实际记了 {len(captured)} 条")

        raised = None
        try:
            await am.verify_user_match_logged("victim", "attacker", None, "video.like")
        except HTTPException as e:
            raised = e
        check("不一致时抛 HTTPException", isinstance(raised, HTTPException))
        check("状态码是 403", getattr(raised, "status_code", None) == 403,
              f"实际={getattr(raised, 'status_code', None)}")

        print("\n[B] ★ 不一致时必须留下事件（灵敏度）")
        check("确实记了一条", len(captured) == 1, f"实际={len(captured)} 条")
        if captured:
            etype, kw = captured[0]
            check("事件类型是 access.impersonation",
                  etype == sl.EVENT_IMPERSONATION, f"实际={etype}")
            check("严重级是 high", kw.get("severity") == sl.SEVERITY_HIGH,
                  f"实际={kw.get('severity')}")
            check("记的是 token 持有者（受害者才是被冒充方）",
                  kw.get("user_id") == "attacker", f"实际={kw.get('user_id')}")
            d = kw.get("detail", {})
            check("detail 里有自报的 id", d.get("claimed_user_id") == "victim", f"实际={d}")
            check("detail 里有 token 的 id", d.get("token_user_id") == "attacker", f"实际={d}")
            check("detail 里有动作名", d.get("action") == "video.like", f"实际={d}")

        print("\n[C] ★ 记事件失败不能改变鉴权结果")
        captured.clear()

        async def boom(*a, **kw):
            raise RuntimeError("模拟安全事件库不可达")

        sl.record_event = boom
        raised = None
        try:
            await am.verify_user_match_logged("victim", "attacker", None, "video.delete")
        except HTTPException as e:
            raised = e
        except Exception as e:
            raised = e
        check("记事件炸了，仍然抛 403（不是 500）",
              isinstance(raised, HTTPException) and raised.status_code == 403,
              f"实际={raised!r}")
        sl.record_event = fake_record

        print("\n[D] ★ 结构性护栏：video_social 的写方法必须挂 get_current_user")
        path = os.path.join(os.path.dirname(__file__), '..', 'routers', 'video_social.py')
        src = open(path, encoding='utf-8').read()
        blocks = re.split(r'\n@router\.', src)
        unprotected = []
        seen_public = set()
        total = 0
        for b in blocks[1:]:
            m = re.match(r'(\w+)\("([^"]+)"', b)
            if not m:
                continue
            method, route = m.group(1).upper(), m.group(2)
            total += 1
            sig = b.split('):')[0]
            has_auth = 'get_current_user' in sig
            if (method, route) in ALLOW_PUBLIC:
                seen_public.add((method, route))
                if has_auth:
                    check(f"{method} {route} 不该有鉴权（在 ALLOW_PUBLIC 里）", False)
                continue
            if not has_auth:
                unprotected.append(f"{method} {route}")

        check(f"扫到 {total} 个端点", total >= 16, f"实际={total} —— 分割逻辑可能坏了")
        check("没有未受保护的端点", not unprotected,
              f"这些没挂 get_current_user：{unprotected}")
        check("ALLOW_PUBLIC 里的端点都真实存在（没有笔误导致的假放行）",
              seen_public == ALLOW_PUBLIC,
              f"对不上：登记了但没找到 {ALLOW_PUBLIC - seen_public}")

        print("\n[E] 其余已加固端点抽查")
        checks = [
            ("routers/questions.py", "generate_question", "current_user"),
            ("routers/questions.py", "evaluate_answer", "current_user"),
            ("routers/xiaoji.py", "text_to_speech", "_user"),
            ("routers/subject_plan.py", "run_code_endpoint", "_user"),
            ("routers/subject_plan.py", "submit_code", "_user"),
            ("routers/subject_plan.py", "get_questions_by_ids", "_auth_user"),
            ("routers/subject_plan.py", "search_questions", "_auth_user"),
            ("routers/auth.py", "get_profile", "token_user_id"),
            ("routers/auth.py", "get_wechat_user", "token_user_id"),
        ]
        for f, fn, needle in checks:
            full = os.path.join(os.path.dirname(__file__), '..', f)
            body = open(full, encoding='utf-8').read()
            m = re.search(rf'async def {re.escape(fn)}\((.*?)\):', body, re.S)
            ok = bool(m) and needle in m.group(1)
            check(f"{f.split('/')[-1]}::{fn} 挂了 {needle}", ok,
                  "没找到函数或签名里没有该依赖" if not ok else "")

        print("\n[F] 免登录接口（游客流程）必须保住 —— 补鉴权最容易误伤这里")
        # 小程序与 Flutter 都以游客身份调 /subject-plan/syllabi 一套
        sp = open(os.path.join(os.path.dirname(__file__), '..', 'routers', 'subject_plan.py'),
                  encoding='utf-8').read()
        for fn in ("list_syllabi", "get_syllabus_detail", "get_syllabus_questions",
                   "start_diagnosis"):
            m = re.search(rf'async def {re.escape(fn)}\((.*?)\):', sp, re.S)
            if not m:
                check(f"找不到 {fn}（可能改名了，请更新本测试）", False)
                continue
            check(f"{fn} 仍然免登录（游客流程）", 'get_current_user' not in m.group(1),
                  "它被加上了鉴权 —— 小程序/Flutter 的游客浏览会当场断掉")
    finally:
        sl.record_event = orig_record

    print(f"\n{'=' * 46}\n通过 {len(PASS)} 项，失败 {len(FAIL)} 项")
    if FAIL:
        for f in FAIL:
            print(f"  ✗ {f}")
        sys.exit(1)
    print("全部通过")


if __name__ == "__main__":
    asyncio.run(main())
