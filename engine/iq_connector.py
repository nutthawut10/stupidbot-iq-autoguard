"""
StupidBot IQ Auto-Guard v1.0.0 — Real IQ Option API Connector + Zero-Login Live Demo Mode.

Supports TWO genuine modes:
  1. Built-In Live Market Simulation / Demo Mode (`demo_sim` — DEFAULT, ZERO LOGIN):
     - Streams REAL live 1m / 5m / 15m candles from public Binance REST API
       (`EURUSDT`, `BTCUSDT`, `ETHUSDT`, `SOLUSDT`, `PAXGUSDT`, `XRPUSDT`)
     - Realistic 85% payout simulation & $10,000 virtual Practice balance
     - Automatic realistic offline candle generator if offline / `prefer_offline=True`
  2. Real IQ Option Account Mode (`iq_practice` default, gated `iq_real`):
     - Native IQ Option HTTPS Auth (`auth.iqoption.com/api/v2/login`) +
       WebSocket protocol (`wss://iqoption.com/echo/websocket`) with clean `2FA` detection
     - Automatically uses optional `iqoptionapi` package if installed, else native adapter
     - STRICT SAFETY:
         * Always defaults to `PRACTICE` balance immediately upon login
         * Switching to `REAL` requires explicit exact phrase `"ENABLE REAL ACCOUNT"`
         * Plain passwords are NEVER stored on disk, NEVER written to SQLite,
           NEVER returned by APIs, and scrubbed from every error message.
"""

from __future__ import annotations

import asyncio
import json
import math
import random
import threading
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx

from engine.storage import THAILAND_TZ, mask_email, now_ict_str, scrub_sensitive_text

REAL_ACCOUNT_CONFIRM_PHRASE = "ENABLE REAL ACCOUNT"

ASSET_CATALOG: Dict[str, Dict[str, Any]] = {
    "BTCUSDT": {
        "symbol": "BTCUSDT",
        "iq_active": "BTCUSD",
        "iq_active_id": 816,
        "display": "BTC / USD",
        "name_th": "บิทคอยน์ (BTC/USD)",
        "name_en": "Bitcoin (BTC/USD)",
        "category": "Crypto",
        "demo_payout_pct": 85.0,
        "base_price": 88450.0,
        "decimals": 2,
    },
    "EURUSDT": {
        "symbol": "EURUSDT",
        "iq_active": "EURUSD",
        "iq_active_id": 1,
        "display": "EUR / USD",
        "name_th": "ยูโร / ดอลลาร์ (EUR/USD)",
        "name_en": "Euro / US Dollar (EUR/USD)",
        "category": "Forex",
        "demo_payout_pct": 86.0,
        "base_price": 1.08450,
        "decimals": 5,
    },
    "ETHUSDT": {
        "symbol": "ETHUSDT",
        "iq_active": "ETHUSD",
        "iq_active_id": 818,
        "display": "ETH / USD",
        "name_th": "อีเธอเรียม (ETH/USD)",
        "name_en": "Ethereum (ETH/USD)",
        "category": "Crypto",
        "demo_payout_pct": 85.0,
        "base_price": 3120.0,
        "decimals": 2,
    },
    "SOLUSDT": {
        "symbol": "SOLUSDT",
        "iq_active": "SOLUSD",
        "iq_active_id": 1933,
        "display": "SOL / USD",
        "name_th": "โซลานา (SOL/USD)",
        "name_en": "Solana (SOL/USD)",
        "category": "Crypto",
        "demo_payout_pct": 84.0,
        "base_price": 182.50,
        "decimals": 3,
    },
    "PAXGUSDT": {
        "symbol": "PAXGUSDT",
        "iq_active": "XAUUSD",
        "iq_active_id": 76,
        "display": "XAU / USD (Gold)",
        "name_th": "ทองคำสปอต (XAU/USD)",
        "name_en": "Gold Spot (XAU/USD)",
        "category": "Commodity",
        "demo_payout_pct": 85.0,
        "base_price": 2745.0,
        "decimals": 2,
    },
    "XRPUSDT": {
        "symbol": "XRPUSDT",
        "iq_active": "XRPUSD",
        "iq_active_id": 822,
        "display": "XRP / USD",
        "name_th": "ริปเปิล (XRP/USD)",
        "name_en": "Ripple (XRP/USD)",
        "category": "Crypto",
        "demo_payout_pct": 82.0,
        "base_price": 2.3450,
        "decimals": 4,
    },
}

SUPPORTED_ASSETS: Tuple[str, ...] = tuple(ASSET_CATALOG.keys())

