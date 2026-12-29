"""
StupidBot IQ Auto-Guard v1.0.0 — Universal Windows 10/11 Builder.

Builds BOTH clean, Windows-hardened distributions into Drive D (NEVER Drive C):
  1. Single-file `.exe` (`--onefile --noupx`):
       D:\\stupidbot-render\\exe_build\\iq_autoguard\\dist\\StupidBot_IQ_AutoGuard_v1.0.0.exe
  2. Portable Folder `.zip` (`--onedir --noupx`, ZERO %TEMP% extraction,
     fastest launch & lowest Windows Defender false-positive rate):
       D:\\stupidbot-render\\exe_build\\iq_autoguard\\dist\\StupidBot_IQ_AutoGuard_v1.0.0_Portable_Win64.zip

Every build embeds:
  - `app.manifest` (Windows 10/11 PerMonitorV2 DPI-aware, `asInvoker` — zero UAC admin prompts)
  - `version_info.txt` (complete PE VERSIONINFO for `Stupid Bot (@nutthawut10)`, v1.0.0.0)
  - `brand/stupidbot-logo.ico` (multi-size Windows app icon)
  - Bundled `static/` (Prompt TTF fonts 400–900 + local ECharts), `brand/`, and `certifi` CA bundle
  - `--noupx` to avoid UPX antivirus heuristic false positives

Usage:
    python build_exe.py                  # Builds BOTH .exe + Portable .zip + SHA256SUMS.txt
    python build_exe.py --mode onefile   # Single-file .exe only
    python build_exe.py --mode portable  # Portable folder .zip only
    python build_exe.py --onedir         # Alias for --mode portable
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import List

APP_VERSION = "1.0.0"
ARTIFACT_NAME = f"StupidBot_IQ_AutoGuard_v{APP_VERSION}"
PORTABLE_FOLDER_NAME = f"StupidBot_IQ_AutoGuard_v{APP_VERSION}_Portable"
PORTABLE_ZIP_NAME = f"StupidBot_IQ_AutoGuard_v{APP_VERSION}_Portable_Win64.zip"

REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_DIST_DIR = Path(r"D:\stupidbot-render\exe_build\iq_autoguard\dist")
DEFAULT_WORK_DIR = Path(r"D:\stupidbot-render\exe_build\iq_autoguard\build_work")

HIDDEN_IMPORTS: List[str] = [
    "uvicorn",
    "uvicorn.logging",
    "uvicorn.loops",
    "uvicorn.loops.auto",
    "uvicorn.loops.asyncio",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.http.h11_impl",
    "uvicorn.protocols.websockets",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan",
    "uvicorn.lifespan.on",
    "fastapi",
    "pydantic",
    "pydantic_core",
    "httpx",
    "httpcore",
    "sqlite3",
    "anyio",
    "anyio._backends",
    "anyio._backends._asyncio",
    "starlette",
    "starlette.staticfiles",
    "starlette.responses",
    "websockets",
    "websockets.client",
    "certifi",
    "h11",
    "idna",
    "sniffio",
    "encodings",
    "encodings.utf_8",
    "encodings.idna",
    "encodings.ascii",
    "encodings.latin_1",
    "encodings.cp874",
    "encodings.cp1252",
    "app.main",
    "app.models",
    "engine.storage",
    "engine.math_lab",
    "engine.strategies",
    "engine.iq_connector",
    "engine.backtester",
    "engine.bot_runner",
]

EXCLUDE_MODULES: List[str] = [
    "numpy",
    "pandas",
    "sklearn",
    "scipy",
    "matplotlib",
    "torch",
    "torchvision",
    "torchaudio",
    "tensorflow",
    "keras",
    "cv2",
    "PIL",
    "IPython",
    "jupyter",
    "notebook",
    "tkinter",
    "_tkinter",
    "PyQt5",
    "PyQt6",
    "PySide6",
    "playwright",
    "pytest",
    "selenium",
    "openpyxl",
    "xlrd",
    "tables",
    "pyarrow",
    "numba",
    "llvmlite",
    "sympy",
    "statsmodels",
    "bokeh",
    "plotly",
    "seaborn",
    "transformers",
    "diffusers",
    "huggingface_hub",
    "soundfile",
    "librosa",
    "moviepy",
    "imageio",
    "lxml",
    "bs4",
    "sqlalchemy",
    "onnxruntime",
    "grpc",
    "google",
]


def _ensure_icon() -> Path:
    ico_path = REPO_ROOT / "brand" / "stupidbot-logo.ico"
    png_path = REPO_ROOT / "brand" / "stupidbot-logo.png"
    if not ico_path.exists() and png_path.exists():
        try:
            from PIL import Image

            img = Image.open(png_path).convert("RGBA")
            img.save(
                ico_path,
                format="ICO",
                sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)],
            )
            print(f"[INFO] Generated icon: {ico_path}", flush=True)
        except Exception as exc:
            print(f"[WARN] Could not generate .ico automatically: {exc}", flush=True)
    return ico_path


def compute_sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with file_path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def build_readme_windows_text() -> str:
    lines = [
        "======================================================================",
        f"  StupidBot IQ Auto-Guard v{APP_VERSION} — Portable Windows 10/11 Edition",
        "  IQ Option Auto-Bot + Hard Daily SL/TP Guard + Backtest Lab (MIT)",
        "  By Stupid Bot (@nutthawut10)",
        "======================================================================",
        "",
        "[วิธีเริ่มต้นใช้งาน / Quick Start]",
        "1. แตกไฟล์ ZIP ทั้งโฟลเดอร์ไปไว้ในไดรฟ์ที่เขียนไฟล์ได้ (เช่น D:\\StupidBot_IQ_AutoGuard\\)",
        "   Extract the entire ZIP folder to a writable folder (e.g., D:\\StupidBot_IQ_AutoGuard\\).",
        f"2. ดับเบิลคลิกไฟล์ `{ARTIFACT_NAME}.exe` (ห้ามย้าย .exe ออกนอกโฟลเดอร์ _internal)",
        f"   Double-click `{ARTIFACT_NAME}.exe` (keep the `_internal` folder alongside the `.exe`).",
        "3. โปรแกรมจะเปิดแดชบอร์ดอัตโนมัติที่ http://127.0.0.1:8050 (ผูกเฉพาะเครื่องตัวเอง ไม่เด้ง Firewall)",
        "   Your browser opens automatically at http://127.0.0.1:8050 (loopback-only, no Firewall prompt).",
        "4. เริ่มต้นได้ทันทีในโหมด Demo Live Sim ($10,000) ไม่ต้องล็อกอิน และถ้าเชื่อม IQ Option ระบบจะตั้งค่าเริ่มต้นที่บัญชี PRACTICE เสมอ!",
        "   Starts immediately in Zero-Login Demo Live Sim ($10,000). Optional IQ Option login ALWAYS defaults to PRACTICE.",
        "5. บันทึกประวัติการเทรดถูกเก็บไว้ใน `data\\iq_autoguard.db` ข้างไฟล์ .exe (ไม่บันทึกรหัสผ่านลงไฟล์ใดๆ)",
        "   Your local Trade Journal saves to `data\\iq_autoguard.db` next to the `.exe` (passwords are NEVER stored).",
        "",
        "[ทำไม Windows SmartScreen อาจขึ้นเตือน / Windows SmartScreen Notice]",
        "- โปรแกรมนี้เป็นโอเพนซอร์สแจกฟรี 100% (MIT) จึงยังไม่ได้ซื้อใบรับรอง EV Code-Signing แบบเสียเงินรายปี",
        "- หาก Windows SmartScreen แจ้งเตือน ให้กด: More info (ข้อมูลเพิ่มเติม) -> Run anyway (เรียกใช้ต่อไป)",
        "- เวอร์ชัน Portable นี้ใช้โหมด --onedir (ไม่แตกไฟล์ชั่วคราวลง %TEMP%) ทำให้เปิดเร็วและลดการแจ้งเตือนเท็จ",
        "- หากต้องการตรวจสอบโค้ดและรันจากซอร์สโค้ด 100% สามารถโหลดโค้ดจาก GitHub และรัน `start.bat` ได้เลย",
        "",
        "[Links / ลิงก์สำคัญ]",
        "- GitHub Open Source : https://github.com/nutthawut10/stupidbot-iq-autoguard",
        "- YouTube Channel    : https://www.youtube.com/@nutthawut10",
        "",
        "Risk Warning: Binary/Fixed-Time options carry high risk of capital loss.",
        "Always test in Demo/PRACTICE mode first. Never risk money you cannot afford to lose.",
        "",
    ]
    return "\r\n".join(lines)


def _base_pyinstaller_cmd(
    dist_dir: Path,
    work_dir: Path,
    onefile: bool,
) -> List[str]:
    ico_path = _ensure_icon()
    manifest_path = REPO_ROOT / "app.manifest"
    version_path = REPO_ROOT / "version_info.txt"
    sep = ";" if sys.platform.startswith("win") else ":"

    cmd: List[str] = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--noupx",
        "--name",
        ARTIFACT_NAME,
        "--distpath",
        str(dist_dir),
        "--workpath",
        str(work_dir),
        "--specpath",
        str(work_dir),
        "--add-data",
        f"{REPO_ROOT / 'static'}{sep}static",
        "--add-data",
        f"{REPO_ROOT / 'brand'}{sep}brand",
        "--collect-data",
        "certifi",
    ]

    if ico_path.exists():
        cmd.extend(["--icon", str(ico_path)])
    if manifest_path.exists():
        cmd.extend(["--manifest", str(manifest_path)])
    if version_path.exists():
        cmd.extend(["--version-file", str(version_path)])

    for mod in HIDDEN_IMPORTS:
        cmd.extend(["--hidden-import", mod])
    for mod in EXCLUDE_MODULES:
        cmd.extend(["--exclude-module", mod])

    cmd.append("--onefile" if onefile else "--onedir")
    cmd.append(str(REPO_ROOT / "launcher.py"))
    return cmd


def build_onefile(dist_dir: Path, work_dir: Path) -> Path:
    dist_dir.mkdir(parents=True, exist_ok=True)
    sub_work = work_dir / "onefile"
    sub_work.mkdir(parents=True, exist_ok=True)

    cmd = _base_pyinstaller_cmd(dist_dir=dist_dir, work_dir=sub_work, onefile=True)
    print(f"[BUILD] Onefile .exe -> {dist_dir / (ARTIFACT_NAME + '.exe')}", flush=True)
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT))
    if proc.returncode != 0:
        raise RuntimeError(f"PyInstaller --onefile failed with exit code {proc.returncode}")

    out_exe = dist_dir / f"{ARTIFACT_NAME}.exe"
    if not out_exe.exists():
        raise FileNotFoundError(f"Expected onefile executable not found: {out_exe}")
    print(f"[SUCCESS] Onefile built: {out_exe} ({out_exe.stat().st_size:,} bytes)", flush=True)
    return out_exe


def build_portable_zip(dist_dir: Path, work_dir: Path) -> Path:
    dist_dir.mkdir(parents=True, exist_ok=True)
    sub_work = work_dir / "onedir"
    stage_dist = work_dir / "onedir_stage"
    if stage_dist.exists():
        shutil.rmtree(stage_dist, ignore_errors=True)
    sub_work.mkdir(parents=True, exist_ok=True)
    stage_dist.mkdir(parents=True, exist_ok=True)

    cmd = _base_pyinstaller_cmd(dist_dir=stage_dist, work_dir=sub_work, onefile=False)
    print(f"[BUILD] Portable --onedir -> {dist_dir / PORTABLE_ZIP_NAME}", flush=True)
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT))
    if proc.returncode != 0:
        raise RuntimeError(f"PyInstaller --onedir failed with exit code {proc.returncode}")

    built_dir = stage_dist / ARTIFACT_NAME
    if not built_dir.is_dir():
        raise FileNotFoundError(f"Expected onedir output folder not found: {built_dir}")

    # Inject README_WINDOWS.txt and LICENSE into the portable bundle root
    (built_dir / "README_WINDOWS.txt").write_bytes(
        b"\xef\xbb\xbf" + build_readme_windows_text().encode("utf-8")
    )
    license_src = REPO_ROOT / "LICENSE"
    if license_src.exists():
        shutil.copy2(license_src, built_dir / "LICENSE.txt")

    zip_path = dist_dir / PORTABLE_ZIP_NAME
    if zip_path.exists():
        zip_path.unlink()

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for file_path in sorted(built_dir.rglob("*")):
            if file_path.is_file():
                rel = file_path.relative_to(built_dir)
                arcname = f"{PORTABLE_FOLDER_NAME}/{rel.as_posix()}"
                zf.write(file_path, arcname=arcname)

    print(f"[SUCCESS] Portable ZIP built: {zip_path} ({zip_path.stat().st_size:,} bytes)", flush=True)
    return zip_path


def write_sha256_manifest(dist_dir: Path, artifacts: List[Path]) -> Path:
    lines: List[str] = []
    for art in artifacts:
        if art.exists() and art.is_file():
            digest = compute_sha256(art)
            lines.append(f"{digest}  {art.name}")
            print(f"[SHA256] {art.name}: {digest}", flush=True)
    out_file = dist_dir / "SHA256SUMS.txt"
    out_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_file


def build_executable(
    dist_dir: Path,
    work_dir: Path,
    mode: str = "both",
) -> int:
    artifacts: List[Path] = []
    if mode in ("both", "onefile"):
        artifacts.append(build_onefile(dist_dir=dist_dir, work_dir=work_dir))
    if mode in ("both", "portable", "onedir"):
        artifacts.append(build_portable_zip(dist_dir=dist_dir, work_dir=work_dir))
    if artifacts:
        write_sha256_manifest(dist_dir, artifacts)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description=f"Build StupidBot IQ Auto-Guard v{APP_VERSION} Windows .exe & Portable .zip"
    )
    parser.add_argument(
        "--dist-dir",
        default=str(DEFAULT_DIST_DIR),
        help="Output dist directory (default on Drive D — NEVER Drive C)",
    )
    parser.add_argument(
        "--work-dir",
        default=str(DEFAULT_WORK_DIR),
        help="Temporary PyInstaller build directory (default on Drive D)",
    )
    parser.add_argument(
        "--mode",
        choices=("both", "onefile", "portable"),
        default="both",
        help="Build mode: 'both' (default: .exe + Portable .zip), 'onefile', or 'portable'",
    )
    parser.add_argument(
        "--onedir",
        action="store_true",
        help="Backward-compatible alias for --mode portable",
    )
    args = parser.parse_args()

    mode = "portable" if args.onedir else args.mode
    return build_executable(
        dist_dir=Path(args.dist_dir),
        work_dir=Path(args.work_dir),
        mode=mode,
    )


if __name__ == "__main__":
    raise SystemExit(main())
