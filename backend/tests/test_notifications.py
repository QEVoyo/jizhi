"""
消息中心 · 注册表与写入入口测试（2026-10-07 重写）

改造前的这份测试测的是 `create_notification` + `AGGREGATE_TYPES`，
而那两个东西已经不存在了 —— 更要命的是：它**全是本地模拟**，
断言的是测试自己造的 dict，碰都没碰真实实现。
于是「PATCH 写了一个不存在的 updated_at 列」这种让私信通知
静默失效两个月的 bug，它一个都拦不住。

重写后测三件真事：
  1. 注册表自身的完整性（组、开关、跳转、待办约束）
  2. 未注册类型必须炸 —— 这是新契约的核心
  3. notify() 真的发出去了什么（用假 HTTP 客户端，不联网）
     ★ 其中 3.3 是那次静默失败的**回归测试**

跑：python tests/test_notifications.py
"""
import os
import sys
import json as _json
import asyncio
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import notification_registry as reg
from notification_registry import TYPES, GROUPS, spec, resolve_link, switch_of, public_registry
import utils.notification as N


# ============================================================
# 假 HTTP 客户端（不联网）
# ============================================================
class Resp:
    def __init__(self, status, payload=None, text=""):
        self.status_code = status
        self._payload = payload if payload is not None else []
        self.text = text

    def json(self):
        return self._payload


class FakeHTTP:
    """按 URL 规则回包，并记录每一次调用。

    ⚠️ 用 `async with httpx.AsyncClient() as client` 的写法要求实现
    __aenter__/__aexit__ —— 少了它测试会以「object does not support
    the asynchronous context manager protocol」失败，而不是走真网络。
    """

    def __init__(self, settings_row=None, insert_status=201, insert_body=None,
                 existing_row=None, patch_status=204, once_hit=False,
                 users=None, muted_users=None):
        self.settings_row = settings_row
        self.insert_status = insert_status
        self.insert_body = insert_body if insert_body is not None else [{"id": "new-row"}]
        self.existing_row = existing_row
        self.patch_status = patch_status
        self.once_hit = once_hit
        # 广播用：全体用户 id / 显式退订的 id
        self.users = users if users is not None else []
        self.muted_users = muted_users if muted_users is not None else []
        self.calls = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def get(self, url, headers=None):
        self.calls.append(("GET", url, None))
        # 广播：全体用户，**按 Range 真分页**（不实现分页就测不出「只取一页当全量」）
        if "/profiles" in url:
            rng = (headers or {}).get("Range") or ""
            try:
                lo, hi = (int(x) for x in rng.split("-"))
            except ValueError:
                lo, hi = 0, len(self.users) - 1
            page = self.users[lo:hi + 1]
            # 206 = 还有下一页，200 = 到底了（PostgREST 的语义）
            # ⚠️ 回的是 `select=id` 的对象数组，不是裸字符串
            return Resp(206 if hi + 1 < len(self.users) else 200,
                        [{"id": u} for u in page])
        # 广播：退订名单。⚠️ 必须排在下面那条泛化的 notification_settings 之前
        if "notification_settings" in url and "eq.false" in url:
            return Resp(200, [{"user_id": u} for u in self.muted_users])
        if "notification_settings" in url:
            return Resp(200, [self.settings_row] if self.settings_row else [])
        if "notifications" in url:
            # once 去重查询：/notifications?...type=eq.X&source_id=eq.Y&select=id
            if "select=id&limit=1" in url and "is_read" not in url:
                return Resp(200, [{"id": "old"}] if self.once_hit else [])
            return Resp(200, [self.existing_row] if self.existing_row else [])
        return Resp(200, [])

    async def post(self, url, headers=None, json=None):
        self.calls.append(("POST", url, json))
        # 真实 PostgREST 的 201 会带 JSON body；notify() 对「201 + 空 body」
        # 有单独的兼容分支（返回 None）。夹具必须给出与 insert_body 一致的
        # 文本，否则会误判成「空 body」。
        text = _json.dumps(self.insert_body) if self.insert_body else ""
        return Resp(self.insert_status, self.insert_body, text=text)

    async def patch(self, url, headers=None, json=None):
        self.calls.append(("PATCH", url, json))
        return Resp(self.patch_status, [])


def with_fake(fake, coro_fn, *args, **kw):
    """在 patch 生效期间跑一个协程函数。"""
    with patch.object(N.httpx, "AsyncClient", return_value=fake):
        return asyncio.run(coro_fn(*args, **kw))


# ============================================================
# 1. 注册表自检
# ============================================================

