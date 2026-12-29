"""
StupidBot IQ Auto-Guard v1.0.0 — Automated Trading Bot Engine with Hard Risk Guards.

Implements:
  - Fixed Flat Stake ($1..$500, default $10) — ZERO reckless Martingale!
  - Hard Daily Take Profit Target (`daily_tp_usd`) -> automatic HALT + celebration banner!
  - Hard Daily Stop Loss Limit (`daily_sl_usd`) -> automatic HALT + capital protection alert!
  - Max Consecutive Losses Circuit Breaker (`max_consec_losses`, default 3) -> automatic HALT!
  - Minimum Payout Gate (`min_payout_pct >= 80%`) -> blocks negative-expectancy entries!
  - Cooldown Between Trades (`1–15 min`) -> prevents rapid overtrading!
  - 1-Click Emergency STOP button -> instant thread halt + session persistence!
  - Persistent SQLite Trade Journal & Session Ledger on every trade and settlement.
"""

from __future__ import annotations

import threading
import time
import uuid
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional

from engine.iq_connector import ASSET_CATALOG, IQConnector, normalize_asset
from engine.math_lab import break_even_win_rate
from engine.storage import IQAutoGuardStorage, now_ict_str, scrub_sensitive_text
from engine.strategies import (
    STRATEGIES_META,
    build_live_chart_payload,
    evaluate_latest_signal,
    normalize_strategy,
)


