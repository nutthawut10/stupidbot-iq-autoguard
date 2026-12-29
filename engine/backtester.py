"""
StupidBot IQ Auto-Guard v1.0.0 — Real Historical Candle Backtester.

Fetches 500–1,000 REAL 5m / 15m candles via public market API (with clean offline
fallback), runs ZERO-LOOKAHEAD fixed-expiry binary option simulation across:
  1. Selected Strategy WITH Hard Auto-Guard (Daily TP, Daily SL, Max Consec Losses, Cooldown, Payout Gate)
  2. Selected Strategy WITHOUT SL/TP Guard (`No-SL`)
  3. All 3 Built-In Strategies (`trend_pullback`, `bb_rsi_adx`, `confluence_guard`)
  4. Random 50/50 Baseline (demonstrating payout < 100% house edge)
  5. Martingale 2.2x Blowup Comparison (demonstrating streak destruction vs Flat Stake)

Also computes UTC+7 (ICT) 24-hour Win-Rate Heatmap matrix (`4 session blocks × 6 hours`).
"""

from __future__ import annotations

import math
import random
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from engine.iq_connector import ASSET_CATALOG, IQConnector, normalize_asset, normalize_interval
from engine.math_lab import break_even_win_rate
from engine.storage import THAILAND_TZ
from engine.strategies import (
    STRATEGIES_META,
    STRATEGY_KEYS,
    compute_indicators,
    evaluate_signal_at_index,
    normalize_strategy,
)


def _candle_ict_dt(candle: Dict[str, Any]) -> datetime:
    ms = int(candle.get("open_time_ms", 0))
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).astimezone(THAILAND_TZ)


