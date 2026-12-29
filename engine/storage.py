"""
StupidBot IQ Auto-Guard v1.0.0 — Frozen-Safe SQLite Trade Journal,
Session Ledger, Secret Scrubbing, and Formula-Safe CSV/JSON Export.

Path Resolution Policy (Frozen-Safe from Day 1):
  - Read-only bundled assets (`static/`, `brand/`):
      `Path(sys._MEIPASS)` when frozen, else repository root.
  - Writable runtime files (`data/iq_autoguard.db`):
      `Path(sys.executable).resolve().parent` when frozen, else repository root.
"""

from __future__ import annotations

from contextlib import contextmanager
import csv
import io
import json
import math
import re
import sqlite3
import sys
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Optional, Tuple

THAILAND_TZ = timezone(timedelta(hours=7))
APP_VERSION = "1.0.0"

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r", "\n")

# Patterns scrubbed from outgoing logs/errors so credentials & session tokens never leak
_SCRUB_PATTERNS = (
    re.compile(r'("?(?:password|passwd|pwd|ssid|token|secret|authorization|cookie)"?\s*[:=]\s*"?)([^"\s,;&}\]]+)', re.IGNORECASE),
    re.compile(r"(?:password|passwd|pwd|ssid|token|secret|auth)[=:\s]+[^\s,;\"'&]+", re.IGNORECASE),
    re.compile(r"Bearer\s+[A-Za-z0-9._\-]+", re.IGNORECASE),
    re.compile(r"ssid=[A-Za-z0-9._\-]+", re.IGNORECASE),
)


def resolve_app_paths(
    frozen: Optional[bool] = None,
    meipass: Optional[str | Path] = None,
    executable: Optional[str | Path] = None,
) -> Tuple[Path, Path]:
    """
    Resolve `(bundle_dir, runtime_dir)` safely for both Python source execution
    and PyInstaller standalone `.exe` execution.
    """
    is_frozen = bool(getattr(sys, "frozen", False)) if frozen is None else bool(frozen)
    if is_frozen:
        mp = meipass if meipass is not None else getattr(sys, "_MEIPASS", None)
        exe = executable if executable is not None else sys.executable
        runtime_dir = Path(exe).resolve().parent
        bundle_dir = Path(mp).resolve() if mp else runtime_dir
        return bundle_dir, runtime_dir

    repo_root = Path(__file__).resolve().parent.parent
    return repo_root, repo_root


BUNDLE_DIR, RUNTIME_DIR = resolve_app_paths()
STATIC_DIR = BUNDLE_DIR / "static"
BRAND_DIR = BUNDLE_DIR / "brand"
DEFAULT_DB_PATH = RUNTIME_DIR / "data" / "iq_autoguard.db"


def now_ict_str() -> str:
    return datetime.now(THAILAND_TZ).strftime("%Y-%m-%d %H:%M:%S ICT")


def sanitize_csv_cell(value: Any) -> str:
    """
    Neutralize CSV / Excel formula injection by prefixing dangerous leading
    characters (`=`, `+`, `-`, `@`, `\\t`, `\\r`, `\\n`) with a single quote `'`.
    """
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        if not math.isfinite(float(value)):
            return "0"
        return str(value)
    text = str(value)
    stripped = text.lstrip(" ")
    if stripped and stripped[0] in _FORMULA_PREFIXES:
        return "'" + text
    if text and text[0] in _FORMULA_PREFIXES:
        return "'" + text
    return text


def scrub_sensitive_text(
    message: str,
    extra_secrets: Optional[Iterable[Optional[str]]] = None,
) -> str:
    """Scrub passwords, SSIDs, auth tokens, and explicit secrets from error strings."""
    cleaned = str(message or "")
    if extra_secrets:
        for secret in extra_secrets:
            s = str(secret or "")
            if len(s) >= 2:
                cleaned = cleaned.replace(s, "[REDACTED]")
    for pat in _SCRUB_PATTERNS:
        if pat.groups >= 2:
            cleaned = pat.sub(r"\1[REDACTED]", cleaned)
        else:
            cleaned = pat.sub("[REDACTED]", cleaned)
    return cleaned[:280]


def mask_email(email: str) -> str:
    """Mask email address for UI display while keeping it recognizable."""
    raw = (email or "").strip()
    if "@" not in raw:
        return "***" if raw else ""
    local, domain = raw.split("@", 1)
    if len(local) <= 2:
        masked_local = local[:1] + "***"
    else:
        masked_local = local[:2] + "***" + local[-1:]
    return f"{masked_local}@{domain}"