def test_registry_shape():
    assert TYPES, "注册表不能是空的"
    for key, t in TYPES.items():
        assert t["group"] in GROUPS, f"{key} 的大类 {t['group']} 不在 GROUPS 里"
        assert t["label"], f"{key} 缺 label"
        assert t["link"] == "" or t["link"].startswith("/"), f"{key} 的 link 必须以 / 开头"
        if t["todo"]:
            assert t["link"], f"{key} 是待办型，必须给落点 link（否则点了没处去）"
        if t["aggregate"]:
            assert t["link"], f"{key} 是聚合型（一条摘要代表多条），必须给缺省跳转，否则点了没处去"
        assert key.count(".") >= 1, f"{key} 命名应为 组.动作"
    print(f"  PASS 注册表结构（{len(TYPES)} 个消息点 / {len(GROUPS)} 个大类）")


def test_group_switches_exist():
    """每个大类的开关都必须有默认值 —— 少一个，那个大类就会被静默全部关掉。"""
    for g, meta in GROUPS.items():
        assert meta["switch"] in N.DEFAULT_SETTINGS, \
            f"大类 {g} 的开关 {meta['switch']} 不在 DEFAULT_SETTINGS 里"
    print("  PASS 九个大类的开关都有默认值")


def test_unregistered_type_raises():
    """未注册的类型必须炸 —— 线上出过 task_done 这种「后端在写、前端没定义」的类型。"""
    try:
        spec("some.thing_never_registered")
    except KeyError as e:
        assert "未注册" in str(e)
        print("  PASS 未注册类型 → KeyError")
        return
    raise AssertionError("未注册类型居然通过了")


def test_resolve_link_and_switch():
    assert resolve_link("chat.message", actor_id="u1") == "/community/chat/u1"
    assert resolve_link("learning.video_ready", source_id="v9") == "/video/v9"
    assert resolve_link("system.policy_update") == ""
    assert switch_of("chat.message") == "chat_enabled"
    assert switch_of("admin.new_report") == "admin_enabled"
    print("  PASS 跳转模板与开关映射")


def test_public_registry_hides_internal_fields():
    pub = public_registry()
    assert set(pub["types"]) == set(TYPES)
    for k, v in pub["types"].items():
        assert "payload_schema" not in v, f"{k} 不该把 payload_schema 给前端"
    print("  PASS 给前端的注册表不含内部字段")


# ============================================================
# 2. notify() 的开关
# ============================================================
def test_switch_off_sends_nothing():
    fake = FakeHTTP(settings_row={"chat_enabled": False})
    with patch.object(N.httpx, "AsyncClient", return_value=fake):
        r = asyncio.run(N.notify("u1", "chat.message", actor_id="a1",
                                 source_id="a1", content="hi"))
    assert r is None, "开关关掉时不该返回行 id"
    assert not [c for c in fake.calls if c[0] == "POST"], "开关关掉时不该发生写入"
    print("  PASS 开关关掉 → 不写库（设置真的生效了）")


# ============================================================
# 3. notify() 真的写了什么
# ============================================================
async def _insert_new():
    return await N.notify("u1", "chat.message", actor_id="a1", source_id="a1",
                          title="小明 发来了一条消息", content="在吗")


def test_insert_payload_shape():
    fake = FakeHTTP(insert_status=201)
    with patch.object(N.httpx, "AsyncClient", return_value=fake):
        rid = asyncio.run(_insert_new())
    posts = [c for c in fake.calls if c[0] == "POST"]
    assert len(posts) == 1 and rid == "new-row"
    body = posts[0][2]
    assert body["group_key"] == "chat" and body["type"] == "chat.message"
    assert body["last_at"] and body["created_at"], "必须写 last_at/created_at"
    assert "updated_at" not in body, "⚠️ notifications 表没有 updated_at 这一列"
    assert body["is_read"] is False and body["msg_count"] == 1
    print("  PASS 新消息写入字段正确（含 group_key/last_at，不含 updated_at）")


async def _insert_with_payload():
    return await N.notify(
        "u1", "learning.daily_rec", source_id="rec_2026-10-08",
        title="今日推荐：等比数列", content="一段话", link="/daily-learn",
        payload={
            "content": {"title": "等比数列", "kp_id": "kp_001", "minutes": 11},
            "questions": [{"qid": "q1", "stem": "求和公式是？",
                           "type": "choice", "difficulty": 3,
                           "syllabus_id": "grad-math"}],
            "video": {"video_id": "v1", "title": "等比数列", "duration": "0:47"},
            "progress": {"content": False, "questions": False, "video": False},
        })