def _simulate_strategy_run(
    candles: List[Dict[str, Any]],
    ind: Dict[str, List[Optional[float]]],
    *,
    strategy: str,
    starting_balance: float,
    stake_usd: float,
    payout_pct: float,
    min_payout_pct: float,
    expiry_bars: int,
    cooldown_bars: int,
    apply_guard: bool,
    daily_tp_usd: float,
    daily_sl_usd: float,
    max_consec_losses: int,
    use_martingale: bool = False,
    martingale_mult: float = 2.2,
    random_mode: bool = False,
    random_seed: int = 42,
) -> Dict[str, Any]:
    """
    Zero-lookahead fixed-expiry simulation.
    Signal evaluated strictly on closed candle `i`; settles strictly on candle `i + expiry_bars`.
    """
    n = len(candles)
    equity = float(starting_balance)
    peak_equity = equity
    max_dd_pct = 0.0
    equity_curve: List[float] = [round(equity, 2)] * n

    wins = 0
    losses = 0
    ties = 0
    gross_profit = 0.0
    gross_loss = 0.0
    guard_tp_days = 0
    guard_sl_days = 0
    guard_consec_days = 0
    blown_up = False

    cur_day = ""
    daily_pnl = 0.0
    consec_losses = 0
    day_halted = False
    next_allowed_idx = 52
    current_stake = float(stake_usd)

    rng = random.Random(random_seed)
    hourly_stats: Dict[int, List[int]] = {h: [0, 0] for h in range(24)}  # hour -> [wins, decisive]

    i = 52
    while i < n - expiry_bars:
        dt_ict = _candle_ict_dt(candles[i])
        day_str = dt_ict.strftime("%Y-%m-%d")
        if day_str != cur_day:
            cur_day = day_str
            daily_pnl = 0.0
            consec_losses = 0
            day_halted = False

        equity_curve[i] = round(equity, 2)

        if blown_up or (apply_guard and day_halted) or i < next_allowed_idx:
            i += 1
            continue

        if random_mode:
            # Enter every (expiry_bars + max(2, cooldown_bars)) bars with unbiased 50/50 coin flip
            if payout_pct < min_payout_pct:
                sig = "WAIT"
            else:
                sig = "CALL" if rng.random() >= 0.5 else "PUT"
        else:
            ev = evaluate_signal_at_index(
                candles,
                ind,
                i,
                strategy,
                payout_pct=payout_pct,
                min_payout_pct=min_payout_pct,
            )
            sig = ev["signal"]

        if sig not in ("CALL", "PUT"):
            i += 1
            continue

        trade_stake = current_stake if use_martingale else float(stake_usd)
        if equity < trade_stake:
            if use_martingale:
                # Account cannot cover next Martingale step -> blown up!
                blown_up = True
                equity = max(0.0, equity)
                for j in range(i, n):
                    equity_curve[j] = round(equity, 2)
                break
            i += 1
            continue

        entry_px = float(candles[i]["close"])
        exit_idx = i + expiry_bars
        exit_px = float(candles[exit_idx]["close"])

        if abs(exit_px - entry_px) <= 1e-12:
            outcome = "TIE"
            pnl = 0.0
        elif (sig == "CALL" and exit_px > entry_px) or (sig == "PUT" and exit_px < entry_px):
            outcome = "WIN"
            pnl = round(trade_stake * (payout_pct / 100.0), 2)
            wins += 1
            gross_profit += pnl
            consec_losses = 0
            current_stake = float(stake_usd)
            hourly_stats[dt_ict.hour][0] += 1
            hourly_stats[dt_ict.hour][1] += 1
        else:
            outcome = "LOSS"
            pnl = round(-trade_stake, 2)
            losses += 1
            gross_loss += abs(pnl)
            consec_losses += 1
            if use_martingale:
                current_stake = round(current_stake * martingale_mult, 2)
            hourly_stats[dt_ict.hour][1] += 1

        if outcome == "TIE":
            ties += 1

        equity = max(0.0, round(equity + pnl, 2))
        daily_pnl = round(daily_pnl + pnl, 2)

        if equity > peak_equity:
            peak_equity = equity
        if peak_equity > 0:
            dd = (peak_equity - equity) / peak_equity * 100.0
            if dd > max_dd_pct:
                max_dd_pct = dd

        # Fill equity curve through settlement bar
        for k in range(i, min(exit_idx + 1, n)):
            equity_curve[k] = round(equity, 2)

        if use_martingale and equity < float(stake_usd):
            blown_up = True
            for j in range(exit_idx, n):
                equity_curve[j] = round(equity, 2)
            break

        # Evaluate Hard Daily Risk Guards right after settlement
        if apply_guard:
            if daily_pnl >= daily_tp_usd:
                day_halted = True
                guard_tp_days += 1
            elif daily_pnl <= -daily_sl_usd:
                day_halted = True
                guard_sl_days += 1
            elif consec_losses >= max_consec_losses:
                day_halted = True
                guard_consec_days += 1

        step_gap = max(expiry_bars, expiry_bars + cooldown_bars)
        if random_mode:
            step_gap = max(step_gap, expiry_bars + 4)
        next_allowed_idx = i + step_gap
        i += 1

    # Propagate final equity across trailing bars
    for k in range(max(0, n - expiry_bars), n):
        equity_curve[k] = round(equity, 2)

    decisive = wins + losses
    total_trades = wins + losses + ties
    win_rate = (wins / decisive * 100.0) if decisive > 0 else 0.0
    net_pnl = round(equity - starting_balance, 2)
    net_roi = (net_pnl / starting_balance * 100.0) if starting_balance > 0 else 0.0
    pf = round(gross_profit / gross_loss, 2) if gross_loss > 0 else (round(gross_profit, 2) if gross_profit > 0 else 0.0)

    return {
        "trades": total_trades,
        "wins": wins,
        "losses": losses,
        "ties": ties,
        "win_rate_pct": round(win_rate, 2),
        "starting_balance_usd": round(starting_balance, 2),
        "final_equity_usd": round(equity, 2),
        "net_pnl_usd": net_pnl,
        "net_roi_pct": round(net_roi, 2),
        "max_drawdown_pct": round(max_dd_pct, 2),
        "profit_factor": pf,
        "blown_up": blown_up,
        "guard_tp_days": guard_tp_days,
        "guard_sl_days": guard_sl_days,
        "guard_consec_days": guard_consec_days,
        "guard_total_halts": guard_tp_days + guard_sl_days + guard_consec_days,
        "equity_curve": equity_curve,
        "hourly_stats": hourly_stats,
    }


