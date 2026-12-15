# -*- coding: utf-8 -*-
"""智能体指标冒烟：验证 /agents/metrics 的验收/缓存/降级字段。

用法（本地，默认用 config 的 JWT_SECRET 生成 token）：
  python scripts/smoke_agent_metrics.py --user <真实用户 id>
  python scripts/smoke_agent_metrics.py --user <uid> --base http://127.0.0.1:8001

生产（JWT_SECRET 与本地不同，必须传浏览器里的 token）：
  python scripts/smoke_agent_metrics.py --base https://你的域名 --user <uid> --token <JWT>

只读，不写库。随机 user 也能跑通，但指标会是 0；要给真实 uid 才有数据。
"""
import argparse
import sys
import time
import uuid

import httpx
import jwt as pyjwt

sys.path.insert(0, ".")
from config import settings  # noqa: E402


def local_token(uid: str) -> str:
    return pyjwt.encode(
        {"sub": uid, "exp": int(time.time()) + 1800},
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8001")
    ap.add_argument("--user", default="")
    ap.add_argument("--token", default="")
    ap.add_argument("--days", type=int, default=30)
    args = ap.parse_args()

    uid = args.user or str(uuid.uuid4())
    token = args.token or local_token(uid)
    t0 = time.time()
    try:
        res = httpx.get(
            f"{args.base.rstrip('/')}/agents/metrics",
            params={"user_id": uid, "days": args.days},
            headers={"Authorization": f"Bearer {token}"},
            timeout=60.0,
        )
    except Exception as e:  # noqa: BLE001
        print(f"FAIL 请求失败: {e}")
        return 1
    elapsed = int((time.time() - t0) * 1000)
    if res.status_code != 200:
        print(f"FAIL HTTP {res.status_code}: {res.text[:300]}")
        return 1

    data = res.json()
    keys = ["total", "success_rate", "verification_pass_rate",
            "cache_hit_rate", "degraded_rate", "model_calls", "steps_total"]
    print(f"OK {elapsed}ms user={uid}")
    for key in keys:
        print(f"  {key}: {data.get(key)}")
    required_new = ("verification_pass_rate", "cache_hit_rate",
                    "degraded_rate", "steps_total")
    missing = [k for k in required_new if k not in data]
    if missing:
        print("WARN 缺少新指标字段（事件/步骤表不可用，或后端是旧版）: "
              + ", ".join(missing))
        return 2
    print("PASS 新指标字段齐全")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
