# -*- coding: utf-8 -*-
"""查看思路冒烟：用真实模型跑一次 /community/xiaoji/reasoning-summary。

用法（本地）：
  python scripts/smoke_xiaoji_reasoning.py --user <真实用户 id>
生产（JWT_SECRET 不同，必须传浏览器 token）：
  python scripts/smoke_xiaoji_reasoning.py --base https://你的域名 --user <uid> --token <JWT>

会消耗 1 次 AI 配额；只打印摘要与简单质量检查，不写库。
"""
import argparse
import sys
import time

import httpx
import jwt as pyjwt

sys.path.insert(0, ".")
from config import settings  # noqa: E402

DEFAULT_QUESTION = "三单变化怎么判断？"
DEFAULT_ANSWER = (
    "看主语是不是第三人称单数。主语是 he/she/it 或单数名词时，"
    "动词一般加 s/es；其他人称用原形。比如 He goes to school，"
    "They go to school。"
)


def local_token(uid: str) -> str:
    return pyjwt.encode(
        {"sub": uid, "exp": int(time.time()) + 1800},
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8001")
    ap.add_argument("--user", required=True)
    ap.add_argument("--token", default="")
    ap.add_argument("--question", default=DEFAULT_QUESTION)
    ap.add_argument("--answer", default=DEFAULT_ANSWER)
    args = ap.parse_args()

    token = args.token or local_token(args.user)
    t0 = time.time()
    try:
        res = httpx.post(
            f"{args.base.rstrip('/')}/community/xiaoji/reasoning-summary",
            json={"question": args.question, "answer": args.answer},
            headers={"Authorization": f"Bearer {token}"},
            timeout=120.0,
        )
    except Exception as e:  # noqa: BLE001
        print(f"FAIL 请求失败: {e}")
        return 1
    elapsed = int((time.time() - t0) * 1000)
    if res.status_code != 200:
        print(f"FAIL HTTP {res.status_code}: {res.text[:300]}")
        return 1

    summary = str(res.json().get("summary") or "")
    print(f"OK {elapsed}ms 长度={len(summary)}")
    print(f"摘要：{summary}")
    if not summary:
        print("FAIL 摘要为空")
        return 1
    if len(summary) > 600:
        print("WARN 摘要超过 600 字（后端应截断）")
    if "```" in summary:
        print("WARN 摘要里仍有 Markdown 围栏")
    if any(x in summary for x in ("思维链", "chain of thought", "首先我需要")):
        print("WARN 可能暴露了原始思维链，请人工检查")
    print("请人工确认：① 2-4 句 ② 没有编造 ③ 适合学生看")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
