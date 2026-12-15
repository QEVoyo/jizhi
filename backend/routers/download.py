"""桌面版安装包下载。

安装包放在 `backend/static/downloads/` 下，跟着 backend 一起打包部署 ——
不需要额外对象存储或 CDN。

对外只暴露一个**稳定地址**：

    GET /download/JIZHI-setup.exe    永远指向目录里最新的那个 exe
    GET /download/latest             返回版本/大小等元信息（落地页可用它显示"最新版 1.37MB"）

这样落地页的下载链接不随版本号变动 —— 换版本只要把新 exe 丢进目录，
旧的一删即可，链接一个字都不用改。
"""
import re
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

router = APIRouter(prefix="/download", tags=["下载"])

DOWNLOAD_DIR = Path(__file__).resolve().parent.parent / "static" / "downloads"


def _latest_installer() -> Optional[Path]:
    """目录里最新的桌面壳安装包（JIZHI_*.exe，按修改时间）。"""
    if not DOWNLOAD_DIR.is_dir():
        return None
    files = [
        p for p in DOWNLOAD_DIR.glob("JIZHI_*.exe")
        if p.is_file() and not _is_game_file(p)
    ]
    if not files:
        return None
    return max(files, key=lambda p: p.stat().st_mtime)


def _is_game_file(path: Path) -> bool:
    """游戏本体：`jizhi-game-*.exe` 或 `龙之城堡*.exe`。和桌面壳共用目录，必须显式区分。"""
    name = path.name
    return name.startswith("jizhi-game") or name.startswith("龙之城堡")


def _latest_game() -> Optional[Path]:
    """目录里最新的游戏本体 exe。没有则返回 None。"""
    if not DOWNLOAD_DIR.is_dir():
        return None
    files = [p for p in DOWNLOAD_DIR.glob("*.exe")
             if p.is_file() and _is_game_file(p)]
    if not files:
        return None
    return max(files, key=lambda p: p.stat().st_mtime)


def _latest_app_zip() -> Optional[Path]:
    """目录里最新的 Flutter 桌面版压缩包（JIZHI_APP_{version}_x64.zip）。

    与 Tauri 安装包共用 `static/downloads/`；Flutter 版是一个 zip
    （内含 jizhi_app.exe + data/），版本号同样只写在文件名里。
    """
    if not DOWNLOAD_DIR.is_dir():
        return None
    files = [p for p in DOWNLOAD_DIR.glob("JIZHI_APP_*.zip") if p.is_file()]
    if not files:
        return None
    return max(files, key=lambda p: p.stat().st_mtime)


# Android 安装包用稳定文件名，分享页不随版本号变。
ANDROID_APK_NAME = "JIZHI-android.apk"


def _android_apk() -> Optional[Path]:
    path = DOWNLOAD_DIR / ANDROID_APK_NAME
    return path if path.is_file() else None


@router.api_route("/JIZHI-android.apk", methods=["GET", "HEAD"])
async def download_android():
    """Android 手机版安装包（分享页「下载 App」按钮）。"""
    apk = _android_apk()
    if apk is None:
        raise HTTPException(status_code=404, detail="Android 安装包尚未上传")
    return FileResponse(
        apk,
        media_type="application/vnd.android.package-archive",
        filename=ANDROID_APK_NAME,
    )


@router.get("/android/latest")
async def android_latest_info():
    apk = _android_apk()
    if apk is None:
        return {"available": False}
    size = apk.stat().st_size
    return {
        "available": True,
        "url": "/download/JIZHI-android.apk",
        "filename": ANDROID_APK_NAME,
        "size": size,
        "size_mb": round(size / 1048576, 2),
    }


# 同时支持 HEAD：FastAPI 的 @router.get 不会自动带上 HEAD，
# 而部分下载工具/CDN 探测会先发 HEAD，405 可能被误判成「文件不存在」。
@router.api_route("/JIZHI-app.zip", methods=["GET", "HEAD"])
async def download_app():
    """Flutter 桌面版最新压缩包（检查更新后的下载入口）。"""
    app = _latest_app_zip()
    if app is None:
        raise HTTPException(status_code=404, detail="应用安装包尚未上传")
    return FileResponse(
        app,
        media_type="application/zip",
        filename=app.name,
    )


@router.get("/app/latest")
async def app_latest_info():
    """Flutter 桌面版最新版本元信息。

    与 `/latest` 分开：`/latest` 是 Tauri 桌面壳的 exe，版本比对口径不同。
    没有 zip / 文件名校验不出版本时 `available=false`，客户端应安静放过。
    """
    app = _latest_app_zip()
    if app is None:
        return {"available": False}
    version = _parse_version(app.name)
    if not version:
        return {"available": False}
    return {
        "available": True,
        "version": version,
        "size_mb": round(app.stat().st_size / (1024 * 1024), 1),
        "url": "/download/JIZHI-app.zip",
        "filename": app.name,
    }


@router.api_route("/JIZHI-setup.exe", methods=["GET", "HEAD"])
async def download_installer():
    installer = _latest_installer()
    if installer is None:
        # 明确报「还没上传」，别让前端/用户以为是自己网络的问题
        raise HTTPException(status_code=404, detail="安装包尚未上传")
    return FileResponse(
        installer,
        media_type="application/octet-stream",
        filename=installer.name,
    )


def _parse_version(filename: str) -> Optional[str]:
    """从安装包文件名里取版本号。

    Tauri 打包出的名字形如 `JIZHI_0.1.0_x64-setup.exe` —— **版本号只存在于文件名里**，
    目录里没有别的元数据文件。所以桌面端的「检查更新」必须靠它。
    取不到就返回 None，让调用方明确知道「有包但读不出版本」，
    而不是拿一个瞎编的版本去比对（那会导致永远不提示更新，或永远提示）。
    """
    m = re.search(r"_(\d+\.\d+(?:\.\d+)*)_", filename)
    return m.group(1) if m else None


@router.api_route("/game.exe", methods=["GET", "HEAD"])
async def download_game():
    """只下载《龙之城堡》游戏本体（不含桌面壳）。"""
    game = _latest_game()
    if game is None:
        raise HTTPException(status_code=404, detail="游戏本体尚未上传")
    return FileResponse(
        game,
        media_type="application/octet-stream",
        filename=game.name,
    )


@router.get("/latest")
async def latest_info():
    installer = _latest_installer()
    game = _latest_game()
    if installer is None and game is None:
        return {"available": False}

    payload = {
        "available": installer is not None,
        "url": "/download/JIZHI-setup.exe",
    }
    if installer is not None:
        size = installer.stat().st_size
        payload.update({
            "filename": installer.name,
            # 桌面端拿它和自己的版本比；落地页也可以显示「最新版 v0.1.0」
            "version": _parse_version(installer.name),
            "size": size,
            "size_mb": round(size / 1048576, 2),
        })
    if game is not None:
        game_size = game.stat().st_size
        payload["game"] = {
            "available": True,
            "filename": game.name,
            "size": game_size,
            "size_mb": round(game_size / 1048576, 2),
            "url": "/download/game.exe",
        }
    else:
        payload["game"] = {"available": False}
    return payload