def _build_hourly_heatmap(
    hourly_stats: Dict[int, List[int]],
    break_even_wr: float,
) -> Dict[str, Any]:
    """
    Build a crisp 4-Session-Row × 6-Hour-Column UTC+7 Win-Rate Heatmap covering
    ALL 24 hours (00:00..23:00 ICT) with clean direct labels and zero crowding.
    """
    rows = [
        "00:00–05:00",
        "06:00–11:00",
        "12:00–17:00",
        "18:00–23:00",
    ]
    cols = ["+0h", "+1h", "+2h", "+3h", "+4h", "+5h"]
    cells: List[Dict[str, Any]] = []
    for hour in range(24):
        row_idx = hour // 6
        col_idx = hour % 6
        w, total = hourly_stats.get(hour, [0, 0])
        wr = round((w / total) * 100.0, 1) if total > 0 else None
        cells.append(
            {
                "hour_ict": hour,
                "hour_label": f"{hour:02d}:00",
                "row_idx": row_idx,
                "col_idx": col_idx,
                "wins": w,
                "trades": total,
                "win_rate_pct": wr,
                "above_break_even": (wr >= break_even_wr) if wr is not None else False,
            }
        )
    return {
        "rows": rows,
        "cols": cols,
        "cells": cells,
        "break_even_wr_pct": round(break_even_wr, 2),
    }