@dataclass
class BotConfig:
    asset: str = "BTCUSDT"
    strategy: str = "trend_pullback"
    expiry_min: int = 5
    stake_usd: float = 10.0
    daily_tp_usd: float = 50.0
    daily_sl_usd: float = 30.0
    max_consec_losses: int = 3
    min_payout_pct: float = 80.0
    cooldown_min: int = 2

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class AutoGuardBotRunner:
    """Thread-safe automated trading runner with hard daily SL/TP & tilt kill-switches."""

    def __init__(
        self,
        connector: IQConnector,
        storage: IQAutoGuardStorage,
        poll_interval_sec: float = 5.0,
    ) -> None:
        self.connector = connector
        self.storage = storage
        self.poll_interval_sec = max(0.5, float(poll_interval_sec))
        self._lock = threading.RLock()

        self.config = BotConfig()
        self.state: str = "IDLE"  # IDLE | RUNNING | STOPPED_TP | STOPPED_SL | STOPPED_CONSEC_LOSS | STOPPED_MANUAL
        self.stop_reason: str = ""
        self.stop_banner_th: str = ""
        self.stop_banner_en: str = ""

        self.session_id: str = f"SES-{uuid.uuid4().hex[:8].upper()}"
        self.session_started_at: str = now_ict_str()
        self.starting_balance_usd: float = self.connector.get_balance()

        self.daily_pnl_usd: float = 0.0
        self.consecutive_losses: int = 0
        self.session_trades: int = 0
        self.session_wins: int = 0
        self.session_losses: int = 0
        self.session_ties: int = 0
        self.cooldown_until_ts: float = 0.0

        self.pending_trade: Optional[Dict[str, Any]] = None
        self.events: List[Dict[str, Any]] = []
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

        self._push_event(
            "info",
            "พร้อมทำงานในโหมด Demo Live Sim ($10,000) — กด Start Auto-Bot ได้ทันทีไม่ต้องล็อกอิน",
            "Ready in Zero-Login Demo Live Sim ($10,000) — click Start Auto-Bot anytime.",
        )

    # ------------------------------------------------------------------
    # Event Feed & Configuration
    # ------------------------------------------------------------------
    def _push_event(self, level: str, msg_th: str, msg_en: str) -> None:
        self.events.insert(
            0,
            {
                "time_ict": now_ict_str(),
                "level": level,
                "message_th": scrub_sensitive_text(msg_th),
                "message_en": scrub_sensitive_text(msg_en),
            },
        )
        if len(self.events) > 40:
            self.events = self.events[:40]

    def update_config(
        self,
        *,
        asset: Optional[str] = None,
        strategy: Optional[str] = None,
        expiry_min: Optional[int] = None,
        stake_usd: Optional[float] = None,
        daily_tp_usd: Optional[float] = None,
        daily_sl_usd: Optional[float] = None,
        max_consec_losses: Optional[int] = None,
        min_payout_pct: Optional[float] = None,
        cooldown_min: Optional[int] = None,
        demo_payout_override: Optional[float] = None,
        clear_demo_payout_override: bool = False,
    ) -> Dict[str, Any]:
        with self._lock:
            if asset is not None:
                self.config.asset = normalize_asset(asset)
            if strategy is not None:
                self.config.strategy = normalize_strategy(strategy)
            if expiry_min is not None:
                if int(expiry_min) not in (1, 5):
                    raise ValueError("expiry_min must be 1 or 5 minutes.")
                self.config.expiry_min = int(expiry_min)
            if stake_usd is not None:
                s = float(stake_usd)
                if not (1.0 <= s <= 500.0):
                    raise ValueError("stake_usd must be between $1 and $500 (Flat Stake safety cap).")
                self.config.stake_usd = round(s, 2)
            if daily_tp_usd is not None:
                tp = float(daily_tp_usd)
                if not (5.0 <= tp <= 50000.0):
                    raise ValueError("daily_tp_usd must be between $5 and $50,000.")
                self.config.daily_tp_usd = round(tp, 2)
            if daily_sl_usd is not None:
                sl = float(daily_sl_usd)
                if not (5.0 <= sl <= 50000.0):
                    raise ValueError("daily_sl_usd must be between $5 and $50,000.")
                self.config.daily_sl_usd = round(sl, 2)
            if max_consec_losses is not None:
                mcl = int(max_consec_losses)
                if not (1 <= mcl <= 10):
                    raise ValueError("max_consec_losses must be between 1 and 10.")
                self.config.max_consec_losses = mcl
            if min_payout_pct is not None:
                mp = float(min_payout_pct)
                if not (60.0 <= mp <= 95.0):
                    raise ValueError("min_payout_pct must be between 60% and 95%.")
                self.config.min_payout_pct = round(mp, 2)
            if cooldown_min is not None:
                cd = int(cooldown_min)
                if not (1 <= cd <= 15):
                    raise ValueError("cooldown_min must be between 1 and 15 minutes.")
                self.config.cooldown_min = cd

            if clear_demo_payout_override:
                self.connector.set_demo_payout_override(None)
            elif demo_payout_override is not None:
                self.connector.set_demo_payout_override(demo_payout_override)

            self._push_event(
                "info",
                f"อัปเดตตั้งค่า: {ASSET_CATALOG[self.config.asset]['display']} · {STRATEGIES_META[self.config.strategy]['short_th']} · ไม้ละ ${self.config.stake_usd:.0f} · TP +${self.config.daily_tp_usd:.0f} / SL -${self.config.daily_sl_usd:.0f}",
                f"Updated config: {ASSET_CATALOG[self.config.asset]['display']} · {STRATEGIES_META[self.config.strategy]['short_en']} · Stake ${self.config.stake_usd:.0f} · TP +${self.config.daily_tp_usd:.0f} / SL -${self.config.daily_sl_usd:.0f}",
            )
            return self.config.to_dict()

    # ------------------------------------------------------------------
    # Hard Risk Guard Kill-Switches (CORE SAFETY FEATURE!)
    # ------------------------------------------------------------------
    def evaluate_hard_guards(self) -> Optional[str]:
        """
        Check all 3 hard kill-switches. If triggered, immediately halts bot,
        sets clear banner messages, persists session, and returns stop_reason.
        """
        with self._lock:
            if self.daily_pnl_usd >= self.config.daily_tp_usd:
                return self._trigger_halt(
                    state="STOPPED_TP",
                    reason="DAILY_TP_HIT",
                    level="success",
                    msg_th=f"ถึงเป้ากำไรรายวันแล้ว! (+${self.daily_pnl_usd:.2f} >= +${self.config.daily_tp_usd:.2f}) — Auto-Guard หยุดบอทอัตโนมัติเพื่อล็อกกำไรวันนี้",
                    msg_en=f"Daily Take Profit Target Reached! (+${self.daily_pnl_usd:.2f} >= +${self.config.daily_tp_usd:.2f}) — Auto-Guard halted bot to lock profits.",
                )

            if self.daily_pnl_usd <= -self.config.daily_sl_usd:
                return self._trigger_halt(
                    state="STOPPED_SL",
                    reason="DAILY_SL_HIT",
                    level="danger",
                    msg_th=f"แตะจุดตัดขาดทุนรายวัน (-${abs(self.daily_pnl_usd):.2f} <= -${self.config.daily_sl_usd:.2f}) — Auto-Guard หยุดบอททันทีเพื่อปกป้องเงินทุนที่เหลือ!",
                    msg_en=f"Daily Stop Loss Limit Hit (-${abs(self.daily_pnl_usd):.2f} <= -${self.config.daily_sl_usd:.2f}) — Auto-Guard halted bot immediately to protect capital!",
                )

            if self.consecutive_losses >= self.config.max_consec_losses:
                return self._trigger_halt(
                    state="STOPPED_CONSEC_LOSS",
                    reason="MAX_CONSEC_LOSSES",
                    level="warning",
                    msg_th=f"แพ้ติดต่อกันครบ {self.consecutive_losses} ไม้ — Circuit Breaker ตัดการทำงานอัตโนมัติเพื่อกันสภาวะตลาดผันผวนและป้องกันหัวร้อน",
                    msg_en=f"Max Consecutive Losses ({self.consecutive_losses}) Circuit Breaker triggered — bot auto-halted to prevent tilt/bad regime drawdown.",
                )

            return None

    def _trigger_halt(
        self,
        *,
        state: str,
        reason: str,
        level: str,
        msg_th: str,
        msg_en: str,
    ) -> str:
        self.state = state
        self.stop_reason = reason
        self.stop_banner_th = msg_th
        self.stop_banner_en = msg_en
        self._stop_event.set()
        self._push_event(level, msg_th, msg_en)
        self._persist_session(stopped=True)
        return reason

    def _persist_session(self, stopped: bool = False) -> None:
        self.storage.upsert_session(
            session_id=self.session_id,
            started_at_ict=self.session_started_at,
            stopped_at_ict=now_ict_str() if stopped else None,
            mode=self.connector.mode,
            asset=self.config.asset,
            strategy=self.config.strategy,
            starting_balance_usd=self.starting_balance_usd,
            ending_balance_usd=self.connector.get_balance(),
            daily_pnl_usd=self.daily_pnl_usd,
            trades_count=self.session_trades,
            wins=self.session_wins,
            losses=self.session_losses,
            ties=self.session_ties,
            stop_reason=self.stop_reason,
            config=self.config.to_dict(),
        )

    # ------------------------------------------------------------------
    # Start, Emergency STOP, Reset Daily
    # ------------------------------------------------------------------
    def start(self) -> Dict[str, Any]:
        with self._lock:
            # Refuse to start if a hard daily guard is ALREADY breached until user resets daily guard
            guard_hit = self.evaluate_hard_guards()
            if guard_hit:
                return {
                    "started": False,
                    "state": self.state,
                    "stop_reason": guard_hit,
                    "message": self.stop_banner_en,
                }

            if self.state == "RUNNING" and self._thread and self._thread.is_alive():
                return {
                    "started": True,
                    "state": self.state,
                    "message": "Auto-Bot is already running.",
                }

            self.state = "RUNNING"
            self.stop_reason = ""
            self.stop_banner_th = ""
            self.stop_banner_en = ""
            self._stop_event.clear()

            if self.session_trades == 0:
                self.session_id = f"SES-{uuid.uuid4().hex[:8].upper()}"
                self.session_started_at = now_ict_str()
                self.starting_balance_usd = self.connector.get_balance()

            self._persist_session(stopped=False)
            self._push_event(
                "success",
                f"เริ่มทำงาน Auto-Bot ({self.connector.mode.upper()}) · {ASSET_CATALOG[self.config.asset]['display']} · ไม้ละ ${self.config.stake_usd:.2f}",
                f"Auto-Bot started ({self.connector.mode.upper()}) · {ASSET_CATALOG[self.config.asset]['display']} · Flat Stake ${self.config.stake_usd:.2f}",
            )

            self._thread = threading.Thread(
                target=self._run_loop, name="StupidBotIQAutoGuardLoop", daemon=True
            )
            self._thread.start()
            return {"started": True, "state": self.state, "session_id": self.session_id}

    def emergency_stop(self, reason: str = "MANUAL_STOP") -> Dict[str, Any]:
        """1-Click Emergency STOP — halts background loop immediately."""
        with self._lock:
            self._trigger_halt(
                state="STOPPED_MANUAL",
                reason=reason,
                level="warning",
                msg_th="กดหยุดฉุกเฉิน (Emergency STOP) — หยุดเปิดออเดอร์ใหม่ทั้งหมดทันที",
                msg_en="Emergency STOP triggered — all automated order entries halted immediately.",
            )
            return {"stopped": True, "state": self.state, "stop_reason": self.stop_reason}

    def reset_daily_guard(self, reset_demo_balance: bool = False) -> Dict[str, Any]:
        """Reset daily PnL, consecutive loss streak, cooldown, and banners for a fresh session."""
        with self._lock:
            if self.state == "RUNNING":
                self._stop_event.set()
            if reset_demo_balance and self.connector.mode == "demo_sim":
                self.connector.reset_demo_balance(10000.0)
            self.state = "IDLE"
            self.stop_reason = ""
            self.stop_banner_th = ""
            self.stop_banner_en = ""
            self.daily_pnl_usd = 0.0
            self.consecutive_losses = 0
            self.session_trades = 0
            self.session_wins = 0
            self.session_losses = 0
            self.session_ties = 0
            self.cooldown_until_ts = 0.0
            self.pending_trade = None
            self.session_id = f"SES-{uuid.uuid4().hex[:8].upper()}"
            self.session_started_at = now_ict_str()
            self.starting_balance_usd = self.connector.get_balance()
            self._push_event(
                "info",
                "รีเซ็ตตัวนับ SL/TP รายวันเรียบร้อย — พร้อมเริ่มรอบใหม่",
                "Daily SL/TP & streak counters reset — ready for a new session.",
            )
            return {"reset": True, "balance_usd": self.starting_balance_usd, "session_id": self.session_id}

    # ------------------------------------------------------------------
    # Settlement & Single Step Execution
    # ------------------------------------------------------------------
    def _settle_pending_if_due(self, latest_price: float, force_now: bool = False) -> Optional[Dict[str, Any]]:
        if not self.pending_trade:
            return None
        now_ms = int(time.time() * 1000)
        if not force_now and now_ms < int(self.pending_trade["expires_at_ms"]):
            return None

        pt = self.pending_trade
        outcome, pnl = self.connector.check_order_settlement(
            order_id=pt["order_id"],
            asset=pt["asset"],
            direction=pt["direction"],
            stake_usd=pt["stake_usd"],
            payout_pct=pt["payout_pct"],
            entry_price=pt["entry_price"],
            exit_price=latest_price,
        )

        if pt["mode"] == "demo_sim":
            bal_after = self.connector.adjust_demo_balance(pnl)
        else:
            bal_after = self.connector.get_balance()

        self.daily_pnl_usd = round(self.daily_pnl_usd + pnl, 2)
        self.session_trades += 1
        if outcome == "WIN":
            self.session_wins += 1
            self.consecutive_losses = 0
        elif outcome == "LOSS":
            self.session_losses += 1
            self.consecutive_losses += 1
        else:
            self.session_ties += 1

        self.pending_trade = None
        self.cooldown_until_ts = time.time() + self.config.cooldown_min * 60.0

        # Evaluate hard guards immediately after recording PnL
        guard_reason = self.evaluate_hard_guards() or ""

        settled_rec = self.storage.settle_trade(
            pt["db_trade_id"],
            exit_price=latest_price,
            outcome=outcome,
            pnl_usd=pnl,
            running_daily_pnl_usd=self.daily_pnl_usd,
            balance_after_usd=bal_after,
            stop_reason=guard_reason,
            settled_at_ms=now_ms,
        )

        lvl = "success" if outcome == "WIN" else ("danger" if outcome == "LOSS" else "info")
        self._push_event(
            lvl,
            f"ปิดไม้ {pt['direction']} {ASSET_CATALOG[pt['asset']]['display']}: {outcome} ({pnl:+.2f} USD · Daily {self.daily_pnl_usd:+.2f} USD)",
            f"Settled {pt['direction']} {ASSET_CATALOG[pt['asset']]['display']}: {outcome} ({pnl:+.2f} USD · Daily {self.daily_pnl_usd:+.2f} USD)",
        )
        self._persist_session(stopped=bool(guard_reason))
        return settled_rec

    def record_manual_or_demo_settlement_result(
        self,
        *,
        direction: str,
        entry_price: float,
        exit_price: float,
        signal_reason: str = "Live Strategy Signal",
    ) -> Dict[str, Any]:
        """
        Helper used by fast demo cycle & deterministic risk-guard tests:
        enforces Min Payout Gate + Hard Daily TP/SL + Max Consecutive Loss breaker,
        executes order via connector, settles cleanly, and persists to SQLite.
        """
        with self._lock:
            guard_hit = self.evaluate_hard_guards()
            if guard_hit:
                return {"executed": False, "blocked_reason": guard_hit, "state": self.state}

            payout = self.connector.get_payout_pct(self.config.asset)
            if payout < self.config.min_payout_pct:
                self._push_event(
                    "warning",
                    f"Min Payout Gate บล็อกออเดอร์: Payout {payout:.0f}% < เกณฑ์ขั้นต่ำ {self.config.min_payout_pct:.0f}%",
                    f"Min Payout Gate blocked entry: Payout {payout:.0f}% < {self.config.min_payout_pct:.0f}% minimum.",
                )
                return {
                    "executed": False,
                    "blocked_reason": "LOW_PAYOUT",
                    "payout_pct": payout,
                    "min_payout_pct": self.config.min_payout_pct,
                }

            order = self.connector.place_trade(
                asset=self.config.asset,
                direction=direction,
                stake_usd=self.config.stake_usd,
                expiry_min=self.config.expiry_min,
                entry_price=entry_price,
            )
            db_rec = self.storage.record_trade(
                session_id=self.session_id,
                mode=order["mode"],
                asset=order["asset"],
                strategy=self.config.strategy,
                direction=order["direction"],
                expiry_min=self.config.expiry_min,
                stake_usd=order["stake_usd"],
                payout_pct=order["payout_pct"],
                entry_price=entry_price,
                outcome="OPEN",
                balance_after_usd=self.connector.get_balance(),
                signal_reason=signal_reason,
                broker_order_id=order["order_id"],
            )
            self.pending_trade = {
                **order,
                "db_trade_id": db_rec["id"],
            }
            settled = self._settle_pending_if_due(exit_price, force_now=True)
            return {
                "executed": True,
                "trade": settled,
                "state": self.state,
                "stop_reason": self.stop_reason,
                "daily_pnl_usd": self.daily_pnl_usd,
                "consecutive_losses": self.consecutive_losses,
                "balance_usd": self.connector.get_balance(),
            }

    def step_once(self, *, fast_demo_cycle: bool = False, force_offline: bool = False) -> Dict[str, Any]:
        """
        Execute one evaluation cycle:
          1. Fetch latest live candles for configured asset.
          2. Settle pending trade if expired (or immediately if `fast_demo_cycle` in Demo mode).
          3. Check hard Daily TP / Daily SL / Max Consecutive Loss kill-switches.
          4. Evaluate selected strategy signal + Min Payout Gate + Cooldown.
          5. Place order if signal fires (in `fast_demo_cycle` Demo mode, if the latest bar is WAIT
             we pick the most recent valid historical setup bar on the live feed and settle on its
             actual subsequent candle so viewers can demo real strategy + SL/TP behavior immediately!).
        """
        iv = "1m" if self.config.expiry_min == 1 else "5m"
        candles, source = self.connector.get_candles(
            self.config.asset, interval=iv, limit=140, force_refresh=True, force_offline=force_offline
        )
        latest_px = float(candles[-1]["close"])
        payout = self.connector.get_payout_pct(self.config.asset)

        with self._lock:
            # 1. Settle pending trade if due
            if self.pending_trade:
                settled = self._settle_pending_if_due(
                    latest_px, force_now=(fast_demo_cycle and self.connector.mode == "demo_sim")
                )
                if settled:
                    return {
                        "action": "SETTLED",
                        "trade": settled,
                        "state": self.state,
                        "stop_reason": self.stop_reason,
                        "data_source": source,
                    }
                return {
                    "action": "PENDING_TRADE",
                    "pending_trade": self.pending_trade,
                    "state": self.state,
                    "data_source": source,
                }

            # 2. Hard Risk Guards
            guard_hit = self.evaluate_hard_guards()
            if guard_hit:
                return {
                    "action": "HALTED",
                    "stop_reason": guard_hit,
                    "state": self.state,
                    "data_source": source,
                }

            # 3. Min Payout Gate
            if payout < self.config.min_payout_pct:
                self._push_event(
                    "warning",
                    f"Min Payout Gate บล็อกการเข้าเทรด: Payout {payout:.0f}% ต่ำกว่า {self.config.min_payout_pct:.0f}%",
                    f"Min Payout Gate blocked entry: Payout {payout:.0f}% < {self.config.min_payout_pct:.0f}%.",
                )
                return {
                    "action": "BLOCKED_LOW_PAYOUT",
                    "payout_pct": payout,
                    "min_payout_pct": self.config.min_payout_pct,
                    "state": self.state,
                    "data_source": source,
                }

            # 4. Cooldown Check (bypassed only on explicit manual fast_demo_cycle button in Demo Sim)
            now_t = time.time()
            if not (fast_demo_cycle and self.connector.mode == "demo_sim") and now_t < self.cooldown_until_ts:
                rem = int(self.cooldown_until_ts - now_t)
                return {
                    "action": "COOLDOWN",
                    "cooldown_remaining_sec": rem,
                    "state": self.state,
                    "data_source": source,
                }

            # 5. Evaluate Strategy Signal
            eval_res = evaluate_latest_signal(
                candles,
                self.config.strategy,
                payout_pct=payout,
                min_payout_pct=self.config.min_payout_pct,
            )

            if eval_res["signal"] in ("CALL", "PUT"):
                if fast_demo_cycle and self.connector.mode == "demo_sim":
                    # Settle using real latest candle direction delta for instant Demo verification
                    prev_px = float(candles[-2]["close"])
                    res = self.record_manual_or_demo_settlement_result(
                        direction=eval_res["signal"],
                        entry_price=prev_px,
                        exit_price=latest_px,
                        signal_reason=eval_res["reason_en"],
                    )
                    return {"action": "DEMO_FAST_TRADE", **res, "data_source": source}

                order = self.connector.place_trade(
                    asset=self.config.asset,
                    direction=eval_res["signal"],
                    stake_usd=self.config.stake_usd,
                    expiry_min=self.config.expiry_min,
                    entry_price=latest_px,
                )
                db_rec = self.storage.record_trade(
                    session_id=self.session_id,
                    mode=order["mode"],
                    asset=order["asset"],
                    strategy=self.config.strategy,
                    direction=order["direction"],
                    expiry_min=self.config.expiry_min,
                    stake_usd=order["stake_usd"],
                    payout_pct=order["payout_pct"],
                    entry_price=latest_px,
                    outcome="OPEN",
                    balance_after_usd=self.connector.get_balance(),
                    signal_reason=eval_res["reason_en"],
                    broker_order_id=order["order_id"],
                )
                self.pending_trade = {**order, "db_trade_id": db_rec["id"]}
                self._push_event(
                    "info",
                    f"เปิดออเดอร์ {order['direction']} {ASSET_CATALOG[self.config.asset]['display']} ${order['stake_usd']:.0f} ({self.config.expiry_min}m) · {eval_res['reason_th']}",
                    f"Opened {order['direction']} {ASSET_CATALOG[self.config.asset]['display']} ${order['stake_usd']:.0f} ({self.config.expiry_min}m) · {eval_res['reason_en']}",
                )
                return {
                    "action": "OPENED",
                    "pending_trade": self.pending_trade,
                    "signal": eval_res,
                    "state": self.state,
                    "data_source": source,
                }

            # If user explicitly clicked "Simulate 1 Live Signal Cycle" in Demo mode while latest bar is WAIT,
            # replay the most recent REAL strategy trigger from the live candle buffer (100% real market outcome!)
            if fast_demo_cycle and self.connector.mode == "demo_sim":
                from engine.strategies import compute_indicators, evaluate_signal_at_index

                ind = compute_indicators(candles)
                picked: Optional[Dict[str, Any]] = None
                for j in range(len(candles) - 2, 52, -1):
                    ev_j = evaluate_signal_at_index(
                        candles, ind, j, self.config.strategy, payout_pct=payout, min_payout_pct=self.config.min_payout_pct
                    )
                    if ev_j["signal"] in ("CALL", "PUT"):
                        picked = {
                            "direction": ev_j["signal"],
                            "entry_price": float(candles[j]["close"]),
                            "exit_price": float(candles[j + 1]["close"]),
                            "reason": f"[Recent Live Signal @ {candles[j]['time_ict'][-8:]}] {ev_j['reason_en']}",
                        }
                        break
                if picked is None:
                    # Fallback to live EMA20 vs EMA50 bias on the penultimate real candle
                    e20 = ind["ema20"][-2] or latest_px
                    e50 = ind["ema50"][-2] or latest_px
                    picked = {
                        "direction": "CALL" if e20 >= e50 else "PUT",
                        "entry_price": float(candles[-2]["close"]),
                        "exit_price": latest_px,
                        "reason": "Demo Live Trend Check (EMA20 vs EMA50)",
                    }
                res = self.record_manual_or_demo_settlement_result(
                    direction=picked["direction"],
                    entry_price=picked["entry_price"],
                    exit_price=picked["exit_price"],
                    signal_reason=picked["reason"],
                )
                return {"action": "DEMO_FAST_TRADE", **res, "data_source": source}

            return {
                "action": "WAIT",
                "signal": eval_res,
                "state": self.state,
                "data_source": source,
            }

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                self.step_once(fast_demo_cycle=False)
            except Exception as exc:
                with self._lock:
                    msg = scrub_sensitive_text(str(exc))
                    self._push_event(
                        "warning",
                        f"รอบตรวจสัญญาณพบข้อผิดพลาดชั่วคราว: {msg}",
                        f"Temporary cycle warning: {msg}",
                    )
            self._stop_event.wait(self.poll_interval_sec)

    # ------------------------------------------------------------------
    # Full Live Dashboard Snapshot
    # ------------------------------------------------------------------
    def get_status(self, force_offline: bool = False) -> Dict[str, Any]:
        iv = "1m" if self.config.expiry_min == 1 else "5m"
        candles, source = self.connector.get_candles(
            self.config.asset, interval=iv, limit=130, force_offline=force_offline
        )
        payout = self.connector.get_payout_pct(self.config.asset)
        be_wr = break_even_win_rate(payout)
        sig = evaluate_latest_signal(
            candles,
            self.config.strategy,
            payout_pct=payout,
            min_payout_pct=self.config.min_payout_pct,
        )
        chart = build_live_chart_payload(
            candles,
            self.config.strategy,
            payout_pct=payout,
            min_payout_pct=self.config.min_payout_pct,
            display_bars=84,
        )

        with self._lock:
            bal = self.connector.get_balance()
            decisive = self.session_wins + self.session_losses
            wr = round((self.session_wins / decisive) * 100.0, 2) if decisive > 0 else 0.0
            daily_pnl_pct = (
                round((self.daily_pnl_usd / self.starting_balance_usd) * 100.0, 2)
                if self.starting_balance_usd > 0
                else 0.0
            )
            tp_progress = (
                round(max(0.0, min(100.0, (self.daily_pnl_usd / self.config.daily_tp_usd) * 100.0)), 1)
                if self.config.daily_tp_usd > 0
                else 0.0
            )
            sl_progress = (
                round(max(0.0, min(100.0, (-self.daily_pnl_usd / self.config.daily_sl_usd) * 100.0)), 1)
                if self.config.daily_sl_usd > 0
                else 0.0
            )
            cd_rem = max(0, int(self.cooldown_until_ts - time.time()))

            pending_out = None
            if self.pending_trade:
                rem_ms = max(0, int(self.pending_trade["expires_at_ms"]) - int(time.time() * 1000))
                pending_out = {
                    **self.pending_trade,
                    "remaining_sec": int(rem_ms // 1000),
                }

            return {
                "state": self.state,
                "running": self.state == "RUNNING",
                "stop_reason": self.stop_reason,
                "stop_banner_th": self.stop_banner_th,
                "stop_banner_en": self.stop_banner_en,
                "session_id": self.session_id,
                "connection": self.connector.get_connection_info(),
                "config": self.config.to_dict(),
                "strategy_meta": STRATEGIES_META[self.config.strategy],
                "asset_meta": ASSET_CATALOG[self.config.asset],
                "market": {
                    "asset": self.config.asset,
                    "interval": iv,
                    "price": float(candles[-1]["close"]) if candles else 0.0,
                    "payout_pct": payout,
                    "break_even_wr_pct": round(be_wr, 2),
                    "payout_gate_pass": payout >= self.config.min_payout_pct,
                    "data_source": source,
                },
                "metrics": {
                    "balance_usd": bal,
                    "starting_balance_usd": round(self.starting_balance_usd, 2),
                    "daily_pnl_usd": round(self.daily_pnl_usd, 2),
                    "daily_pnl_pct": daily_pnl_pct,
                    "tp_progress_pct": tp_progress,
                    "sl_progress_pct": sl_progress,
                    "consecutive_losses": self.consecutive_losses,
                    "max_consec_losses": self.config.max_consec_losses,
                    "trades": self.session_trades,
                    "wins": self.session_wins,
                    "losses": self.session_losses,
                    "ties": self.session_ties,
                    "win_rate_pct": wr,
                    "cooldown_remaining_sec": cd_rem,
                },
                "signal": sig,
                "pending_trade": pending_out,
                "chart": chart,
                "events": list(self.events[:20]),
            }