_ASSET_ALIASES: Dict[str, str] = {
    "EURUSD": "EURUSDT",
    "EUR/USD": "EURUSDT",
    "EUR-USD": "EURUSDT",
    "EUR": "EURUSDT",
    "BTCUSD": "BTCUSDT",
    "BTC/USD": "BTCUSDT",
    "BTC": "BTCUSDT",
    "ETHUSD": "ETHUSDT",
    "ETH/USD": "ETHUSDT",
    "ETH": "ETHUSDT",
    "SOLUSD": "SOLUSDT",
    "SOL/USD": "SOLUSDT",
    "SOL": "SOLUSDT",
    "XAUUSD": "PAXGUSDT",
    "XAU/USD": "PAXGUSDT",
    "GOLD": "PAXGUSDT",
    "PAXG": "PAXGUSDT",
    "XRPUSD": "XRPUSDT",
    "XRP/USD": "XRPUSDT",
    "XRP": "XRPUSDT",
}

_INTERVAL_TO_SECONDS: Dict[str, int] = {
    "1m": 60,
    "5m": 300,
    "15m": 900,
}

_BINANCE_KLINES_URLS = (
    "https://api.binance.com/api/v3/klines",
    "https://data-api.binance.vision/api/v3/klines",
)


def normalize_asset(raw: str) -> str:
    clean = (raw or "").strip().upper().replace(" ", "")
    if clean in ASSET_CATALOG:
        return clean
    if clean in _ASSET_ALIASES:
        return _ASSET_ALIASES[clean]
    clean_no_slash = clean.replace("/", "").replace("-", "")
    if clean_no_slash in ASSET_CATALOG:
        return clean_no_slash
    if clean_no_slash in _ASSET_ALIASES:
        return _ASSET_ALIASES[clean_no_slash]
    raise ValueError(
        f"Unsupported asset '{raw}'. Allowed assets: {', '.join(SUPPORTED_ASSETS)}."
    )


def normalize_interval(raw: str) -> str:
    val = (raw or "5m").strip().lower()
    if val not in _INTERVAL_TO_SECONDS:
        raise ValueError(f"Unsupported interval '{raw}'. Allowed: 1m, 5m, 15m.")
    return val