def test_daily_rec_payload_reaches_the_row():
    """每日学习推荐的三合一 payload **必须真的进 POST body**。

    ⚠️ 这条是补出来的回归测试。改造前后端 `daily_generator` 的 notify() 调用
    **根本没传 payload**（源码里留着 TODO），所以前端那个三合一面板永远渲染空的
    —— 而 message_center.py 的读接口是原样透传的，两边都「看着没问题」。
    断言写在写入口，才不会再一次断在这一环。
    """
    fake = FakeHTTP(insert_status=201)
    with patch.object(N.httpx, "AsyncClient", return_value=fake):
        asyncio.run(_insert_with_payload())
    posts = [c for c in fake.calls if c[0] == "POST"]
    assert len(posts) == 1
    body = posts[0][2]

    p = body.get("payload")
    assert isinstance(p, dict), "payload 没进 POST body"
    assert set(p) == {"content", "questions", "video", "progress"}, f"三合一缺块: {set(p)}"
    # ⚠️ 每道题必须带 syllabus_id —— 题库 497 个 id 横跨多库，
    #    不带它做题端只能跨库猜（拿 A 科目的题判 B 科目的分）
    assert all(q.get("syllabus_id") for q in p["questions"]), "题目缺 syllabus_id"
    assert body["link"] == "/daily-learn", "落点必须是学习页"
    print("  PASS 每日推荐的三合一 payload 真的落进行里（含 syllabus_id）")


async def _bump_existing():
    return await N.notify("u1", "chat.message", actor_id="a1", source_id="a1",
                          title="小明 发来了一条消息", content="第二条")


def test_aggregate_bump_is_the_regression_test():
    """★ 回归测试：聚合更新不许再写 updated_at。

    改造前 `_upsert_notification` 的 PATCH 里有 "updated_at"，
    而 notifications 表没有这一列 → 每次 400 → 返回 False → 调用方不看返回值。
    实测后果：私信通知冻结在 2026-08-24，msg_count 永远是 1。
    """
    fake = FakeHTTP(insert_status=409,                        # 撞唯一索引 = 已有未读行
                    existing_row={"id": "row-1", "msg_count": 2})
    with patch.object(N.httpx, "AsyncClient", return_value=fake):
        rid = asyncio.run(_bump_existing())
    patches = [c for c in fake.calls if c[0] == "PATCH"]
    assert len(patches) == 1, "409 之后必须改走更新"
    body = patches[0][2]
    assert body["msg_count"] == 3, f"msg_count 应从 2 加到 3，实际 {body}"
    assert "updated_at" not in body, "⚠️ 又写回了 updated_at —— 这正是静默失败的根因"
    assert body["last_at"], "聚合时必须刷新 last_at"
    assert rid == "row-1"
    print("  PASS 聚合更新：msg_count+1、刷新 last_at、不碰 updated_at")


async def _insert_fails():
    return await N.notify("u1", "system.password_changed")


def test_write_failure_raises():
    """写入失败必须抛 —— 不许再静默。"""
    fake = FakeHTTP(insert_status=403, insert_body={"message": "permission denied"})
    with patch.object(N.httpx, "AsyncClient", return_value=fake):
        try:
            asyncio.run(_insert_fails())
        except N.NotifyError as e:
            assert "403" in str(e)
            print("  PASS 写入失败 → NotifyError（带状态码，不静默）")
            return
    raise AssertionError("403 居然没抛异常")


async def _once_already_sent():
    return await N.notify("u1", "system.capsule_due", source_id="capsule_7")


def test_once_type_skips_second_time():
    """once 类型（成就/段位/胶囊到期）：发过就不再发，不管读没读。"""
    fake = FakeHTTP(once_hit=True)
    with patch.object(N.httpx, "AsyncClient", return_value=fake):
        r = asyncio.run(_once_already_sent())
    assert r is None
    assert not [c for c in fake.calls if c[0] == "POST"], "发过的 once 类型不该再写库"
    print("  PASS once 类型重复触发 → 跳过")


def test_admin_group_registered():
    admins = [k for k, v in TYPES.items() if v["group"] == "admin"]
    assert len(admins) >= 4
    assert all(TYPES[k]["todo"] for k in admins), "管理端消息点都是待办型（处理完才算读）"
    print(f"  PASS 管理端 {len(admins)} 个消息点均为待办型")


