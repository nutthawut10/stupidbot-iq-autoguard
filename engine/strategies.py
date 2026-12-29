"""
StupidBot IQ Auto-Guard v1.0.0 — Pure-Python Technical Indicators & 3 Beginner-Safe Strategies.

Zero heavy external dependencies (no numpy/pandas required) for fast, lean
Windows PyInstaller packaging, and STRICT zero-lookahead evaluation:
signal at candle index `i` uses ONLY candles `0..i`.

Strategies:
  1. `trend_pullback` (Default Recommended):
       EMA 20 / EMA 50 Trend Pullback + RSI(14) + Candle Confirmation
  2. `bb_rsi_adx`:
       Bollinger Bands(20, 2.0) + RSI(14) Extreme + ADX(<25) Sideways Filter
  3. `confluence_guard`:
       Dual Confluence Guard (Trend + RSI + Momentum + Band Zone + Payout Gate)
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

STRATEGY_KEYS = ("trend_pullback", "bb_rsi_adx", "confluence_guard")

STRATEGIES_META: Dict[str, Dict[str, Any]] = {
    "trend_pullback": {
        "id": "trend_pullback",
        "recommended": True,
        "name_th": "EMA 20/50 Trend Pullback + RSI + แท่งเทียนยืนยัน (แนะนำ)",
        "name_en": "EMA 20/50 Trend Pullback + RSI(14) + Candle Confirmation (Recommended)",
        "short_th": "Trend Pullback",
        "short_en": "Trend Pullback",
        "summary_th": "ตามเทรนด์หลักจาก EMA 20/50 รอย่อพักตัวแล้วเกิดแท่งเทียนกลับตัวพร้อม RSI ยืนยัน เหมาะกับมือใหม่และตลาดมีเทรนด์ชัด",
        "summary_en": "Rides the primary EMA 20/50 trend on healthy pullbacks with RSI turning and candle confirmation. Ideal beginner default.",
        "rules_th": [
            "CALL: EMA 20 > EMA 50 (ขาขึ้น) + ราคาย่อแตะโซน EMA 20 + RSI(14) อยู่ในช่วง 38–64 และหักหัวขึ้น + แท่งเทียนปิดเขียว",
            "PUT: EMA 20 < EMA 50 (ขาลง) + ราคาดีดแตะโซน EMA 20 + RSI(14) อยู่ในช่วง 36–62 และหักหัวลง + แท่งเทียนปิดแดง",
            "กรอง Payout >= Min Payout Gate ก่อนเข้าออเดอร์ทุกไม้",
        ],
        "rules_en": [
            "CALL: EMA 20 > EMA 50 uptrend + pullback near EMA 20 + RSI(14) in 38–64 turning up + bullish confirmation candle",
            "PUT: EMA 20 < EMA 50 downtrend + bounce near EMA 20 + RSI(14) in 36–62 turning down + bearish confirmation candle",
            "Strict Min Payout Gate check before every entry",
        ],
    },
    "bb_rsi_adx": {
        "id": "bb_rsi_adx",
        "recommended": False,
        "name_th": "Bollinger Bands + RSI Extreme + ADX(<25) กรองไซด์เวย์",
        "name_en": "Bollinger Bands(20,2) + RSI(14) Extreme + ADX(<25) Sideways Filter",
        "short_th": "BB + RSI + ADX",
        "short_en": "BB + RSI + ADX",
        "summary_th": "สวนกลับที่ขอบบน/ขอบล่างของ Bollinger Bands เฉพาะตอนตลาดแกว่งออกข้าง (ADX < 25) เพื่อหลีกเลี่ยงการสวนเทรนด์แรง",
        "summary_en": "Mean-reversion at Bollinger Band extremes ONLY when ADX < 25 confirms a non-trending sideways market.",
        "rules_th": [
            "กรอง ADX(14) < 25 เพื่อหยุดสวนเทรนด์เวลาตลาดพุ่งหรือดิ่งแรง",
            "CALL: แตะ/ทะลุขอบล่าง BB(20,2) + RSI(14) <= 34 + แท่งเทียนปฏิเสธราคาขึ้น",
            "PUT: แตะ/ทะลุขอบบน BB(20,2) + RSI(14) >= 66 + แท่งเทียนปฏิเสธราคาลง",
        ],
        "rules_en": [
            "Sideways filter ADX(14) < 25 blocks entries during strong crashes or pumps",
            "CALL: Lower BB(20,2) touch + RSI(14) <= 34 + bullish rejection candle",
            "PUT: Upper BB(20,2) touch + RSI(14) >= 66 + bearish rejection candle",
        ],
    },
    "confluence_guard": {
        "id": "confluence_guard",
        "recommended": False,
        "name_th": "Dual Confluence Guard (คัดกรองเข้มงวด 4 ชั้น)",
        "name_en": "Dual Confluence Guard (Strict 4-Layer Filter)",
        "short_th": "Confluence Guard",
        "short_en": "Confluence Guard",
        "summary_th": "คัดไม้คุณภาพสูงสุดโดยรวมเทรนด์ EMA 20/50 + โมเมนตัม RSI + กรอบ BB ไม่ไล่ราคา + ความแรงเทรนด์ ADX 14–40 + Payout Gate",
        "summary_en": "Highest-selectivity filter combining EMA 20/50 slope, RSI momentum, mid-BB zone (no chasing), ADX 14–40, and Payout Gate.",
        "rules_th": [
            "ต้องผ่านครบทั้ง 4 ชั้น: เทรนด์ EMA 20/50 + โมเมนตัม RSI + ไม่ไล่ราคาสุดขอบ BB + ADX 14–40",
            "แท่งเทียนยืนยันต้องมีเนื้อเทียน >= 35% ของช่วงราคาเพื่อกรองโดจิหลอก",
            "จำนวนไม้จะน้อยกว่าอีก 2 กลยุทธ์ เพื่อเน้นคัดจังหวะที่ชัดเจนที่สุด",
        ],
        "rules_en": [
            "Requires all 4 confirmations: EMA 20/50 alignment + RSI momentum + healthy BB zone + ADX 14–40",
            "Candle body must be >= 35% of total bar range to filter indecision dojis",
            "Fewer, higher-selectivity entries designed to avoid choppy noise",
        ],
    },
}


def normalize_strategy(raw: str) -> str:
    key = (raw or "").strip().lower()
    if key not in STRATEGY_KEYS:
        raise ValueError(
            f"Unsupported strategy '{raw}'. Allowed: {', '.join(STRATEGY_KEYS)}."
        )
    return key


# ----------------------------------------------------------------------
# Pure-Python Technical Indicators (Zero Lookahead)
# ----------------------------------------------------------------------
def ema_series(values: List[float], period: int) -> List[Optional[float]]:
    n = len(values)
    out: List[Optional[float]] = [None] * n
    if n < period or period <= 0:
        return out
    alpha = 2.0 / (period + 1.0)
    seed = sum(values[:period]) / period
    out[period - 1] = seed
    prev = seed
    for i in range(period, n):
        prev = alpha * values[i] + (1.0 - alpha) * prev
        out[i] = prev
    return out


def rsi_series(closes: List[float], period: int = 14) -> List[Optional[float]]:
    n = len(closes)
    out: List[Optional[float]] = [None] * n
    if n <= period or period <= 0:
        return out

    gains: List[float] = []
    losses: List[float] = []
    for i in range(1, period + 1):
        delta = closes[i] - closes[i - 1]
        gains.append(max(delta, 0.0))
        losses.append(max(-delta, 0.0))

    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    out[period] = 100.0 if avg_loss == 0.0 else (100.0 - 100.0 / (1.0 + avg_gain / avg_loss))

    for i in range(period + 1, n):
        delta = closes[i] - closes[i - 1]
        g = max(delta, 0.0)
        l = max(-delta, 0.0)
        avg_gain = (avg_gain * (period - 1) + g) / period
        avg_loss = (avg_loss * (period - 1) + l) / period
        if avg_loss == 0.0:
            out[i] = 100.0 if avg_gain > 0.0 else 50.0
        else:
            rs = avg_gain / avg_loss
            out[i] = 100.0 - (100.0 / (1.0 + rs))
    return out


def bollinger_series(
    closes: List[float],
    period: int = 20,
    num_std: float = 2.0,
) -> Tuple[List[Optional[float]], List[Optional[float]], List[Optional[float]]]:
    n = len(closes)
    upper: List[Optional[float]] = [None] * n
    mid: List[Optional[float]] = [None] * n
    lower: List[Optional[float]] = [None] * n
    if n < period or period <= 1:
        return upper, mid, lower

    for i in range(period - 1, n):
        window = closes[i - period + 1 : i + 1]
        mean = sum(window) / period
        var = sum((x - mean) ** 2 for x in window) / period
        std = math.sqrt(max(0.0, var))
        mid[i] = mean
        upper[i] = mean + num_std * std
        lower[i] = mean - num_std * std
    return upper, mid, lower


def adx_series(
    highs: List[float],
    lows: List[float],
    closes: List[float],
    period: int = 14,
) -> List[Optional[float]]:
    n = len(closes)
    out: List[Optional[float]] = [None] * n
    if n < period * 2 + 1 or period <= 1:
        return out

    tr_list = [0.0] * n
    pdm_list = [0.0] * n
    mdm_list = [0.0] * n
    for i in range(1, n):
        up_move = highs[i] - highs[i - 1]
        down_move = lows[i - 1] - lows[i]
        pdm_list[i] = up_move if (up_move > down_move and up_move > 0.0) else 0.0
        mdm_list[i] = down_move if (down_move > up_move and down_move > 0.0) else 0.0
        tr_list[i] = max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i - 1]),
            abs(lows[i] - closes[i - 1]),
        )

    tr_sm = sum(tr_list[1 : period + 1])
    pdm_sm = sum(pdm_list[1 : period + 1])
    mdm_sm = sum(mdm_list[1 : period + 1])

    dx_vals: List[float] = []
    for i in range(period, n):
        if i > period:
            tr_sm = tr_sm - (tr_sm / period) + tr_list[i]
            pdm_sm = pdm_sm - (pdm_sm / period) + pdm_list[i]
            mdm_sm = mdm_sm - (mdm_sm / period) + mdm_list[i]

        pdi = (100.0 * pdm_sm / tr_sm) if tr_sm > 0.0 else 0.0
        mdi = (100.0 * mdm_sm / tr_sm) if tr_sm > 0.0 else 0.0
        denom = pdi + mdi
        dx = (100.0 * abs(pdi - mdi) / denom) if denom > 0.0 else 0.0
        dx_vals.append(dx)

        if len(dx_vals) == period:
            out[i] = sum(dx_vals) / period
        elif len(dx_vals) > period:
            prev_adx = out[i - 1] if out[i - 1] is not None else dx
            out[i] = ((prev_adx * (period - 1)) + dx) / period

    return out


def compute_indicators(candles: List[Dict[str, Any]]) -> Dict[str, List[Optional[float]]]:
    opens = [float(c["open"]) for c in candles]
    highs = [float(c["high"]) for c in candles]
    lows = [float(c["low"]) for c in candles]
    closes = [float(c["close"]) for c in candles]
    ema20 = ema_series(closes, 20)
    ema50 = ema_series(closes, 50)
    rsi14 = rsi_series(closes, 14)
    bb_up, bb_mid, bb_low = bollinger_series(closes, 20, 2.0)
    adx14 = adx_series(highs, lows, closes, 14)
    return {
        "open": opens,
        "high": highs,
        "low": lows,
        "close": closes,
        "ema20": ema20,
        "ema50": ema50,
        "rsi14": rsi14,
        "bb_upper": bb_up,
        "bb_mid": bb_mid,
        "bb_lower": bb_low,
        "adx14": adx14,
    }


def evaluate_signal_at_index(
    candles: List[Dict[str, Any]],
    ind: Dict[str, List[Optional[float]]],
    idx: int,
    strategy: str,
    payout_pct: float = 85.0,
    min_payout_pct: float = 80.0,
) -> Dict[str, Any]:
    """
    Evaluate a strategy strictly at candle index `idx` using ONLY data <= idx.
    Returns `signal` in {"CALL", "PUT", "WAIT"} + clear bilingual explanation.
    """
    strat = normalize_strategy(strategy)
    if idx < 52 or idx >= len(candles):
        return {
            "signal": "WAIT",
            "blocked_by_payout": False,
            "confidence": 0,
            "reason_th": "กำลังรอข้อมูลแท่งเทียนขั้นต่ำ (52 แท่ง) เพื่อคำนวณ EMA 50 & ADX",
            "reason_en": "Waiting for minimum 52 candles to warm up EMA 50 & ADX.",
        }

    e20 = ind["ema20"][idx]
    e20_prev = ind["ema20"][idx - 1]
    e50 = ind["ema50"][idx]
    e50_prev = ind["ema50"][idx - 1]
    rsi = ind["rsi14"][idx]
    rsi_prev = ind["rsi14"][idx - 1]
    bb_u = ind["bb_upper"][idx]
    bb_m = ind["bb_mid"][idx]
    bb_l = ind["bb_lower"][idx]
    adx = ind["adx14"][idx]

    if any(v is None for v in (e20, e20_prev, e50, e50_prev, rsi, rsi_prev, bb_u, bb_m, bb_l, adx)):
        return {
            "signal": "WAIT",
            "blocked_by_payout": False,
            "confidence": 0,
            "reason_th": "อินดิเคเตอร์ยังอุ่นเครื่องไม่ครบ",
            "reason_en": "Indicators still warming up.",
        }

    o = float(candles[idx]["open"])
    h = float(candles[idx]["high"])
    l = float(candles[idx]["low"])
    c = float(candles[idx]["close"])
    prev_c = float(candles[idx - 1]["close"])
    prev_l = float(candles[idx - 1]["low"])
    prev_h = float(candles[idx - 1]["high"])
    bar_range = max(h - l, 1e-12)
    body_ratio = abs(c - o) / bar_range
    bull_candle = c > o
    bear_candle = c < o
    close_pos = (c - l) / bar_range  # 0 at low, 1 at high

    signal = "WAIT"
    conf = 0
    reason_th = "ยังไม่ครบเงื่อนไขเข้าเทรด — รอจังหวะที่ปลอดภัยกว่า"
    reason_en = "No high-probability setup — staying flat."

    if strat == "trend_pullback":
        uptrend = (e20 > e50) and (e20 >= e20_prev)
        downtrend = (e20 < e50) and (e20 <= e20_prev)
        # Pullback tolerance near EMA20 (within 0.28% or touched EMA20 in last 2 bars)
        pull_up = (l <= e20 * 1.0028 or prev_l <= e20 * 1.0028) and (c >= e50 * 0.997)
        pull_dn = (h >= e20 * 0.9972 or prev_h >= e20 * 0.9972) and (c <= e50 * 1.003)

        if uptrend and pull_up and (36.0 <= rsi <= 65.0) and (rsi > rsi_prev) and bull_candle and (c >= e20 * 0.999):
            signal = "CALL"
            conf = min(92, int(68 + (rsi - rsi_prev) * 2.5 + body_ratio * 15))
            reason_th = f"ขาขึ้น EMA20>EMA50 + ย่อแตะ EMA20 + RSI {rsi:.1f} หักขึ้น + แท่งเขียวคอนเฟิร์ม"
            reason_en = f"Uptrend EMA20>EMA50 pullback + RSI {rsi:.1f} rising + bullish candle"
        elif downtrend and pull_dn and (35.0 <= rsi <= 64.0) and (rsi < rsi_prev) and bear_candle and (c <= e20 * 1.001):
            signal = "PUT"
            conf = min(92, int(68 + (rsi_prev - rsi) * 2.5 + body_ratio * 15))
            reason_th = f"ขาลง EMA20<EMA50 + ดีดแตะ EMA20 + RSI {rsi:.1f} หักลง + แท่งแดงคอนเฟิร์ม"
            reason_en = f"Downtrend EMA20<EMA50 bounce + RSI {rsi:.1f} falling + bearish candle"
        else:
            trend_lbl = "ขาขึ้น" if e20 > e50 else "ขาลง"
            reason_th = f"เทรนด์ {trend_lbl} (RSI {rsi:.1f}) — รอย่อพักตัว + แท่งเทียนยืนยัน"
            reason_en = f"Trend {'UP' if e20 > e50 else 'DOWN'} (RSI {rsi:.1f}) — waiting for pullback confirmation"

    elif strat == "bb_rsi_adx":
        sideways = adx < 25.0
        if not sideways:
            reason_th = f"ADX {adx:.1f} >= 25 (ตลาดมีเทรนด์แรง) — งดสวนเทรนด์เพื่อความปลอดภัย"
            reason_en = f"ADX {adx:.1f} >= 25 (trending regime) — mean-reversion paused."
        else:
            touched_lower = (l <= bb_l * 1.0005) or (prev_c <= bb_l)
            touched_upper = (h >= bb_u * 0.9995) or (prev_c >= bb_u)
            if touched_lower and (rsi <= 35.0 or (rsi_prev <= 33.0 and rsi > rsi_prev)) and (bull_candle or close_pos >= 0.52):
                signal = "CALL"
                conf = min(90, int(66 + max(0.0, 38.0 - rsi) * 1.4 + (25.0 - adx) * 0.7))
                reason_th = f"ไซด์เวย์ ADX {adx:.1f}<25 + แตะขอบล่าง BB + RSI {rsi:.1f} Oversold ดีดกลับ"
                reason_en = f"Sideways ADX {adx:.1f}<25 + lower BB touch + oversold RSI {rsi:.1f} rebound"
            elif touched_upper and (rsi >= 65.0 or (rsi_prev >= 67.0 and rsi < rsi_prev)) and (bear_candle or close_pos <= 0.48):
                signal = "PUT"
                conf = min(90, int(66 + max(0.0, rsi - 62.0) * 1.4 + (25.0 - adx) * 0.7))
                reason_th = f"ไซด์เวย์ ADX {adx:.1f}<25 + แตะขอบบน BB + RSI {rsi:.1f} Overbought ย่อกลับ"
                reason_en = f"Sideways ADX {adx:.1f}<25 + upper BB touch + overbought RSI {rsi:.1f} rejection"
            else:
                reason_th = f"ไซด์เวย์ ADX {adx:.1f}<25 (RSI {rsi:.1f}) — รอราคาแตะขอบ BB + RSI สุดโต่ง"
                reason_en = f"Sideways ADX {adx:.1f}<25 (RSI {rsi:.1f}) — waiting for BB + RSI extreme"

    elif strat == "confluence_guard":
        healthy_adx = 14.0 <= adx <= 42.0
        strong_body = body_ratio >= 0.35
        bb_span = max(bb_u - bb_l, 1e-12)
        bb_pos = (c - bb_l) / bb_span  # 0 at lower band, 1 at upper band

        uptrend = (e20 > e50) and (e20 > e20_prev) and (e50 >= e50_prev * 0.9999)
        downtrend = (e20 < e50) and (e20 < e20_prev) and (e50 <= e50_prev * 1.0001)

        if (
            healthy_adx
            and strong_body
            and uptrend
            and bull_candle
            and (46.0 <= rsi <= 66.0)
            and (rsi > rsi_prev + 0.4)
            and (0.42 <= bb_pos <= 0.84)
            and (c > e20)
        ):
            signal = "CALL"
            conf = min(95, int(74 + body_ratio * 14 + (rsi - rsi_prev) * 2.0))
            reason_th = f"Confluence 4 ชั้นผ่านครบ: เทรนด์ขึ้น + ADX {adx:.1f} + RSI {rsi:.1f} เร่งขึ้น + เนื้อเทียนชัด"
            reason_en = f"4-layer CALL confluence: uptrend + ADX {adx:.1f} + RSI {rsi:.1f} rising + solid body"
        elif (
            healthy_adx
            and strong_body
            and downtrend
            and bear_candle
            and (34.0 <= rsi <= 54.0)
            and (rsi < rsi_prev - 0.4)
            and (0.16 <= bb_pos <= 0.58)
            and (c < e20)
        ):
            signal = "PUT"
            conf = min(95, int(74 + body_ratio * 14 + (rsi_prev - rsi) * 2.0))
            reason_th = f"Confluence 4 ชั้นผ่านครบ: เทรนด์ลง + ADX {adx:.1f} + RSI {rsi:.1f} เร่งลง + เนื้อเทียนชัด"
            reason_en = f"4-layer PUT confluence: downtrend + ADX {adx:.1f} + RSI {rsi:.1f} falling + solid body"
        else:
            reason_th = f"Confluence Guard รอเงื่อนไขครบ 4 ชั้น (ADX {adx:.1f} · RSI {rsi:.1f})"
            reason_en = f"Confluence Guard waiting for all 4 filters (ADX {adx:.1f} · RSI {rsi:.1f})"

    # Mandatory Min Payout Gate check!
    blocked_by_payout = False
    if signal in ("CALL", "PUT") and payout_pct < min_payout_pct:
        blocked_by_payout = True
        orig_sig = signal
        signal = "WAIT"
        reason_th = f"บล็อกสัญญาณ {orig_sig}: Payout {payout_pct:.0f}% ต่ำกว่าเกณฑ์ขั้นต่ำ {min_payout_pct:.0f}% (Min Payout Gate)"
        reason_en = f"Blocked {orig_sig}: Payout {payout_pct:.0f}% is below Min Payout Gate ({min_payout_pct:.0f}%)"

    return {
        "signal": signal,
        "blocked_by_payout": blocked_by_payout,
        "confidence": conf,
        "reason_th": reason_th,
        "reason_en": reason_en,
    }


def evaluate_latest_signal(
    candles: List[Dict[str, Any]],
    strategy: str,
    payout_pct: float = 85.0,
    min_payout_pct: float = 80.0,
) -> Dict[str, Any]:
    """Evaluate the latest closed candle and return signal + current indicator values."""
    strat = normalize_strategy(strategy)
    if not candles:
        return {
            "strategy": strat,
            "signal": "WAIT",
            "blocked_by_payout": False,
            "confidence": 0,
            "reason_th": "ไม่มีข้อมูลแท่งเทียน",
            "reason_en": "No candles available.",
            "indicators": {},
        }
    ind = compute_indicators(candles)
    idx = len(candles) - 1
    res = evaluate_signal_at_index(
        candles, ind, idx, strat, payout_pct=payout_pct, min_payout_pct=min_payout_pct
    )

    def _r(val: Optional[float], dec: int = 5) -> Optional[float]:
        return round(float(val), dec) if val is not None and math.isfinite(float(val)) else None

    px = float(candles[idx]["close"])
    dec = 5 if px < 5.0 else (3 if px < 100.0 else 2)
    res["strategy"] = strat
    res["indicators"] = {
        "price": round(px, dec),
        "ema20": _r(ind["ema20"][idx], dec),
        "ema50": _r(ind["ema50"][idx], dec),
        "rsi14": _r(ind["rsi14"][idx], 2),
        "bb_upper": _r(ind["bb_upper"][idx], dec),
        "bb_mid": _r(ind["bb_mid"][idx], dec),
        "bb_lower": _r(ind["bb_lower"][idx], dec),
        "adx14": _r(ind["adx14"][idx], 2),
    }
    return res


def build_live_chart_payload(
    candles: List[Dict[str, Any]],
    strategy: str,
    payout_pct: float = 85.0,
    min_payout_pct: float = 80.0,
    display_bars: int = 90,
) -> Dict[str, Any]:
    """Build live price + EMA20/EMA50 + BB + CALL/PUT signal markers for Tab 1 EChart."""
    strat = normalize_strategy(strategy)
    if not candles:
        return {
            "times": [],
            "closes": [],
            "ema20": [],
            "ema50": [],
            "bb_upper": [],
            "bb_lower": [],
            "markers": [],
        }

    ind = compute_indicators(candles)
    n = len(candles)
    start = max(0, n - max(30, display_bars))
    px_ref = float(candles[-1]["close"])
    dec = 5 if px_ref < 5.0 else (3 if px_ref < 100.0 else 2)

    def _fmt(arr: List[Optional[float]], i: int) -> Optional[float]:
        v = arr[i]
        return round(float(v), dec) if v is not None and math.isfinite(float(v)) else None

    times: List[str] = []
    closes: List[float] = []
    ema20: List[Optional[float]] = []
    ema50: List[Optional[float]] = []
    bb_up: List[Optional[float]] = []
    bb_low: List[Optional[float]] = []
    markers: List[Dict[str, Any]] = []

    last_marker_i = -10
    for i in range(start, n):
        t_lbl = str(candles[i].get("time_ict", ""))[-8:-3] or str(i)
        c_val = round(float(candles[i]["close"]), dec)
        times.append(t_lbl)
        closes.append(c_val)
        ema20.append(_fmt(ind["ema20"], i))
        ema50.append(_fmt(ind["ema50"], i))
        bb_up.append(_fmt(ind["bb_upper"], i))
        bb_low.append(_fmt(ind["bb_lower"], i))

        if i >= 52 and (i - last_marker_i) >= 4:
            ev = evaluate_signal_at_index(
                candles, ind, i, strat, payout_pct=payout_pct, min_payout_pct=min_payout_pct
            )
            if ev["signal"] in ("CALL", "PUT"):
                last_marker_i = i
                markers.append(
                    {
                        "x_idx": i - start,
                        "time": t_lbl,
                        "price": c_val,
                        "direction": ev["signal"],
                        "confidence": ev["confidence"],
                    }
                )

    return {
        "decimals": dec,
        "times": times,
        "closes": closes,
        "ema20": ema20,
        "ema50": ema50,
        "bb_upper": bb_up,
        "bb_lower": bb_low,
        "markers": markers[-10:],  # Keep chart uncluttered & crisp
    }