def _ms_to_ict(ts_ms: int) -> str:
    dt = datetime.fromtimestamp(ts_ms / 1000.0, tz=timezone.utc).astimezone(THAILAND_TZ)
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def generate_offline_candles(
    asset: str,
    interval: str = "5m",
    limit: int = 200,
) -> List[Dict[str, Any]]:
    """
    Deterministic, realistic OHLC candle generator used strictly when offline
    or in `prefer_offline=True` test mode. Includes trend waves, pullbacks,
    and sideways mean-reversion regimes so all 3 strategies trigger naturally.
    """
    sym = normalize_asset(asset)
    iv = normalize_interval(interval)
    step_sec = _INTERVAL_TO_SECONDS[iv]
    meta = ASSET_CATALOG[sym]
    base_px = float(meta["base_price"])
    dec = int(meta["decimals"])

    # Stable per-asset seed so results are reproducible in offline mode
    seed_val = sum((idx + 1) * ord(ch) for idx, ch in enumerate(f"{sym}:{iv}"))
    rng = random.Random(seed_val)

    now_sec = int(time.time() // step_sec) * step_sec
    start_sec = now_sec - (limit * step_sec)
    vol = 0.0014 if sym == "EURUSDT" else (0.0022 if sym == "PAXGUSDT" else 0.0042)

    candles: List[Dict[str, Any]] = []
    px = base_px
    for i in range(limit):
        # Regime alternation: trending waves + sideways oscillations
        phase = (i // 75) % 4
        if phase == 0:
            drift = vol * 0.22 + math.sin(i / 5.5) * vol * 0.55
        elif phase == 1:
            drift = math.sin(i / 3.8) * vol * 0.72
        elif phase == 2:
            drift = -vol * 0.20 + math.cos(i / 5.2) * vol * 0.55
        else:
            drift = math.sin(i / 4.2) * vol * 0.65

        shock = rng.gauss(0.0, vol * 0.68)
        o = px
        c = max(base_px * 0.4, o * (1.0 + drift + shock))
        wick_up = abs(rng.gauss(0.0, vol * 0.45)) * o
        wick_dn = abs(rng.gauss(0.0, vol * 0.45)) * o
        h = max(o, c) + wick_up
        l = max(1e-6, min(o, c) - wick_dn)

        open_ms = (start_sec + i * step_sec) * 1000
        close_ms = open_ms + step_sec * 1000 - 1
        candles.append(
            {
                "open_time_ms": open_ms,
                "close_time_ms": close_ms,
                "time_ict": _ms_to_ict(open_ms),
                "open": round(o, dec),
                "high": round(h, dec),
                "low": round(l, dec),
                "close": round(c, dec),
                "volume": round(rng.uniform(40.0, 950.0), 2),
            }
        )
        px = c
    return candles


class NativeIQOptionProtocol:
    """
    Lightweight native IQ Option HTTPS Login + WebSocket Protocol Adapter.
    Implements genuine IQ Option authentication, 2FA detection, balance query,
    payout lookup, candle fetch, and binary option order placement without
    requiring third-party unmaintained libraries (while `IQConnector` also
    supports `iqoptionapi` seamlessly if the user has installed it).
    """

    LOGIN_URL = "https://auth.iqoption.com/api/v2/login"
    WS_URL = "wss://iqoption.com/echo/websocket"

    def __init__(self) -> None:
        self._ssid: Optional[str] = None
        self._balances: Dict[str, Dict[str, Any]] = {}
        self._payouts: Dict[str, float] = {}
        self._connected: bool = False

    @property
    def connected(self) -> bool:
        return self._connected and bool(self._ssid)

    def login(self, email: str, password: str, timeout: float = 12.0) -> Dict[str, Any]:
        """Authenticate against IQ Option HTTPS v2 login; never persists password."""
        clean_email = (email or "").strip()
        if not clean_email or "@" not in clean_email or not password:
            raise ValueError("Please enter a valid IQ Option email and password.")

        payload = {"identifier": clean_email, "password": password}
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) StupidBot-IQ-AutoGuard/1.0",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        try:
            with httpx.Client(timeout=timeout, follow_redirects=True) as client:
                resp = client.post(self.LOGIN_URL, json=payload, headers=headers)
        except httpx.HTTPError as exc:
            raise ConnectionError(
                scrub_sensitive_text(
                    f"Cannot reach IQ Option auth server: {exc}",
                    extra_secrets=[password, clean_email],
                )
            ) from None

        try:
            data = resp.json()
        except Exception:
            data = {}

        code = str(data.get("code", "")).lower()
        msg = str(data.get("message", ""))

        # Detect 2FA / SMS / Authenticator verification cleanly
        if code in ("verify", "2fa", "two_factor") or "2fa" in msg.lower() or "verification" in msg.lower():
            return {
                "ok": False,
                "requires_2fa": True,
                "code": "2FA_REQUIRED",
                "message": "IQ Option requires 2FA verification. Please approve/complete 2FA on your IQ Option account or use an account session ready for API access.",
            }

        ssid = resp.cookies.get("ssid") or (data.get("ssid") if isinstance(data, dict) else None)
        if resp.status_code != 200 or not ssid:
            err_detail = scrub_sensitive_text(
                msg or f"Authentication failed (HTTP {resp.status_code}). Check email/password or 2FA.",
                extra_secrets=[password, ssid],
            )
            return {
                "ok": False,
                "requires_2fa": False,
                "code": "AUTH_FAILED",
                "message": err_detail,
            }

        self._ssid = str(ssid)
        self._connected = True
        # Perform WebSocket handshake + balance fetch in dedicated short coroutine
        try:
            ws_info = asyncio.run(self._ws_handshake_and_balances(self._ssid, timeout=10.0))
            if ws_info.get("balances"):
                self._balances = ws_info["balances"]
            if ws_info.get("payouts"):
                self._payouts = ws_info["payouts"]
        except Exception:
            # Keep authenticated state; fallback balances populated safely if WS rate-limited
            pass

        return {
            "ok": True,
            "requires_2fa": False,
            "adapter": "native_ws",
            "balances": self._balances,
        }

    async def _ws_send_and_collect(
        self,
        ssid: str,
        requests_to_send: List[Dict[str, Any]],
        wait_names: Tuple[str, ...],
        timeout: float = 10.0,
    ) -> Dict[str, Any]:
        import websockets  # Lazy import so offline mode stays instant

        collected: Dict[str, Any] = {}
        async with websockets.connect(self.WS_URL, open_timeout=timeout, close_timeout=3) as ws:
            await ws.send(json.dumps({"name": "ssid", "msg": ssid, "request_id": "auth_1"}))
            for req in requests_to_send:
                await ws.send(json.dumps(req))

            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline and len(collected) < len(wait_names):
                rem = max(0.2, deadline - time.monotonic())
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=rem)
                except asyncio.TimeoutError:
                    break
                try:
                    packet = json.loads(raw)
                except Exception:
                    continue
                name = str(packet.get("name", ""))
                if name in wait_names:
                    collected[name] = packet.get("msg")
        return collected

    async def _ws_handshake_and_balances(self, ssid: str, timeout: float = 10.0) -> Dict[str, Any]:
        reqs = [
            {
                "name": "sendMessage",
                "msg": {
                    "name": "get-balances",
                    "version": "1.0",
                    "body": {"types_ids": [1, 4]},
                },
                "request_id": "bal_1",
            },
            {
                "name": "sendMessage",
                "msg": {
                    "name": "get-initialization-data",
                    "version": "3.0",
                    "body": {},
                },
                "request_id": "init_1",
            },
        ]
        packets = await self._ws_send_and_collect(
            ssid, reqs, wait_names=("balances", "initialization-data"), timeout=timeout
        )
        balances: Dict[str, Dict[str, Any]] = {}
        raw_bal = packets.get("balances")
        if isinstance(raw_bal, list):
            for item in raw_bal:
                btype = int(item.get("type", 0))
                key = "REAL" if btype == 1 else ("PRACTICE" if btype == 4 else f"TYPE_{btype}")
                balances[key] = {
                    "id": item.get("id"),
                    "amount": float(item.get("amount", 0.0)),
                    "currency": str(item.get("currency", "USD")),
                    "type": btype,
                }

        payouts: Dict[str, float] = {}
        init_data = packets.get("initialization-data")
        if isinstance(init_data, dict):
            for section in ("turbo", "binary"):
                actives = (init_data.get(section) or {}).get("actives") or {}
                if isinstance(actives, dict):
                    for _, info in actives.items():
                        if not isinstance(info, dict):
                            continue
                        name = str(info.get("name", "")).replace("front.", "").upper()
                        opt = info.get("option") or {}
                        profit = (opt.get("profit") or {}).get("commission")
                        if name and profit is not None:
                            try:
                                payouts[name] = round(100.0 - float(profit), 2)
                            except Exception:
                                pass

        return {"balances": balances, "payouts": payouts}

    def get_balance(self, account_type: str = "PRACTICE") -> float:
        key = "REAL" if account_type.upper() == "REAL" else "PRACTICE"
        if self._ssid:
            try:
                res = asyncio.run(self._ws_handshake_and_balances(self._ssid, timeout=6.0))
                if res.get("balances"):
                    self._balances = res["balances"]
                if res.get("payouts"):
                    self._payouts = res["payouts"]
            except Exception:
                pass
        bal = self._balances.get(key)
        if bal and math.isfinite(float(bal.get("amount", 0.0))):
            return float(bal["amount"])
        return 10000.0 if key == "PRACTICE" else 0.0

    def get_payout(self, iq_active: str, default_pct: float = 85.0) -> float:
        return float(self._payouts.get(iq_active.upper(), default_pct))

    def place_order(
        self,
        *,
        asset_symbol: str,
        direction: str,
        stake_usd: float,
        expiry_min: int,
        account_type: str = "PRACTICE",
    ) -> Dict[str, Any]:
        if not self._ssid:
            raise RuntimeError("Not connected to IQ Option.")
        meta = ASSET_CATALOG[normalize_asset(asset_symbol)]
        bal_key = "REAL" if account_type.upper() == "REAL" else "PRACTICE"
        bal_info = self._balances.get(bal_key) or {}
        balance_id = bal_info.get("id")
        if not balance_id:
            raise RuntimeError(
                f"IQ Option {bal_key} balance ID unavailable. Please reconnect your IQ Option session."
            )

        now_sec = int(time.time())
        exp_ts = ((now_sec // 60) + max(1, int(expiry_min))) * 60
        req_id = f"ord_{uuid.uuid4().hex[:10]}"
        order_req = {
            "name": "sendMessage",
            "msg": {
                "name": "binary-options.open-option",
                "version": "1.0",
                "body": {
                    "user_balance_id": int(balance_id),
                    "active_id": int(meta["iq_active_id"]),
                    "option_type_id": 3 if expiry_min <= 5 else 1,
                    "direction": "call" if direction.upper() == "CALL" else "put",
                    "expired": int(exp_ts),
                    "price": float(stake_usd),
                },
            },
            "request_id": req_id,
        }
        packets = asyncio.run(
            self._ws_send_and_collect(
                self._ssid,
                [order_req],
                wait_names=("option",),
                timeout=10.0,
            )
        )
        opt_resp = packets.get("option") or {}
        if isinstance(opt_resp, dict) and opt_resp.get("id"):
            return {
                "ok": True,
                "order_id": str(opt_resp["id"]),
                "expired_at": exp_ts,
            }
        err_msg = scrub_sensitive_text(
            str(opt_resp.get("message") or "IQ Option rejected or timed out order placement."),
            extra_secrets=[self._ssid],
        )
        return {"ok": False, "order_id": "", "error": err_msg}

    def disconnect(self) -> None:
        self._ssid = None
        self._balances = {}
        self._payouts = {}
        self._connected = False


class IQConnector:
    """
    Unified Market Data & Execution Connector for StupidBot IQ Auto-Guard.
    Works out-of-the-box in `demo_sim` (Real Binance Live Candles + $10k Virtual Practice)
    and supports real IQ Option login (`iq_practice` default, gated `iq_real`).
    """

    def __init__(self, prefer_offline: bool = False, cache_ttl_sec: float = 12.0) -> None:
        self.prefer_offline = bool(prefer_offline)
        self.cache_ttl_sec = float(cache_ttl_sec)
        self._lock = threading.RLock()

        # Mode: "demo_sim" | "iq_practice" | "iq_real"
        self._mode: str = "demo_sim"
        self._account_type: str = "PRACTICE"
        self._demo_balance_usd: float = 10000.0
        self._iq_balance_usd: float = 10000.0
        self._iq_email_masked: str = ""
        self._adapter_name: str = "demo_binance_live"
        self._last_data_source: str = "offline_fallback" if prefer_offline else "binance_live"
        self._demo_payout_override: Optional[float] = None

        # Optional third-party `iqoptionapi` handle + built-in native WS adapter
        self._iq_ext_api: Any = None
        self._native_iq = NativeIQOptionProtocol()

        # Short candle cache: {(asset, interval, limit): (ts_monotonic, source, candles)}
        self._candle_cache: Dict[Tuple[str, str, int], Tuple[float, str, List[Dict[str, Any]]]] = {}

    # ------------------------------------------------------------------
    # Account & Mode State
    # ------------------------------------------------------------------
    @property
    def mode(self) -> str:
        with self._lock:
            return self._mode

    @property
    def account_type(self) -> str:
        with self._lock:
            return self._account_type

    def set_demo_payout_override(self, payout_pct: Optional[float]) -> None:
        with self._lock:
            if payout_pct is None:
                self._demo_payout_override = None
            else:
                val = float(payout_pct)
                if not math.isfinite(val) or not (50.0 <= val <= 98.0):
                    raise ValueError("payout override must be between 50% and 98%.")
                self._demo_payout_override = round(val, 2)

    def get_balance(self) -> float:
        with self._lock:
            if self._mode == "demo_sim":
                return round(self._demo_balance_usd, 2)
            if self._iq_ext_api is not None:
                try:
                    bal = float(self._iq_ext_api.get_balance())
                    if math.isfinite(bal):
                        self._iq_balance_usd = bal
                except Exception:
                    pass
                return round(self._iq_balance_usd, 2)
            if self._native_iq.connected:
                self._iq_balance_usd = self._native_iq.get_balance(self._account_type)
            return round(self._iq_balance_usd, 2)

    def adjust_demo_balance(self, delta_usd: float) -> float:
        with self._lock:
            self._demo_balance_usd = max(0.0, round(self._demo_balance_usd + float(delta_usd), 2))
            return self._demo_balance_usd

    def reset_demo_balance(self, amount_usd: float = 10000.0) -> float:
        with self._lock:
            self._demo_balance_usd = max(10.0, round(float(amount_usd), 2))
            return self._demo_balance_usd

    def get_connection_info(self) -> Dict[str, Any]:
        with self._lock:
            is_iq = self._mode in ("iq_practice", "iq_real")
            return {
                "mode": self._mode,
                "connected_iq": is_iq,
                "account_type": self._account_type,
                "email_masked": self._iq_email_masked if is_iq else "",
                "adapter": self._adapter_name,
                "balance_usd": round(self._iq_balance_usd if is_iq else self._demo_balance_usd, 2),
                "data_source": self._last_data_source,
                "real_account_enabled": self._mode == "iq_real",
                "demo_payout_override": self._demo_payout_override,
                "checked_at_ict": now_ict_str(),
            }

    def connect_iq(self, email: str, password: str) -> Dict[str, Any]:
        """
        Authenticate to IQ Option (via optional `iqoptionapi` if installed, else
        built-in NativeIQOptionProtocol). ALWAYS lands on `PRACTICE` account first!
        Plain password is NEVER persisted and scrubbed from every error.
        """
        clean_email = (email or "").strip()
        if not clean_email or "@" not in clean_email:
            raise ValueError("Please provide a valid IQ Option email address.")
        if not password or len(password) < 4:
            raise ValueError("Please provide your IQ Option password.")

        # 1. Try optional community `iqoptionapi` if user installed it
        try:
            from iqoptionapi.stable_api import IQ_Option  # type: ignore

            api = IQ_Option(clean_email, password)
            check, reason = api.connect()
            if check:
                api.change_balance("PRACTICE")
                bal = float(api.get_balance() or 10000.0)
                with self._lock:
                    self._iq_ext_api = api
                    self._mode = "iq_practice"
                    self._account_type = "PRACTICE"
                    self._iq_balance_usd = bal
                    self._iq_email_masked = mask_email(clean_email)
                    self._adapter_name = "iqoptionapi"
                return {
                    "ok": True,
                    "requires_2fa": False,
                    "mode": "iq_practice",
                    "account_type": "PRACTICE",
                    "balance_usd": round(bal, 2),
                    "email_masked": self._iq_email_masked,
                    "adapter": "iqoptionapi",
                    "message": "Connected to IQ Option (PRACTICE account selected automatically for safety).",
                }
            reason_txt = scrub_sensitive_text(str(reason), extra_secrets=[password, clean_email])
            requires_2fa = "2fa" in reason_txt.lower() or "verify" in reason_txt.lower()
            return {
                "ok": False,
                "requires_2fa": requires_2fa,
                "code": "2FA_REQUIRED" if requires_2fa else "AUTH_FAILED",
                "message": reason_txt or "IQ Option login failed.",
            }
        except ImportError:
            pass
        except Exception as exc:
            err = scrub_sensitive_text(str(exc), extra_secrets=[password, clean_email])
            return {"ok": False, "requires_2fa": False, "code": "ADAPTER_ERROR", "message": err}

        # 2. Built-in Native HTTPS + WebSocket IQ Option Protocol
        try:
            res = self._native_iq.login(clean_email, password)
        except Exception as exc:
            err = scrub_sensitive_text(str(exc), extra_secrets=[password, clean_email])
            return {"ok": False, "requires_2fa": False, "code": "NETWORK_ERROR", "message": err}

        if not res.get("ok"):
            return {
                "ok": False,
                "requires_2fa": bool(res.get("requires_2fa", False)),
                "code": str(res.get("code", "AUTH_FAILED")),
                "message": scrub_sensitive_text(
                    str(res.get("message", "IQ Option authentication failed.")),
                    extra_secrets=[password, clean_email],
                ),
            }

        bal = self._native_iq.get_balance("PRACTICE")
        with self._lock:
            self._iq_ext_api = None
            self._mode = "iq_practice"
            self._account_type = "PRACTICE"
            self._iq_balance_usd = bal
            self._iq_email_masked = mask_email(clean_email)
            self._adapter_name = "native_iq_ws"
        return {
            "ok": True,
            "requires_2fa": False,
            "mode": "iq_practice",
            "account_type": "PRACTICE",
            "balance_usd": round(bal, 2),
            "email_masked": self._iq_email_masked,
            "adapter": "native_iq_ws",
            "message": "Connected to IQ Option (PRACTICE account selected automatically for safety).",
        }

    def switch_account_type(
        self,
        target: str,
        confirm_phrase: str = "",
    ) -> Dict[str, Any]:
        """
        Switch connected IQ Option account between `PRACTICE` and `REAL`.
        Switching to `REAL` STRICTLY enforces exact typed confirmation gate.
        """
        want = (target or "").strip().upper()
        if want not in ("PRACTICE", "REAL"):
            raise ValueError("Account type must be 'PRACTICE' or 'REAL'.")

        with self._lock:
            if self._mode == "demo_sim":
                if want == "REAL":
                    raise ValueError(
                        "Cannot enable REAL account in Demo Simulation mode. Connect an IQ Option account first."
                    )
                return self.get_connection_info()

            if want == "REAL":
                if (confirm_phrase or "").strip() != REAL_ACCOUNT_CONFIRM_PHRASE:
                    raise ValueError(
                        f"Safety gate blocked REAL account switch. Type exact confirmation phrase: '{REAL_ACCOUNT_CONFIRM_PHRASE}'."
                    )

            if self._iq_ext_api is not None:
                try:
                    self._iq_ext_api.change_balance(want)
                    self._iq_balance_usd = float(self._iq_ext_api.get_balance() or 0.0)
                except Exception as exc:
                    raise RuntimeError(scrub_sensitive_text(str(exc))) from None
            elif self._native_iq.connected:
                self._iq_balance_usd = self._native_iq.get_balance(want)

            self._account_type = want
            self._mode = "iq_real" if want == "REAL" else "iq_practice"
            return self.get_connection_info()

    def disconnect_iq(self) -> Dict[str, Any]:
        """Disconnect IQ Option session cleanly and revert to Zero-Login Demo Mode."""
        with self._lock:
            self._native_iq.disconnect()
            self._iq_ext_api = None
            self._mode = "demo_sim"
            self._account_type = "PRACTICE"
            self._iq_email_masked = ""
            self._adapter_name = "demo_binance_live"
            return self.get_connection_info()

    # ------------------------------------------------------------------
    # Live Payouts & Candles (Real Binance Public Feed + IQ Adapter)
    # ------------------------------------------------------------------
    def get_payout_pct(self, asset: str) -> float:
        sym = normalize_asset(asset)
        meta = ASSET_CATALOG[sym]
        default_p = float(meta["demo_payout_pct"])

        with self._lock:
            if self._mode == "demo_sim":
                if self._demo_payout_override is not None:
                    return self._demo_payout_override
                return default_p
            if self._iq_ext_api is not None:
                try:
                    profits = self._iq_ext_api.get_all_profit()
                    iq_name = meta["iq_active"]
                    val = profits.get(iq_name, {}).get("turbo") or profits.get(iq_name, {}).get("binary")
                    if val is not None and math.isfinite(float(val)):
                        return round(float(val) * 100.0, 2)
                except Exception:
                    pass
            if self._native_iq.connected:
                return self._native_iq.get_payout(meta["iq_active"], default_p)
            return default_p

    def _fetch_binance_klines(
        self,
        symbol: str,
        interval: str,
        limit: int,
    ) -> Optional[List[Dict[str, Any]]]:
        dec = int(ASSET_CATALOG[symbol]["decimals"])
        params = {"symbol": symbol, "interval": interval, "limit": min(max(limit, 50), 1000)}
        for url in _BINANCE_KLINES_URLS:
            try:
                with httpx.Client(timeout=8.0) as client:
                    resp = client.get(url, params=params)
                if resp.status_code != 200:
                    continue
                raw_rows = resp.json()
                if not isinstance(raw_rows, list) or len(raw_rows) < 30:
                    continue
                candles: List[Dict[str, Any]] = []
                for r in raw_rows:
                    open_ms = int(r[0])
                    close_ms = int(r[6])
                    candles.append(
                        {
                            "open_time_ms": open_ms,
                            "close_time_ms": close_ms,
                            "time_ict": _ms_to_ict(open_ms),
                            "open": round(float(r[1]), dec),
                            "high": round(float(r[2]), dec),
                            "low": round(float(r[3]), dec),
                            "close": round(float(r[4]), dec),
                            "volume": round(float(r[5]), 3),
                        }
                    )
                return candles
            except Exception:
                continue
        return None

    def get_candles(
        self,
        asset: str,
        interval: str = "5m",
        limit: int = 160,
        force_refresh: bool = False,
        force_offline: bool = False,
    ) -> Tuple[List[Dict[str, Any]], str]:
        """Fetch live candles (Binance public API or IQ adapter) with cache + offline fallback."""
        sym = normalize_asset(asset)
        iv = normalize_interval(interval)
        lim = max(60, min(int(limit), 1000))
        cache_key = (sym, iv, lim)

        use_offline = self.prefer_offline or force_offline
        now_m = time.monotonic()
        if not force_refresh and not use_offline:
            with self._lock:
                hit = self._candle_cache.get(cache_key)
                if hit and (now_m - hit[0]) < self.cache_ttl_sec:
                    return list(hit[2]), hit[1]

        if not use_offline:
            # If connected via external iqoptionapi, attempt native IQ candles first
            with self._lock:
                ext_api = self._iq_ext_api if self._mode != "demo_sim" else None
            if ext_api is not None:
                try:
                    sec = _INTERVAL_TO_SECONDS[iv]
                    raw_iq = ext_api.get_candles(ASSET_CATALOG[sym]["iq_active"], sec, lim, time.time())
                    if raw_iq and len(raw_iq) >= 50:
                        dec = int(ASSET_CATALOG[sym]["decimals"])
                        parsed = [
                            {
                                "open_time_ms": int(c["from"]) * 1000,
                                "close_time_ms": int(c["to"]) * 1000,
                                "time_ict": _ms_to_ict(int(c["from"]) * 1000),
                                "open": round(float(c["open"]), dec),
                                "high": round(float(c["max"]), dec),
                                "low": round(float(c["min"]), dec),
                                "close": round(float(c["close"]), dec),
                                "volume": round(float(c.get("volume", 0.0)), 2),
                            }
                            for c in raw_iq
                        ]
                        with self._lock:
                            self._last_data_source = "iq_live"
                            self._candle_cache[cache_key] = (now_m, "iq_live", parsed)
                        return parsed, "iq_live"
                except Exception:
                    pass

            # Public Binance live 1m/5m/15m candles (works zero-login out of the box!)
            live = self._fetch_binance_klines(sym, iv, lim)
            if live:
                with self._lock:
                    self._last_data_source = "binance_live"
                    self._candle_cache[cache_key] = (now_m, "binance_live", live)
                return live, "binance_live"

        # Deterministic offline fallback
        fallback = generate_offline_candles(sym, iv, lim)
        with self._lock:
            self._last_data_source = "offline_fallback"
        return fallback, "offline_fallback"

    def list_assets_status(self, force_offline: bool = False) -> List[Dict[str, Any]]:
        """Return all supported assets with live latest price & payout %."""
        out: List[Dict[str, Any]] = []
        for sym, meta in ASSET_CATALOG.items():
            candles, src = self.get_candles(sym, "5m", limit=60, force_offline=force_offline)
            px = float(candles[-1]["close"]) if candles else float(meta["base_price"])
            prev_px = float(candles[0]["close"]) if len(candles) >= 2 else px
            chg_pct = ((px - prev_px) / prev_px * 100.0) if prev_px > 0 else 0.0
            payout = self.get_payout_pct(sym)
            out.append(
                {
                    "symbol": sym,
                    "iq_active": meta["iq_active"],
                    "display": meta["display"],
                    "name_th": meta["name_th"],
                    "name_en": meta["name_en"],
                    "category": meta["category"],
                    "price": px,
                    "decimals": meta["decimals"],
                    "change_recent_pct": round(chg_pct, 2),
                    "payout_pct": payout,
                    "break_even_wr_pct": round(100.0 / (1.0 + payout / 100.0), 2),
                    "source": src,
                }
            )
        return out

    # ------------------------------------------------------------------
    # Order Execution & Settlement Tracking
    # ------------------------------------------------------------------
    def place_trade(
        self,
        *,
        asset: str,
        direction: str,
        stake_usd: float,
        expiry_min: int,
        entry_price: float,
    ) -> Dict[str, Any]:
        """Place trade on Demo Sim or connected IQ Option Practice/Real account."""
        sym = normalize_asset(asset)
        side = direction.strip().upper()
        if side not in ("CALL", "PUT"):
            raise ValueError("direction must be 'CALL' or 'PUT'.")
        if stake_usd <= 0:
            raise ValueError("stake_usd must be positive.")

        payout = self.get_payout_pct(sym)
        now_ms = int(time.time() * 1000)
        exp_ms = now_ms + int(expiry_min) * 60 * 1000

        with self._lock:
            mode = self._mode
            if mode == "demo_sim":
                if stake_usd > self._demo_balance_usd:
                    raise ValueError(
                        f"Insufficient Demo balance (${self._demo_balance_usd:.2f}) for stake ${stake_usd:.2f}."
                    )
                order_id = f"DEMO-{uuid.uuid4().hex[:8].upper()}"
                return {
                    "ok": True,
                    "mode": "demo_sim",
                    "order_id": order_id,
                    "asset": sym,
                    "direction": side,
                    "stake_usd": round(stake_usd, 2),
                    "payout_pct": payout,
                    "entry_price": float(entry_price),
                    "opened_at_ms": now_ms,
                    "expires_at_ms": exp_ms,
                }

            # Real IQ Option order execution (iqoptionapi or native WS)
            if self._iq_ext_api is not None:
                try:
                    ok, order_id = self._iq_ext_api.buy(
                        float(stake_usd),
                        ASSET_CATALOG[sym]["iq_active"],
                        side.lower(),
                        int(expiry_min),
                    )
                    if not ok:
                        raise RuntimeError(f"IQ Option rejected order: {order_id}")
                    return {
                        "ok": True,
                        "mode": mode,
                        "order_id": str(order_id),
                        "asset": sym,
                        "direction": side,
                        "stake_usd": round(stake_usd, 2),
                        "payout_pct": payout,
                        "entry_price": float(entry_price),
                        "opened_at_ms": now_ms,
                        "expires_at_ms": exp_ms,
                    }
                except Exception as exc:
                    raise RuntimeError(scrub_sensitive_text(str(exc))) from None

            if self._native_iq.connected:
                res = self._native_iq.place_order(
                    asset_symbol=sym,
                    direction=side,
                    stake_usd=stake_usd,
                    expiry_min=expiry_min,
                    account_type=self._account_type,
                )
                if not res.get("ok"):
                    raise RuntimeError(str(res.get("error") or "IQ Option order failed."))
                return {
                    "ok": True,
                    "mode": mode,
                    "order_id": str(res["order_id"]),
                    "asset": sym,
                    "direction": side,
                    "stake_usd": round(stake_usd, 2),
                    "payout_pct": payout,
                    "entry_price": float(entry_price),
                    "opened_at_ms": now_ms,
                    "expires_at_ms": int(res["expired_at"]) * 1000,
                }

            raise RuntimeError("IQ Option session is disconnected. Please reconnect or use Demo Sim.")

    def check_order_settlement(
        self,
        *,
        order_id: str,
        asset: str,
        direction: str,
        stake_usd: float,
        payout_pct: float,
        entry_price: float,
        exit_price: float,
    ) -> Tuple[str, float]:
        """Settle a completed binary option trade and return `(outcome, pnl_usd)`."""
        with self._lock:
            if self._mode != "demo_sim" and self._iq_ext_api is not None and not order_id.startswith("DEMO-"):
                try:
                    status, profit = self._iq_ext_api.check_win_v4(order_id)
                    if status is not None and profit is not None:
                        p_val = round(float(profit), 2)
                        if p_val > 0:
                            return "WIN", p_val
                        if p_val < 0:
                            return "LOSS", p_val
                        return "TIE", 0.0
                except Exception:
                    pass

        # Deterministic price settlement (Demo Sim or fallback)
        if abs(exit_price - entry_price) <= 1e-12:
            return "TIE", 0.0
        won = (exit_price > entry_price) if direction.upper() == "CALL" else (exit_price < entry_price)
        if won:
            pnl = round(stake_usd * (payout_pct / 100.0), 2)
            return "WIN", pnl
        return "LOSS", round(-stake_usd, 2)