class IQAutoGuardStorage:
    """Thread-safe SQLite store for Trade Journal, Bot Sessions, and Guard Events."""

    def __init__(self, db_path: Optional[Path | str] = None) -> None:
        self.db_path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    @contextmanager
    def _session(self) -> Iterator[sqlite3.Connection]:
        """Thread-safe SQLite session that commits/rolls back AND always closes the handle."""
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    yield conn
            finally:
                conn.close()

    def _init_schema(self) -> None:
        with self._session() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    timestamp_ict TEXT NOT NULL,
                    opened_at_ms INTEGER NOT NULL,
                    settled_at_ms INTEGER,
                    mode TEXT NOT NULL,
                    asset TEXT NOT NULL,
                    strategy TEXT NOT NULL,
                    direction TEXT NOT NULL,
                    expiry_min INTEGER NOT NULL,
                    stake_usd REAL NOT NULL,
                    payout_pct REAL NOT NULL,
                    entry_price REAL NOT NULL,
                    exit_price REAL,
                    outcome TEXT NOT NULL DEFAULT 'OPEN',
                    pnl_usd REAL NOT NULL DEFAULT 0.0,
                    running_daily_pnl_usd REAL NOT NULL DEFAULT 0.0,
                    balance_after_usd REAL NOT NULL DEFAULT 0.0,
                    stop_reason TEXT NOT NULL DEFAULT '',
                    signal_reason TEXT NOT NULL DEFAULT '',
                    broker_order_id TEXT NOT NULL DEFAULT '',
                    notes TEXT NOT NULL DEFAULT ''
                );
                CREATE INDEX IF NOT EXISTS idx_trades_time ON trades(id DESC);
                CREATE INDEX IF NOT EXISTS idx_trades_filters ON trades(strategy, outcome, mode);

                CREATE TABLE IF NOT EXISTS bot_sessions (
                    session_id TEXT PRIMARY KEY,
                    started_at_ict TEXT NOT NULL,
                    stopped_at_ict TEXT,
                    mode TEXT NOT NULL,
                    asset TEXT NOT NULL,
                    strategy TEXT NOT NULL,
                    starting_balance_usd REAL NOT NULL,
                    ending_balance_usd REAL NOT NULL,
                    daily_pnl_usd REAL NOT NULL DEFAULT 0.0,
                    trades_count INTEGER NOT NULL DEFAULT 0,
                    wins INTEGER NOT NULL DEFAULT 0,
                    losses INTEGER NOT NULL DEFAULT 0,
                    ties INTEGER NOT NULL DEFAULT 0,
                    stop_reason TEXT NOT NULL DEFAULT '',
                    config_json TEXT NOT NULL DEFAULT '{}'
                );
                CREATE INDEX IF NOT EXISTS idx_sessions_started ON bot_sessions(started_at_ict DESC);
                """
            )

    @staticmethod
    def _trade_row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": int(row["id"]),
            "session_id": str(row["session_id"]),
            "timestamp_ict": str(row["timestamp_ict"]),
            "opened_at_ms": int(row["opened_at_ms"]),
            "settled_at_ms": int(row["settled_at_ms"]) if row["settled_at_ms"] is not None else None,
            "mode": str(row["mode"]),
            "asset": str(row["asset"]),
            "strategy": str(row["strategy"]),
            "direction": str(row["direction"]),
            "expiry_min": int(row["expiry_min"]),
            "stake_usd": round(float(row["stake_usd"]), 2),
            "payout_pct": round(float(row["payout_pct"]), 2),
            "entry_price": float(row["entry_price"]),
            "exit_price": float(row["exit_price"]) if row["exit_price"] is not None else None,
            "outcome": str(row["outcome"]),
            "pnl_usd": round(float(row["pnl_usd"]), 2),
            "running_daily_pnl_usd": round(float(row["running_daily_pnl_usd"]), 2),
            "balance_after_usd": round(float(row["balance_after_usd"]), 2),
            "stop_reason": str(row["stop_reason"]),
            "signal_reason": str(row["signal_reason"]),
            "broker_order_id": str(row["broker_order_id"]),
            "notes": str(row["notes"]),
        }

    def record_trade(
        self,
        *,
        session_id: str,
        mode: str,
        asset: str,
        strategy: str,
        direction: str,
        expiry_min: int,
        stake_usd: float,
        payout_pct: float,
        entry_price: float,
        outcome: str = "OPEN",
        exit_price: Optional[float] = None,
        pnl_usd: float = 0.0,
        running_daily_pnl_usd: float = 0.0,
        balance_after_usd: float = 0.0,
        stop_reason: str = "",
        signal_reason: str = "",
        broker_order_id: str = "",
        notes: str = "",
        opened_at_ms: Optional[int] = None,
        settled_at_ms: Optional[int] = None,
        timestamp_ict: Optional[str] = None,
    ) -> Dict[str, Any]:
        ts_str = timestamp_ict or now_ict_str()
        now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
        open_ms = int(opened_at_ms) if opened_at_ms is not None else now_ms
        settle_ms = int(settled_at_ms) if settled_at_ms is not None else (now_ms if outcome != "OPEN" else None)

        with self._session() as conn:
            cur = conn.execute(
                """
                INSERT INTO trades (
                    session_id, timestamp_ict, opened_at_ms, settled_at_ms,
                    mode, asset, strategy, direction, expiry_min,
                    stake_usd, payout_pct, entry_price, exit_price,
                    outcome, pnl_usd, running_daily_pnl_usd, balance_after_usd,
                    stop_reason, signal_reason, broker_order_id, notes
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(session_id)[:64],
                    ts_str,
                    open_ms,
                    settle_ms,
                    str(mode)[:24],
                    str(asset)[:24],
                    str(strategy)[:32],
                    str(direction).upper()[:8],
                    int(expiry_min),
                    float(stake_usd),
                    float(payout_pct),
                    float(entry_price),
                    float(exit_price) if exit_price is not None else None,
                    str(outcome).upper()[:12],
                    float(pnl_usd),
                    float(running_daily_pnl_usd),
                    float(balance_after_usd),
                    str(stop_reason)[:48],
                    scrub_sensitive_text(signal_reason)[:240],
                    str(broker_order_id)[:64],
                    scrub_sensitive_text(notes)[:300],
                ),
            )
            tid = int(cur.lastrowid)
            row = conn.execute("SELECT * FROM trades WHERE id = ?", (tid,)).fetchone()
            return self._trade_row_to_dict(row)

    def settle_trade(
        self,
        trade_id: int,
        *,
        exit_price: float,
        outcome: str,
        pnl_usd: float,
        running_daily_pnl_usd: float,
        balance_after_usd: float,
        stop_reason: str = "",
        settled_at_ms: Optional[int] = None,
    ) -> Optional[Dict[str, Any]]:
        now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
        s_ms = int(settled_at_ms) if settled_at_ms is not None else now_ms
        with self._session() as conn:
            cur = conn.execute(
                """
                UPDATE trades
                SET exit_price = ?, outcome = ?, pnl_usd = ?,
                    running_daily_pnl_usd = ?, balance_after_usd = ?,
                    stop_reason = ?, settled_at_ms = ?
                WHERE id = ?
                """,
                (
                    float(exit_price),
                    str(outcome).upper()[:12],
                    float(pnl_usd),
                    float(running_daily_pnl_usd),
                    float(balance_after_usd),
                    str(stop_reason)[:48],
                    s_ms,
                    int(trade_id),
                ),
            )
            if cur.rowcount == 0:
                return None
            row = conn.execute("SELECT * FROM trades WHERE id = ?", (int(trade_id),)).fetchone()
            return self._trade_row_to_dict(row) if row else None

    def get_trade(self, trade_id: int) -> Optional[Dict[str, Any]]:
        with self._session() as conn:
            row = conn.execute("SELECT * FROM trades WHERE id = ?", (int(trade_id),)).fetchone()
            return self._trade_row_to_dict(row) if row else None

    def list_trades(
        self,
        strategy: Optional[str] = None,
        outcome: Optional[str] = None,
        mode: Optional[str] = None,
        asset: Optional[str] = None,
        limit: int = 250,
    ) -> List[Dict[str, Any]]:
        safe_limit = max(1, min(int(limit), 1000))
        clauses: List[str] = []
        params: List[Any] = []
        if strategy and strategy.strip().lower() not in ("", "all"):
            clauses.append("strategy = ?")
            params.append(strategy.strip().lower())
        if outcome and outcome.strip().upper() not in ("", "ALL"):
            clauses.append("outcome = ?")
            params.append(outcome.strip().upper())
        if mode and mode.strip().lower() not in ("", "all"):
            clauses.append("mode = ?")
            params.append(mode.strip().lower())
        if asset and asset.strip().upper() not in ("", "ALL"):
            clauses.append("asset = ?")
            params.append(asset.strip().upper())

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"SELECT * FROM trades {where_sql} ORDER BY id DESC LIMIT ?"
        params.append(safe_limit)

        with self._session() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [self._trade_row_to_dict(r) for r in rows]

    def delete_trade(self, trade_id: int) -> bool:
        with self._session() as conn:
            cur = conn.execute("DELETE FROM trades WHERE id = ?", (int(trade_id),))
            return cur.rowcount > 0

    def upsert_session(
        self,
        *,
        session_id: str,
        started_at_ict: str,
        stopped_at_ict: Optional[str],
        mode: str,
        asset: str,
        strategy: str,
        starting_balance_usd: float,
        ending_balance_usd: float,
        daily_pnl_usd: float,
        trades_count: int,
        wins: int,
        losses: int,
        ties: int,
        stop_reason: str,
        config: Dict[str, Any],
    ) -> None:
        # Strip any potentially sensitive keys defensively before serializing config
        safe_cfg = {
            k: v
            for k, v in (config or {}).items()
            if not any(s in k.lower() for s in ("pass", "secret", "token", "ssid", "email"))
        }
        cfg_json = json.dumps(safe_cfg, ensure_ascii=False)
        with self._session() as conn:
            conn.execute(
                """
                INSERT INTO bot_sessions (
                    session_id, started_at_ict, stopped_at_ict, mode, asset, strategy,
                    starting_balance_usd, ending_balance_usd, daily_pnl_usd,
                    trades_count, wins, losses, ties, stop_reason, config_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET
                    stopped_at_ict = excluded.stopped_at_ict,
                    ending_balance_usd = excluded.ending_balance_usd,
                    daily_pnl_usd = excluded.daily_pnl_usd,
                    trades_count = excluded.trades_count,
                    wins = excluded.wins,
                    losses = excluded.losses,
                    ties = excluded.ties,
                    stop_reason = excluded.stop_reason,
                    config_json = excluded.config_json
                """,
                (
                    session_id[:64],
                    started_at_ict,
                    stopped_at_ict,
                    mode[:24],
                    asset[:24],
                    strategy[:32],
                    float(starting_balance_usd),
                    float(ending_balance_usd),
                    float(daily_pnl_usd),
                    int(trades_count),
                    int(wins),
                    int(losses),
                    int(ties),
                    str(stop_reason)[:48],
                    cfg_json,
                ),
            )

    def list_sessions(self, limit: int = 30) -> List[Dict[str, Any]]:
        safe_limit = max(1, min(int(limit), 200))
        with self._session() as conn:
            rows = conn.execute(
                "SELECT * FROM bot_sessions ORDER BY started_at_ict DESC LIMIT ?",
                (safe_limit,),
            ).fetchall()
            out: List[Dict[str, Any]] = []
            for r in rows:
                out.append(
                    {
                        "session_id": str(r["session_id"]),
                        "started_at_ict": str(r["started_at_ict"]),
                        "stopped_at_ict": str(r["stopped_at_ict"]) if r["stopped_at_ict"] else None,
                        "mode": str(r["mode"]),
                        "asset": str(r["asset"]),
                        "strategy": str(r["strategy"]),
                        "starting_balance_usd": round(float(r["starting_balance_usd"]), 2),
                        "ending_balance_usd": round(float(r["ending_balance_usd"]), 2),
                        "daily_pnl_usd": round(float(r["daily_pnl_usd"]), 2),
                        "trades_count": int(r["trades_count"]),
                        "wins": int(r["wins"]),
                        "losses": int(r["losses"]),
                        "ties": int(r["ties"]),
                        "stop_reason": str(r["stop_reason"]),
                    }
                )
            return out

    def get_journal_summary(
        self,
        strategy: Optional[str] = None,
        outcome: Optional[str] = None,
        mode: Optional[str] = None,
        asset: Optional[str] = None,
    ) -> Dict[str, Any]:
        trades = self.list_trades(
            strategy=strategy, outcome=outcome, mode=mode, asset=asset, limit=1000
        )
        settled = [t for t in trades if t["outcome"] in ("WIN", "LOSS", "TIE")]
        wins = sum(1 for t in settled if t["outcome"] == "WIN")
        losses = sum(1 for t in settled if t["outcome"] == "LOSS")
        ties = sum(1 for t in settled if t["outcome"] == "TIE")
        decisive = wins + losses
        win_rate = (wins / decisive * 100.0) if decisive > 0 else 0.0
        total_pnl = sum(float(t["pnl_usd"]) for t in settled)
        total_staked = sum(float(t["stake_usd"]) for t in settled)
        avg_payout = (
            sum(float(t["payout_pct"]) for t in settled) / len(settled)
            if settled
            else 85.0
        )
        be_wr = (100.0 / (1.0 + avg_payout / 100.0)) if avg_payout > 0 else 54.05

        # Streaks computed chronologically
        best_win_streak = 0
        worst_loss_streak = 0
        cur_w = 0
        cur_l = 0
        for t in reversed(settled):
            if t["outcome"] == "WIN":
                cur_w += 1
                cur_l = 0
                best_win_streak = max(best_win_streak, cur_w)
            elif t["outcome"] == "LOSS":
                cur_l += 1
                cur_w = 0
                worst_loss_streak = max(worst_loss_streak, cur_l)
            else:
                cur_w = 0
                cur_l = 0

        gross_profit = sum(float(t["pnl_usd"]) for t in settled if t["pnl_usd"] > 0)
        gross_loss = abs(sum(float(t["pnl_usd"]) for t in settled if t["pnl_usd"] < 0))
        profit_factor = round(gross_profit / gross_loss, 2) if gross_loss > 0 else (round(gross_profit, 2) if gross_profit > 0 else 0.0)

        return {
            "total_trades": len(trades),
            "settled_trades": len(settled),
            "open_trades": len(trades) - len(settled),
            "wins": wins,
            "losses": losses,
            "ties": ties,
            "win_rate_pct": round(win_rate, 2),
            "avg_payout_pct": round(avg_payout, 2),
            "break_even_win_rate_pct": round(be_wr, 2),
            "total_pnl_usd": round(total_pnl, 2),
            "total_staked_usd": round(total_staked, 2),
            "roi_on_turnover_pct": round((total_pnl / total_staked * 100.0), 2) if total_staked > 0 else 0.0,
            "profit_factor": profit_factor,
            "best_win_streak": best_win_streak,
            "worst_loss_streak": worst_loss_streak,
        }

    def export_trades_csv(
        self,
        strategy: Optional[str] = None,
        outcome: Optional[str] = None,
        mode: Optional[str] = None,
    ) -> str:
        trades = self.list_trades(strategy=strategy, outcome=outcome, mode=mode, limit=1000)
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            [
                "ID",
                "Timestamp_ICT",
                "Session_ID",
                "Mode",
                "Asset",
                "Strategy",
                "Direction",
                "Expiry_Min",
                "Stake_USD",
                "Payout_Pct",
                "Entry_Price",
                "Exit_Price",
                "Outcome",
                "PnL_USD",
                "Running_Daily_PnL_USD",
                "Balance_After_USD",
                "Stop_Reason",
                "Signal_Reason",
                "Notes",
            ]
        )
        for t in trades:
            writer.writerow(
                [
                    sanitize_csv_cell(t["id"]),
                    sanitize_csv_cell(t["timestamp_ict"]),
                    sanitize_csv_cell(t["session_id"]),
                    sanitize_csv_cell(t["mode"]),
                    sanitize_csv_cell(t["asset"]),
                    sanitize_csv_cell(t["strategy"]),
                    sanitize_csv_cell(t["direction"]),
                    sanitize_csv_cell(t["expiry_min"]),
                    sanitize_csv_cell(t["stake_usd"]),
                    sanitize_csv_cell(t["payout_pct"]),
                    sanitize_csv_cell(t["entry_price"]),
                    sanitize_csv_cell(t["exit_price"] if t["exit_price"] is not None else ""),
                    sanitize_csv_cell(t["outcome"]),
                    sanitize_csv_cell(t["pnl_usd"]),
                    sanitize_csv_cell(t["running_daily_pnl_usd"]),
                    sanitize_csv_cell(t["balance_after_usd"]),
                    sanitize_csv_cell(t["stop_reason"]),
                    sanitize_csv_cell(t["signal_reason"]),
                    sanitize_csv_cell(t["notes"]),
                ]
            )
        return "\ufeff" + buf.getvalue()

    def export_trades_json(self) -> Dict[str, Any]:
        return {
            "app": "StupidBot IQ Auto-Guard",
            "version": APP_VERSION,
            "exported_at_ict": now_ict_str(),
            "summary": self.get_journal_summary(),
            "trades": self.list_trades(limit=1000),
            "sessions": self.list_sessions(limit=50),
        }
