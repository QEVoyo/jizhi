"""Flutter 桌面版更新通道 · 回归测试（2026-12-03）

锁住：
  · 从 JIZHI_APP_{version}_x64.zip 文件名解析版本；
  · 没有包 / 读不出版本时返回 available=false，不瞎报版本；
  · 下载地址固定为 /download/JIZHI-app.zip。

跑：python tests/test_download_app.py
"""
import asyncio
import io
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from routers import download

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


def main():
    original = download.DOWNLOAD_DIR
    tmp = Path(tempfile.mkdtemp(prefix='jz_app_update_'))
    download.DOWNLOAD_DIR = tmp
    try:
        res = asyncio.run(download.app_latest_info())
        check('空目录 available=false', res.get('available') is False, str(res))

        (tmp / 'JIZHI_APP_1.2.0_x64.zip').write_bytes(b'x' * 1024)
        res = asyncio.run(download.app_latest_info())
        check('有包 available=true', res.get('available') is True, str(res))
        check('版本从文件名解析', res.get('version') == '1.2.0', str(res))
        check('下载地址固定', res.get('url') == '/download/JIZHI-app.zip', str(res))
        check('大小字段存在', res.get('size_mb') is not None, str(res))

        # 新包优先（按修改时间）
        newer = tmp / 'JIZHI_APP_1.3.0_x64.zip'
        newer.write_bytes(b'y' * 2048)
        os.utime(newer, (newer.stat().st_atime + 10, newer.stat().st_mtime + 10))
        res = asyncio.run(download.app_latest_info())
        check('取最新修改的包', res.get('version') == '1.3.0', str(res))

        # 读不出版本 → available=false
        bad = tmp / 'JIZHI_APP_noversion.zip'
        bad.write_bytes(b'z')
        os.utime(bad, (bad.stat().st_atime + 20, bad.stat().st_mtime + 20))
        res = asyncio.run(download.app_latest_info())
        check('读不出版本不谎报', res.get('available') is False, str(res))
    finally:
        download.DOWNLOAD_DIR = original
        for p in tmp.iterdir():
            p.unlink()
        tmp.rmdir()

    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
