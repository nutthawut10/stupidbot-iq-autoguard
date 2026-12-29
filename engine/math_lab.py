"""
StupidBot IQ Auto-Guard v1.0.0 — Break-Even Expectancy & Martingale Blowup Math Lab.

Provides exact closed-form quantitative formulas for fixed-payout binary options:
  - Break-Even Win Rate: WR_BE = 100 / (1 + payout_pct / 100)
  - Expected Value (EV) per $1 risked & per trade
  - House Edge on 50/50 random entry: (1 - p) / 2
  - Exact Markov recurrence for probability of hitting >= K consecutive losses in N trades
  - Flat Stake vs Martingale capital-at-risk & exact blowup streak comparison
"""

from __future__ import annotations

import math
from typing import Any, Dict, List


def break_even_win_rate(payout_pct: float) -> float:
    """Exact break-even win rate (%) for a fixed payout percentage (e.g. 85.0 -> 54.0541%)."""
    if not math.isfinite(payout_pct) or payout_pct <= 0.0:
        raise ValueError("payout_pct must be a finite positive number.")
    p = payout_pct / 100.0
    return (1.0 / (1.0 + p)) * 100.0


def expected_value_per_dollar(win_rate_pct: float, payout_pct: float) -> float:
    """Expected net profit per $1 staked: w * p - (1 - w)."""
    if not math.isfinite(win_rate_pct) or not math.isfinite(payout_pct):
        raise ValueError("win_rate_pct and payout_pct must be finite.")
    w = max(0.0, min(100.0, win_rate_pct)) / 100.0
    p = payout_pct / 100.0
    return w * p - (1.0 - w)


def streak_hit_probability(
    loss_prob: float,
    streak_len: int,
    total_trades: int = 100,
) -> float:
    """
    Exact probability (%) of experiencing at least one run of `streak_len`
    consecutive losses within `total_trades` independent trades using a finite
    Markov chain over current losing streak state `0..streak_len`.
    """
    q = max(0.0, min(1.0, float(loss_prob)))
    k = max(1, int(streak_len))
    n = max(1, int(total_trades))
    if k > n:
        return 0.0
    if q <= 0.0:
        return 0.0
    if q >= 1.0:
        return 100.0

    p_win = 1.0 - q
    # state[s] = probability of currently having s consecutive losses (and never hit k yet)
    # state[k] = absorbing state (already hit >= k consecutive losses)
    dp = [0.0] * (k + 1)
    dp[0] = 1.0
    for _ in range(n):
        nxt = [0.0] * (k + 1)
        nxt[k] = dp[k]
        for s in range(k):
            prob = dp[s]
            if prob == 0.0:
                continue
            # Win resets streak to 0
            nxt[0] += prob * p_win
            # Loss advances streak by 1 (or hits absorbing state k)
            nxt[s + 1] += prob * q
        dp = nxt
    return round(min(100.0, max(0.0, dp[k] * 100.0)), 2)