# ============================================================
# 7. 路径匹配（已读路径 B：走到目标页即已读）
# ============================================================
def test_route_matches():
    from routers.message_center import _route_matches as m

    # 必须真的走到那一页 —— 进 /career 不清 /career/achievements 的消息
    assert m("/career/achievements", "/career/achievements") is True
    assert m("/career/achievements", "/career") is False
    assert m("/career/achievements", "/career/tasks") is False

    # 带参数的具体对象
    assert m("/community/chat/u1", "/community/chat/u1") is True
    assert m("/community/chat/u1", "/community/chat/u2") is False
    assert m("/video/v9", "/video/v9") is True

    # link 带 query：url 必须覆盖这些参数
    assert m("/community?post=p1", "/community?post=p1") is True
    assert m("/community?post=p1", "/community?post=p1&comment=c2") is True
    assert m("/community?post=p1", "/community?post=p2") is False
    assert m("/community?post=p1", "/community") is False
    # 反过来：url 带 query、link 不带，命中
    assert m("/community", "/community?post=p1") is True

    # 尾斜杠与锚点
    assert m("/career/", "/career") is True
    assert m("/career#top", "/career") is True

    # 没有落点的消息不参与 B
    assert m("", "/home") is False
    assert m("/home?tool=capsule", "/home") is False
    assert m("/home?tool=capsule", "/home?tool=capsule") is True
    print("  PASS 路径匹配（含「进父页不清子页」与 query 覆盖规则）")


# ============================================================
# 4. notify_broadcast —— 第二个写入口（2026-10-08 加）
# ============================================================
def test_broadcast_covers_everyone():
    """广播三件事：① 翻完所有页 ② 排除显式退订 ③ 按批插入。

    ⚠️ ① 是重点：PostgREST 单次只回一页，实现里若不带 Range 就当成全量，
    结果会是「广播给了前 1000 人」而返回值看起来一切正常。
    """
    users = [f"u{i}" for i in range(2500)]
    fake = FakeHTTP(users=users, muted_users=["u7"])
    with patch.object(N.httpx, "AsyncClient", return_value=fake):
        n = asyncio.run(N.notify_broadcast("system.announcement",
                                           title="维护通知", content="今晚 22:00 升级"))
    posts = [c for c in fake.calls if c[0] == "POST"]
    got = [r["user_id"] for c in posts for r in c[2]]

    assert n == 2499, f"返回的写入行数应为 2499，实际 {n}"
    assert set(got) == set(users) - {"u7"}, "有人漏了或重复了（分页/退订名单没生效）"
    assert "u7" not in got, "显式退订的人不该收到"
    assert all(len(c[2]) <= 200 for c in posts), "批次超过 batch_size"

    row = posts[0][2][0]
    assert row["group_key"] == "system" and row["type"] == "system.announcement"
    assert "updated_at" not in row, "⚠️ notifications 表没有 updated_at 这一列"
    assert row["is_read"] is False and row["msg_count"] == 1
    assert row["last_at"] and row["created_at"], "必须写 last_at/created_at"
    print(f"  PASS 广播：{n} 人 / {len(posts)} 批（分页翻全 + 退订名单都生效）")


def test_broadcast_rejects_bad_types():
    """未注册类型必须炸；聚合型也必须炸（广播每人只写一行，聚合无从谈起）。"""
    fake = FakeHTTP(users=["u1"])
    with patch.object(N.httpx, "AsyncClient", return_value=fake):
        try:
            asyncio.run(N.notify_broadcast("nope.never_registered"))
        except KeyError:
            pass
        else:
            raise AssertionError("未注册类型居然能广播")
        try:
            asyncio.run(N.notify_broadcast("career.task_done"))
        except ValueError:
            pass
        else:
            raise AssertionError("聚合型居然被允许广播")
    print("  PASS 广播拒绝未注册类型与聚合型")


# ============================================================
def main():
    print("=" * 60)
    print("消息中心 · 注册表与写入入口")
    print("=" * 60)
    test_registry_shape()
    test_group_switches_exist()
    test_unregistered_type_raises()
    test_resolve_link_and_switch()
    test_public_registry_hides_internal_fields()
    test_switch_off_sends_nothing()
    test_insert_payload_shape()
    test_daily_rec_payload_reaches_the_row()
    test_aggregate_bump_is_the_regression_test()
    test_write_failure_raises()
    test_once_type_skips_second_time()
    test_admin_group_registered()
    test_route_matches()
    test_broadcast_covers_everyone()
    test_broadcast_rejects_bad_types()
    print("=" * 60)
    print("全部通过")
    print("=" * 60)


if __name__ == "__main__":
    main()
