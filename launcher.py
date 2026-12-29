"""
StupidBot IQ Auto-Guard (v1.0.0) — Standalone Windows .exe & Source Launcher.

Starts the embedded FastAPI + Uvicorn server bound STRICTLY to `127.0.0.1`
(loopback-only — eliminates Windows Defender Firewall prompts!) on port 8050
(or the next free port in 8050..8065), polls /api/health until 200 OK, and
opens the Swiss-Modern Light Dashboard automatically in the default browser.

Supports:
  - Standalone Windows single-file `.exe` (`StupidBot_IQ_AutoGuard_v1.0.0.exe`)
  - Standalone Windows Portable folder (`StupidBot_IQ_AutoGuard_v1.0.0_Portable/`)
  - Python source execution (`python launcher.py`)
  - Automated headless QA (`python launcher.py --no-browser --port 8055`)
"""

from __future__ import annotations

import argparse
import multiprocessing
import os
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path
from typing import Optional

APP_VERSION = "1.0.0"
BIND_HOST = "127.0.0.1"
DEFAULT_PORT_START = 8050
DEFAULT_PORT_END = 8065


def _configure_ssl_certs() -> Optional[str]:
    """
    Point Python/httpx/OpenSSL to the bundled certifi CA bundle so HTTPS calls
    to Binance public candles and IQ Option Auth/WS work reliably on fresh Windows 10/11 PCs.
    """
    try:
        import certifi

        ca_path = certifi.where()
        if ca_path and Path(ca_path).exists():
            os.environ.setdefault("SSL_CERT_FILE", ca_path)
            os.environ.setdefault("REQUESTS_CA_BUNDLE", ca_path)
            return ca_path
    except Exception:
        pass
    return None


def _configure_console_utf8() -> None:
    """
    Safely configure UTF-8 output and guard against None stdout/stderr
    (e.g. when launched without an attached console on Windows).
    """
    if sys.stdout is None:
        try:
            sys.stdout = open(os.devnull, "w", encoding="utf-8")
        except Exception:
            pass
    if sys.stderr is None:
        try:
            sys.stderr = open(os.devnull, "w", encoding="utf-8")
        except Exception:
            pass

    if sys.platform.startswith("win"):
        try:
            import ctypes

            ctypes.windll.kernel32.SetConsoleOutputCP(65001)
            ctypes.windll.kernel32.SetConsoleCP(65001)
        except Exception:
            pass

    for stream in (sys.stdout, sys.stderr):
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _set_console_title(title: str) -> None:
    """Set a friendly Windows terminal title when running interactively."""
    if sys.platform.startswith("win"):
        try:
            import ctypes

            ctypes.windll.kernel32.SetConsoleTitleW(str(title))
        except Exception:
            pass


# Configure SSL certificates & UTF-8 streams before importing httpx/uvicorn/app
_configure_ssl_certs()
_configure_console_utf8()

import uvicorn  # noqa: E402

from engine.storage import BUNDLE_DIR, DEFAULT_DB_PATH, RUNTIME_DIR  # noqa: E402


def _is_port_available(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((host, port))
            return True
        except OSError:
            return False


def pick_available_port(
    host: str = BIND_HOST,
    preferred_port: int = DEFAULT_PORT_START,
    fallback_end: int = DEFAULT_PORT_END,
) -> int:
    if _is_port_available(host, preferred_port):
        return preferred_port
    scan_start = preferred_port + 1
    scan_end = max(fallback_end, preferred_port + 15)
    for candidate in range(scan_start, scan_end + 1):
        if _is_port_available(host, candidate):
            return candidate
    raise RuntimeError(
        f"No free TCP port available on {host} in range {preferred_port}-{scan_end}."
    )


def _open_browser_when_ready(url: str, health_url: str, timeout_sec: float = 25.0) -> None:
    deadline = time.monotonic() + timeout_sec
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(health_url, timeout=1.5) as resp:
                if resp.status == 200:
                    time.sleep(0.2)
                    webbrowser.open(url)
                    return
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(0.25)


def _detect_runtime_mode() -> str:
    if not getattr(sys, "frozen", False):
        return "Python Source Mode"
    if BUNDLE_DIR == RUNTIME_DIR or (RUNTIME_DIR / "_internal").exists():
        return "Standalone Windows Portable Folder (.exe)"
    return "Standalone Windows Single-File (.exe)"


def _print_banner(host: str, port: int, open_browser: bool) -> None:
    mode_label = _detect_runtime_mode()
    url = f"http://{host}:{port}"
    print("=" * 74, flush=True)
    print(f"  StupidBot IQ Auto-Guard v{APP_VERSION} — Starting...", flush=True)
    print("  IQ Option Auto-Bot + Hard SL/TP Guard + Backtest Lab | MIT Open Source", flush=True)
    print("  By Stupid Bot (@nutthawut10) | github.com/nutthawut10/stupidbot-iq-autoguard", flush=True)
    print("=" * 74, flush=True)
    print(f"  Mode       : {mode_label}", flush=True)
    print(f"  Dashboard  : {url} (Localhost-only · Zero Firewall Prompt)", flush=True)
    print(f"  Journal DB : {DEFAULT_DB_PATH}", flush=True)
    if getattr(sys, "frozen", False):
        print(f"  App Folder : {RUNTIME_DIR}", flush=True)
        print(f"  Assets Dir : {BUNDLE_DIR}", flush=True)
    print(
        f"  Browser    : {'Opening automatically once ready...' if open_browser else 'Disabled (--no-browser)'}",
        flush=True,
    )
    print("-" * 74, flush=True)
    print("  Ready in Zero-Login Live Market Demo Mode ($10,000 Virtual Practice)!", flush=True)
    print("  Optional IQ Option login ALWAYS defaults to PRACTICE account for safety.", flush=True)
    print("  Press CTRL+C (or close this window) to stop StupidBot IQ Auto-Guard.", flush=True)
    print("=" * 74, flush=True)


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="StupidBot_IQ_AutoGuard",
        description=f"StupidBot IQ Auto-Guard v{APP_VERSION} — IQ Option Automated Bot & Backtest Lab",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT_START,
        help="Preferred TCP port on 127.0.0.1 (default: 8050; auto-fallback 8050..8065)",
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not automatically open the web browser on startup",
    )
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    _configure_ssl_certs()
    _configure_console_utf8()
    args = parse_args(argv)

    # Strictly loopback-only binding eliminates Windows Defender Firewall popups
    host = BIND_HOST
    DEFAULT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    port = pick_available_port(
        host, preferred_port=args.port, fallback_end=DEFAULT_PORT_END
    )
    if port != args.port:
        print(f"[Notice] Port {args.port} is busy — switching to port {port}.", flush=True)

    _set_console_title(f"StupidBot IQ Auto-Guard v{APP_VERSION} — http://{host}:{port}")

    url = f"http://{host}:{port}"
    health_url = f"{url}/api/health"
    open_browser = not args.no_browser
    _print_banner(host, port, open_browser=open_browser)

    # Direct import guarantees reliable PyInstaller static discovery
    from app.main import app as fastapi_app

    if open_browser:
        threading.Thread(
            target=_open_browser_when_ready,
            args=(url, health_url),
            daemon=True,
        ).start()

    use_colors = bool(sys.stdout and hasattr(sys.stdout, "isatty") and sys.stdout.isatty())
    try:
        uvicorn.run(
            fastapi_app,
            host=host,
            port=port,
            log_level="info",
            use_colors=use_colors,
        )
    except KeyboardInterrupt:
        print(
            "\n[StupidBot IQ Auto-Guard] Shutdown requested. Trade journal saved safely.",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