def calculate_math_lab(
    *,
    payout_pct: float = 85.0,
    assumed_win_rate_pct: float = 57.0,
    capital_usd: float = 1000.0,
    base_stake_usd: float = 10.0,
    martingale_multiplier: float = 2.2,
    losing_streak: int = 6,
    trades_horizon: int = 100,
) -> Dict[str, Any]:
    """Compute complete Break-Even curve + Flat vs Martingale blowup analytics."""
    for name, val in (
        ("payout_pct", payout_pct),
        ("assumed_win_rate_pct", assumed_win_rate_pct),
        ("capital_usd", capital_usd),
        ("base_stake_usd", base_stake_usd),
        ("martingale_multiplier", martingale_multiplier),
    ):
        if not math.isfinite(float(val)):
            raise ValueError(f"{name} must be finite.")

    if not (50.0 <= payout_pct <= 99.0):
        raise ValueError("payout_pct must be between 50% and 99%.")
    if not (1.0 <= assumed_win_rate_pct <= 99.0):
        raise ValueError("assumed_win_rate_pct must be between 1% and 99%.")
    if capital_usd <= 0.0 or base_stake_usd <= 0.0:
        raise ValueError("capital_usd and base_stake_usd must be positive.")
    if not (1.5 <= martingale_multiplier <= 3.5):
        raise ValueError("martingale_multiplier must be between 1.5x and 3.5x.")

    streak_target = max(1, min(int(losing_streak), 10))
    horizon = max(10, min(int(trades_horizon), 1000))

    be_wr = break_even_win_rate(payout_pct)
    ev_per_dollar = expected_value_per_dollar(assumed_win_rate_pct, payout_pct)
    ev_per_trade_usd = base_stake_usd * ev_per_dollar
    ev_100_trades_usd = ev_per_trade_usd * horizon
    random_50_ev_pct = expected_value_per_dollar(50.0, payout_pct) * 100.0
    edge_vs_be_pct = assumed_win_rate_pct - be_wr
    recovery_multiplier = round((1.0 + payout_pct / 100.0) / (payout_pct / 100.0), 3)
    stake_pct_of_capital = (base_stake_usd / capital_usd) * 100.0

    # Break-even curve across payouts 65%..95% (every 5% plus current payout if non-multiple)
    curve_payouts = [65, 70, 75, 80, 85, 90, 95]
    break_even_curve: List[Dict[str, Any]] = []
    for p_val in curve_payouts:
        be_val = break_even_win_rate(float(p_val))
        ev50 = expected_value_per_dollar(50.0, float(p_val)) * 100.0
        break_even_curve.append(
            {
                "payout_pct": float(p_val),
                "break_even_wr_pct": round(be_val, 2),
                "edge_needed_over_50_pct": round(be_val - 50.0, 2),
                "random_50_ev_pct": round(ev50, 2),
                "recovery_multiplier": round((1.0 + p_val / 100.0) / (p_val / 100.0), 2),
            }
        )

    # Flat Stake vs Martingale escalation table across steps 1..10
    loss_prob = 1.0 - (assumed_win_rate_pct / 100.0)
    steps: List[Dict[str, Any]] = []
    cum_flat = 0.0
    cum_mart = 0.0
    blowup_step: int | None = None

    for step in range(1, 11):
        flat_stake = base_stake_usd
        mart_stake = base_stake_usd * (martingale_multiplier ** (step - 1))
        cum_flat += flat_stake
        cum_mart += mart_stake
        flat_rem = max(0.0, capital_usd - cum_flat)
        mart_rem = capital_usd - cum_mart
        blown_up = cum_mart >= capital_usd
        if blown_up and blowup_step is None:
            blowup_step = step

        prob_in_horizon = streak_hit_probability(loss_prob, step, horizon)
        steps.append(
            {
                "step": step,
                "flat_stake_usd": round(flat_stake, 2),
                "flat_cumulative_loss_usd": round(cum_flat, 2),
                "flat_remaining_usd": round(flat_rem, 2),
                "flat_drawdown_pct": round(min(100.0, cum_flat / capital_usd * 100.0), 2),
                "martingale_stake_usd": round(mart_stake, 2),
                "martingale_cumulative_loss_usd": round(cum_mart, 2),
                "martingale_remaining_usd": round(max(0.0, mart_rem), 2),
                "martingale_drawdown_pct": round(min(999.9, cum_mart / capital_usd * 100.0), 2),
                "blown_up": blown_up,
                "streak_prob_pct": prob_in_horizon,
            }
        )

    selected_row = steps[streak_target - 1]
    blowup_prob_horizon = (
        steps[blowup_step - 1]["streak_prob_pct"] if blowup_step is not None else 0.0
    )

    if payout_pct < 80.0:
        payout_verdict_th = f"Payout {payout_pct:.0f}% ต่ำเกินไป (ต้องชนะ > {be_wr:.1f}%) — แนะนำให้ระบบ Min Payout Gate บล็อกไว้ที่ >= 80%"
        payout_verdict_en = f"Payout {payout_pct:.0f}% is too low (needs > {be_wr:.1f}% win rate) — Min Payout Gate >= 80% should block entry."
    elif edge_vs_be_pct > 0:
        payout_verdict_th = f"Win Rate {assumed_win_rate_pct:.1f}% สูงกว่าจุดคุ้มทุน {be_wr:.2f}% อยู่ +{edge_vs_be_pct:.2f}% (EV บวก {ev_per_dollar * 100:+.2f}%/ไม้)"
        payout_verdict_en = f"Win rate {assumed_win_rate_pct:.1f}% beats {be_wr:.2f}% break-even by +{edge_vs_be_pct:.2f}% (positive EV {ev_per_dollar * 100:+.2f}%/trade)."
    else:
        payout_verdict_th = f"Win Rate {assumed_win_rate_pct:.1f}% ยังต่ำกว่าจุดคุ้มทุน {be_wr:.2f}% (EV ติดลบ {ev_per_dollar * 100:+.2f}%/ไม้) — ห้ามเทรดเงินจริงจนกว่าจะมี Edge ชัดเจน"
        payout_verdict_en = f"Win rate {assumed_win_rate_pct:.1f}% is below {be_wr:.2f}% break-even (negative EV {ev_per_dollar * 100:+.2f}%/trade) — do not trade real capital."

    return {
        "inputs": {
            "payout_pct": round(payout_pct, 2),
            "assumed_win_rate_pct": round(assumed_win_rate_pct, 2),
            "capital_usd": round(capital_usd, 2),
            "base_stake_usd": round(base_stake_usd, 2),
            "martingale_multiplier": round(martingale_multiplier, 2),
            "losing_streak": streak_target,
            "trades_horizon": horizon,
        },
        "summary": {
            "break_even_win_rate_pct": round(be_wr, 2),
            "edge_vs_break_even_pct": round(edge_vs_be_pct, 2),
            "ev_per_dollar": round(ev_per_dollar, 4),
            "ev_per_trade_usd": round(ev_per_trade_usd, 2),
            "ev_over_horizon_usd": round(ev_100_trades_usd, 2),
            "random_50_ev_pct": round(random_50_ev_pct, 2),
            "true_recovery_multiplier": recovery_multiplier,
            "stake_pct_of_capital": round(stake_pct_of_capital, 2),
            "martingale_blowup_step": blowup_step,
            "martingale_blowup_prob_pct": blowup_prob_horizon,
            "selected_streak_flat_loss_usd": selected_row["flat_cumulative_loss_usd"],
            "selected_streak_flat_dd_pct": selected_row["flat_drawdown_pct"],
            "selected_streak_martingale_loss_usd": selected_row["martingale_cumulative_loss_usd"],
            "selected_streak_martingale_blown": selected_row["blown_up"],
            "selected_streak_prob_pct": selected_row["streak_prob_pct"],
            "verdict_th": payout_verdict_th,
            "verdict_en": payout_verdict_en,
        },
        "break_even_curve": break_even_curve,
        "escalation_steps": steps,
    }