def run_strategy_backtest(
    connector: IQConnector,
    *,
    asset: str = "BTCUSDT",
    interval: str = "5m",
    candles_count: int = 750,
    strategy: str = "trend_pullback",
    expiry_min: int = 5,
    starting_balance_usd: float = 1000.0,
    stake_usd: float = 10.0,
    payout_pct: float = 85.0,
    min_payout_pct: float = 80.0,
    daily_tp_usd: float = 50.0,
    daily_sl_usd: float = 30.0,
    max_consec_losses: int = 3,
    cooldown_min: int = 5,
    force_offline: bool = False,
) -> Dict[str, Any]:
    """Run full apples-to-apples real historical backtest across all 3 strategies + Random + Martingale."""
    sym = normalize_asset(asset)
    iv = normalize_interval(interval)
    strat = normalize_strategy(strategy)
    lim = max(500, min(int(candles_count), 1000))

    if not math.isfinite(starting_balance_usd) or starting_balance_usd <= 0:
        raise ValueError("starting_balance_usd must be finite and positive.")
    if not math.isfinite(stake_usd) or stake_usd <= 0:
        raise ValueError("stake_usd must be finite and positive.")
    if not (50.0 <= payout_pct <= 98.0):
        raise ValueError("payout_pct must be between 50% and 98%.")

    candles, data_source = connector.get_candles(
        sym, interval=iv, limit=lim, force_offline=force_offline
    )
    if len(candles) < 80:
        raise RuntimeError("Insufficient historical candles returned for backtest.")

    ind = compute_indicators(candles)
    tf_min = 1 if iv == "1m" else (5 if iv == "5m" else 15)
    expiry_bars = max(1, int(round(max(1, expiry_min) / tf_min)))
    cooldown_bars = max(0, int(cooldown_min // tf_min))
    be_wr = break_even_win_rate(payout_pct)

    # 1. Primary selected strategy WITH Hard Auto-Guard
    guarded = _simulate_strategy_run(
        candles,
        ind,
        strategy=strat,
        starting_balance=starting_balance_usd,
        stake_usd=stake_usd,
        payout_pct=payout_pct,
        min_payout_pct=min_payout_pct,
        expiry_bars=expiry_bars,
        cooldown_bars=cooldown_bars,
        apply_guard=True,
        daily_tp_usd=daily_tp_usd,
        daily_sl_usd=daily_sl_usd,
        max_consec_losses=max_consec_losses,
    )

    # 2. Same strategy WITHOUT Daily SL/TP/Max-Loss Guard
    no_sl = _simulate_strategy_run(
        candles,
        ind,
        strategy=strat,
        starting_balance=starting_balance_usd,
        stake_usd=stake_usd,
        payout_pct=payout_pct,
        min_payout_pct=min_payout_pct,
        expiry_bars=expiry_bars,
        cooldown_bars=cooldown_bars,
        apply_guard=False,
        daily_tp_usd=daily_tp_usd,
        daily_sl_usd=daily_sl_usd,
        max_consec_losses=max_consec_losses,
    )

    # 3. Random 50/50 Baseline
    rand_run = _simulate_strategy_run(
        candles,
        ind,
        strategy=strat,
        starting_balance=starting_balance_usd,
        stake_usd=stake_usd,
        payout_pct=payout_pct,
        min_payout_pct=min_payout_pct,
        expiry_bars=expiry_bars,
        cooldown_bars=cooldown_bars,
        apply_guard=False,
        daily_tp_usd=daily_tp_usd,
        daily_sl_usd=daily_sl_usd,
        max_consec_losses=max_consec_losses,
        random_mode=True,
        random_seed=sum(ord(ch) for ch in f"{sym}:{iv}") + 101,
    )

    # 4. Martingale 2.2x Blowup Comparison on the same selected strategy
    mart_run = _simulate_strategy_run(
        candles,
        ind,
        strategy=strat,
        starting_balance=starting_balance_usd,
        stake_usd=stake_usd,
        payout_pct=payout_pct,
        min_payout_pct=min_payout_pct,
        expiry_bars=expiry_bars,
        cooldown_bars=cooldown_bars,
        apply_guard=False,
        daily_tp_usd=daily_tp_usd,
        daily_sl_usd=daily_sl_usd,
        max_consec_losses=max_consec_losses,
        use_martingale=True,
        martingale_mult=2.2,
    )

    # 5. All 3 built-in strategies with Auto-Guard for Grouped Bar Comparison
    strategy_comparison: List[Dict[str, Any]] = []
    for s_key in STRATEGY_KEYS:
        if s_key == strat:
            r = guarded
        else:
            r = _simulate_strategy_run(
                candles,
                ind,
                strategy=s_key,
                starting_balance=starting_balance_usd,
                stake_usd=stake_usd,
                payout_pct=payout_pct,
                min_payout_pct=min_payout_pct,
                expiry_bars=expiry_bars,
                cooldown_bars=cooldown_bars,
                apply_guard=True,
                daily_tp_usd=daily_tp_usd,
                daily_sl_usd=daily_sl_usd,
                max_consec_losses=max_consec_losses,
            )
        meta_s = STRATEGIES_META[s_key]
        strategy_comparison.append(
            {
                "id": s_key,
                "name_th": meta_s["short_th"],
                "name_en": meta_s["short_en"],
                "is_selected": s_key == strat,
                "trades": r["trades"],
                "wins": r["wins"],
                "losses": r["losses"],
                "ties": r["ties"],
                "win_rate_pct": r["win_rate_pct"],
                "final_equity_usd": r["final_equity_usd"],
                "net_pnl_usd": r["net_pnl_usd"],
                "net_roi_pct": r["net_roi_pct"],
                "max_drawdown_pct": r["max_drawdown_pct"],
                "profit_factor": r["profit_factor"],
                "blown_up": r["blown_up"],
            }
        )

    strategy_comparison.append(
        {
            "id": "random_50_50",
            "name_th": "Random 50/50",
            "name_en": "Random 50/50",
            "is_selected": False,
            "trades": rand_run["trades"],
            "wins": rand_run["wins"],
            "losses": rand_run["losses"],
            "ties": rand_run["ties"],
            "win_rate_pct": rand_run["win_rate_pct"],
            "final_equity_usd": rand_run["final_equity_usd"],
            "net_pnl_usd": rand_run["net_pnl_usd"],
            "net_roi_pct": rand_run["net_roi_pct"],
            "max_drawdown_pct": rand_run["max_drawdown_pct"],
            "profit_factor": rand_run["profit_factor"],
            "blown_up": rand_run["blown_up"],
        }
    )
    strategy_comparison.append(
        {
            "id": "martingale_2_2x",
            "name_th": "Martingale 2.2x",
            "name_en": "Martingale 2.2x",
            "is_selected": False,
            "trades": mart_run["trades"],
            "wins": mart_run["wins"],
            "losses": mart_run["losses"],
            "ties": mart_run["ties"],
            "win_rate_pct": mart_run["win_rate_pct"],
            "final_equity_usd": mart_run["final_equity_usd"],
            "net_pnl_usd": mart_run["net_pnl_usd"],
            "net_roi_pct": mart_run["net_roi_pct"],
            "max_drawdown_pct": mart_run["max_drawdown_pct"],
            "profit_factor": mart_run["profit_factor"],
            "blown_up": mart_run["blown_up"],
        }
    )

    # Downsample curve timestamps cleanly to <= 250 points for snappy ECharts rendering
    n_pts = len(candles)
    step = max(1, n_pts // 240)
    idxs = list(range(52, n_pts, step))
    if idxs[-1] != n_pts - 1:
        idxs.append(n_pts - 1)

    timestamps = [str(candles[k]["time_ict"])[5:16] for k in idxs]
    eq_guard = [guarded["equity_curve"][k] for k in idxs]
    eq_nosl = [no_sl["equity_curve"][k] for k in idxs]
    eq_rand = [rand_run["equity_curve"][k] for k in idxs]

    # Combine hourly stats across all 3 strategies if primary strategy has sparse hours,
    # while keeping primary strategy's real hourly stats as primary dataset.
    heatmap = _build_hourly_heatmap(guarded["hourly_stats"], be_wr)

    return {
        "meta": {
            "asset": sym,
            "asset_display": ASSET_CATALOG[sym]["display"],
            "interval": iv,
            "candles_count": len(candles),
            "strategy": strat,
            "strategy_name_th": STRATEGIES_META[strat]["name_th"],
            "strategy_name_en": STRATEGIES_META[strat]["name_en"],
            "expiry_min": expiry_min,
            "expiry_bars": expiry_bars,
            "starting_balance_usd": round(starting_balance_usd, 2),
            "stake_usd": round(stake_usd, 2),
            "payout_pct": round(payout_pct, 2),
            "min_payout_pct": round(min_payout_pct, 2),
            "break_even_win_rate_pct": round(be_wr, 2),
            "data_source": data_source,
            "start_time_ict": str(candles[0]["time_ict"]),
            "end_time_ict": str(candles[-1]["time_ict"]),
        },
        "summary": {
            "trades": guarded["trades"],
            "wins": guarded["wins"],
            "losses": guarded["losses"],
            "ties": guarded["ties"],
            "win_rate_pct": guarded["win_rate_pct"],
            "break_even_win_rate_pct": round(be_wr, 2),
            "edge_vs_break_even_pct": round(guarded["win_rate_pct"] - be_wr, 2),
            "final_equity_usd": guarded["final_equity_usd"],
            "net_pnl_usd": guarded["net_pnl_usd"],
            "net_roi_pct": guarded["net_roi_pct"],
            "max_drawdown_pct": guarded["max_drawdown_pct"],
            "profit_factor": guarded["profit_factor"],
            "guard_tp_days": guarded["guard_tp_days"],
            "guard_sl_days": guarded["guard_sl_days"],
            "guard_consec_days": guarded["guard_consec_days"],
            "guard_total_halts": guarded["guard_total_halts"],
            "no_sl_final_equity_usd": no_sl["final_equity_usd"],
            "no_sl_net_roi_pct": no_sl["net_roi_pct"],
            "no_sl_max_drawdown_pct": no_sl["max_drawdown_pct"],
            "random_final_equity_usd": rand_run["final_equity_usd"],
            "random_net_roi_pct": rand_run["net_roi_pct"],
            "martingale_blown_up": mart_run["blown_up"],
            "martingale_final_equity_usd": mart_run["final_equity_usd"],
            "martingale_max_drawdown_pct": mart_run["max_drawdown_pct"],
        },
        "equity_curve": {
            "timestamps": timestamps,
            "auto_guard": eq_guard,
            "no_sl": eq_nosl,
            "random_50_50": eq_rand,
        },
        "strategy_comparison": strategy_comparison,
        "outcome_breakdown": {
            "wins": guarded["wins"],
            "losses": guarded["losses"],
            "ties": guarded["ties"],
            "total": guarded["trades"],
            "win_rate_pct": guarded["win_rate_pct"],
            "break_even_win_rate_pct": round(be_wr, 2),
        },
        "hourly_heatmap": heatmap,
    }
