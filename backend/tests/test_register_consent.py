"""注册同意校验（2026-12-14）。

跑：python tests/test_register_consent.py
不连 Supabase：只测 RegisterRequest 的同意组合。
"""
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from routers.auth import RegisterRequest, register_consent_error  # noqa: E402

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


def req(**kw):
    return RegisterRequest(email='a@b.com', password='123456', code='000000', **kw)


def main():
    print('A. 未同意')
    msg = register_consent_error(req())
    check('全未勾选被拒', msg is not None and '用户服务协议' in msg, str(msg))

    print('B. 少勾一项')
    check('只同意服务协议被拒', register_consent_error(
        req(agreed_service=True, agreed_privacy=True)) is not None)
    check('只同意隐私政策被拒', register_consent_error(
        req(agreed_privacy=True, adult_confirmed=True)) is not None)
    check('只确认年龄被拒', register_consent_error(
        req(adult_confirmed=True)) is not None)

    print('C. 三项齐全')
    check('全部同意通过', register_consent_error(req(
        agreed_service=True,
        agreed_privacy=True,
        adult_confirmed=True,
        legal_version='2026-12-14',
    )) is None)

    print(f"\nPASS {len(PASS)} / {len(PASS) + len(FAIL)}")
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
