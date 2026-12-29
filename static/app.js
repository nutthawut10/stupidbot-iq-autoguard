/* ==========================================================================
   StupidBot IQ Auto-Guard v1.0.0 — Swiss-Modern Light Interactive Frontend
   - Signature Burnt Orange Accent (#EA580C) on Warm Stone-White (#FAF9F7)
   - 100% escapeHtml() on dynamic DOM content (0 Stored XSS)
   - Strict parseNumOrDefault() (never falsy || overwriting 0!)
   - Direct Data Labels & Axis Titles on ALL 8 ECharts Visualizations
   - Full Thai / English i18n toggle
   ========================================================================== */

(() => {
  "use strict";

  const FONT_FAMILY = "'Prompt', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif";
  const COLORS = {
    accent: "#EA580C",
    accentSoft: "#FB923C",
    accentTint: "#FFF7ED",
    accentBorder: "#FED7AA",
    pos: "#047857",
    posSoft: "#10B981",
    neg: "#B91C1C",
    negSoft: "#F87171",
    warn: "#B45309",
    slate: "#57534E",
    muted: "#78716C",
    border: "#E7E5E4",
    gridLine: "#F5F5F4",
    text: "#1C1917",
    blueRef: "#2563EB",
  };

  const I18N = {
    th: {
      nav_bot: "บอทเทรดอัตโนมัติ + SL/TP",
      nav_bot_short: "Auto-Bot",
      nav_backtest: "ทดสอบกลยุทธ์จริง",
      nav_backtest_short: "Backtest",
      nav_math: "คณิตศาสตร์ Payout & เสี่ยง",
      nav_math_short: "Math Lab",
      nav_journal: "ประวัติการเทรด & บันทึก",
      nav_journal_short: "Journal",
      bot_title: "บอทเทรด IQ Option อัตโนมัติ พร้อมระบบตัด Stop Loss / Take Profit",
      bot_sub: "ใช้งานได้ทันทีในโหมด Demo Live Sim ($10,000) จากกราฟจริงไม่ต้องล็อกอิน หรือเชื่อมบัญชี IQ Option จริง (เริ่มต้น PRACTICE อัตโนมัติ)",
      btn_start_bot: "เริ่มรัน Auto-Bot",
      btn_emergency_stop: "หยุดฉุกเฉิน STOP",
      btn_step_once: "จำลอง 1 รอบสัญญาณจริง",
      btn_reset_daily: "รีเซ็ต SL/TP วันนี้",
      kpi_balance: "ยอดเงินบัญชี & โหมด",
      kpi_daily_pnl: "กำไร/ขาดทุนวันนี้ (Daily PnL)",
      kpi_winrate: "Win Rate รอบนี้ vs จุดคุ้มทุน",
      kpi_guard_status: "แพ้ติดกัน & Payout ปัจจุบัน",
      conn_title: "โหมดเชื่อมต่อ (Connection)",
      conn_demo: "Demo Live Sim",
      conn_iq: "IQ Option Account",
      conn_demo_desc: "ดึงแท่งเทียนจริงแบบเรียลไทม์จาก Binance Public API (EUR/USD, BTC, ETH, SOL, Gold, XRP) จำลอง Payout 82%–86% และพอร์ตฝึกซ้อม $10,000 โดยไม่ต้องใส่รหัสผ่าน",
      label_demo_payout: "ทดสอบจำลอง Payout (%)",
      btn_reset_bal: "รีเซ็ตทุน Demo $10k",
      conn_iq_note: "เชื่อมต่อตรงผ่าน IQ Option Auth/WebSocket · รหัสผ่านอยู่ในหน่วยความจำชั่วคราวเท่านั้น ไม่บันทึกลงไฟล์หรือ SQLite และเริ่มที่บัญชี PRACTICE อัตโนมัติทุกครั้ง",
      label_password: "รหัสผ่าน (ไม่บันทึกลงดิสก์)",
      btn_iq_login: "เชื่อมต่อ IQ Option (PRACTICE Default)",
      btn_disconnect: "ตัดการเชื่อมต่อ",
      btn_switch_real: "สลับไปบัญชี REAL (ต้องยืนยัน)",
      guard_cfg_title: "ตั้งค่ากลยุทธ์ & Hard Risk Guard (SL / TP / Circuit Breaker)",
      flat_stake_badge: "Fixed Flat Stake · ไม่ทบไม้ Martingale",
      label_asset: "สินทรัพย์ (Asset)",
      label_strategy: "กลยุทธ์อัตโนมัติ",
      label_expiry: "ระยะหมดอายุ (Expiry)",
      label_stake: "ขนาดไม้คงที่ ($1–$500)",
      label_daily_tp: "Daily Take Profit ($)",
      label_daily_sl: "Daily Stop Loss ($)",
      label_max_consec: "หยุดเมื่อแพ้ติดกัน (ไม้)",
      label_min_payout: "Min Payout Gate (%)",
      label_cooldown: "Cooldown พักไม้ (นาที)",
      btn_apply_cfg: "บันทึกตั้งค่า Guard",
      anti_martingale_short: "ใช้เงินคงที่ต่อไม้ (แนะนำ 1% ของพอร์ต) ห้ามทบไม้ Martingale ที่เสี่ยงล้างพอร์ต",
      chart_live_title: "กราฟราคาสด + EMA 20/50 + Bollinger Bands & จุดสัญญาณ CALL/PUT",
      chart_gauge_title: "มาตรวัด Daily Stop Loss / Take Profit Guard",
      feed_title: "บันทึกการทำงาน Auto-Guard ล่าสุด",
      bt_title: "ห้องทดลอง Backtest กลยุทธ์บนแท่งเทียนจริง (Zero-Lookahead)",
      bt_sub: "ทดสอบย้อนหลัง 500–1,000 แท่งจริง เทียบ 3 กลยุทธ์หลัก vs ไม่ตั้ง SL vs Random 50/50 และพิสูจน์การล้างพอร์ตของ Martingale 2.2x",
      label_candles: "จำนวนแท่ง",
      btn_run_bt: "รัน Backtest",
      bt_kpi_pnl: "กำไร/ขาดทุนสุทธิ (Auto-Guard)",
      bt_kpi_wr: "Win Rate vs จุดคุ้มทุน",
      bt_kpi_dd: "Max Drawdown & Profit Factor",
      bt_kpi_guard: "วันที่ Auto-Guard ตัดหยุดให้",
      chart_bt_eq_title: "เส้นพอร์ตสะสม: Auto-Guard vs ไม่ตั้ง SL (No-SL) vs Random 50/50",
      chart_bt_bar_title: "เปรียบเทียบ Win Rate (%) และ Net ROI (%) ทุกกลยุทธ์",
      chart_bt_bar_note: "เทียบข้อมูลแท่งเทียนชุดเดียวกัน 100%",
      chart_bt_donut_title: "สัดส่วนผลลัพธ์ WIN / LOSS / TIE",
      chart_bt_hm_title: "Heatmap อัตราชนะรายชั่วโมง เวลาไทย (UTC+7 · 00:00–23:00 ICT)",
      chart_bt_hm_note: "เขียว: สูงกว่าจุดคุ้มทุน · แดง: ต่ำกว่าจุดคุ้มทุน · เทา: ไม่มีสัญญาณ",
      bt_table_title: "ตารางเปรียบเทียบผลลัพธ์ทุกกลยุทธ์ + Martingale 2.2x",
      th_strategy: "กลยุทธ์",
      th_trades: "จำนวนไม้",
      th_final_eq: "พอร์ตสุดท้าย",
      th_net_pnl: "กำไร/ขาดทุนสุทธิ",
      th_status: "สถานะ",
      math_title: "ห้องแล็บคณิตศาสตร์ Payout, Break-Even และกับดัก Martingale",
      math_sub: "คำนวณ Win Rate ขั้นต่ำเพื่อไม่ขาดทุน (1 / (1 + Payout)) และพิสูจน์ว่าทำไมการทบไม้ Martingale จึงล้างพอร์ตเร็วกว่าที่คิด",
      label_assumed_wr: "Win Rate ของคุณ (%)",
      label_capital: "เงินทุนตั้งต้น ($)",
      label_base_stake: "ไม้เริ่มต้น ($)",
      label_mart_mult: "ตัวคูณ Martingale",
      label_streak: "แพ้ติดกัน (ไม้)",
      btn_calc_math: "คำนวณ",
      anti_mart_title: "สรุปคณิตศาสตร์ความเสี่ยง:",
      math_kpi_be: "Win Rate จุดคุ้มทุน (Break-Even)",
      math_kpi_ev: "ค่าคาดหวัง (EV ต่อไม้ / 100 ไม้)",
      math_kpi_blowup: "Martingale พอร์ตแตกที่ไม้แพ้ติดกัน",
      math_kpi_flat: "Flat Stake เมื่อแพ้ติดกันเท่ากัน",
      chart_math_be_title: "เส้นจุดคุ้มทุน Break-Even Win Rate ตามระดับ Payout (65%–95%)",
      chart_math_mart_title: "Flat Stake vs Martingale: ทุนสะสมที่ต้องใช้เมื่อแพ้ติดกัน 1–8 ไม้",
      math_table_title: "ตารางเปรียบเทียบ Flat Stake vs Martingale ทีละไม้ (1–10 ไม้แพ้ติดกัน)",
      th_step: "แพ้ติดกัน",
      th_flat_cum: "Flat ขาดทุนสะสม",
      th_mart_cum: "Martingale ทุนสะสม",
      th_streak_prob: "โอกาสเจอใน 100 ไม้",
      j_title: "สมุดบันทึกประวัติการเทรดถาวร (SQLite Trade Journal)",
      j_sub: "บันทึกทุกไม้ลงฐานข้อมูล SQLite ข้างไฟล์โปรแกรม พร้อมตัวกรองกลยุทธ์/ผลลัพธ์ และส่งออก CSV (ป้องกัน Formula Injection) / JSON",
      btn_refresh: "รีเฟรช",
      j_kpi_total: "จำนวนไม้ทั้งหมด",
      j_kpi_wr: "Win Rate รวม",
      j_kpi_pnl: "กำไร/ขาดทุนสะสม (Net PnL)",
      j_kpi_streak: "สถิติชนะ / แพ้ติดกันสูงสุด",
      filter_all_strat: "ทุกกลยุทธ์",
      filter_all_mode: "ทุกโหมด",
      filter_all: "ทั้งหมด",
      th_time: "เวลา (ICT)",
      th_mode: "โหมด",
      th_asset: "สินทรัพย์",
      th_dir: "ทิศทาง",
      th_outcome: "ผลลัพธ์",
      th_reason: "Guard / เหตุผล",
      th_action: "ลบ",
      footer_disclaimer: "การเทรดออปชันมีความเสี่ยงสูงต่อเงินต้น ทดสอบในโหมด Demo/PRACTICE ก่อนเสมอ · ไม่ใช่คำแนะนำการลงทุน",
      real_modal_title: "ยืนยันการเปิดใช้งานบัญชีเงินจริง (REAL ACCOUNT)",
      real_modal_sub: "ระบบป้องกันความปลอดภัยสองชั้นก่อนส่งคำสั่งซื้อขายด้วยเงินจริง",
      real_modal_warn: "คำเตือน: บัญชี REAL ใช้เงินจริงในการเปิดออเดอร์บน IQ Option กรุณาตั้งค่า Daily Stop Loss, Max Consecutive Losses และขนาดไม้คงที่ (Flat Stake) ให้เรียบร้อยก่อนเสมอ",
      real_modal_label: "พิมพ์ข้อความยืนยันให้ตรงทุกตัวอักษร: ENABLE REAL ACCOUNT",
      btn_cancel: "ยกเลิก (อยู่ PRACTICE ต่อ)",
      btn_confirm_real: "ยืนยันสลับไปบัญชี REAL",
      about_callout: "ทำงานทันทีในโหมด Demo Live Sim ($10,000) โดยไม่ต้องล็อกอิน และรองรับการเชื่อมต่อบัญชี IQ Option จริงโดยเริ่มต้นที่ PRACTICE เสมอ รหัสผ่านอยู่ในหน่วยความจำชั่วคราวและไม่บันทึกลงดิสก์",
      btn_close: "ปิด",
    },
    en: {
      nav_bot: "Auto-Bot & Live Guard",
      nav_bot_short: "Auto-Bot",
      nav_backtest: "Strategy Backtest Lab",
      nav_backtest_short: "Backtest",
      nav_math: "Break-Even & Martingale Math",
      nav_math_short: "Math Lab",
      nav_journal: "Trade Journal & Export",
      nav_journal_short: "Journal",
      bot_title: "IQ Option Automated Trading Bot with Hard Stop Loss / Take Profit",
      bot_sub: "Runs out-of-the-box in Zero-Login Demo Live Sim ($10,000) with real Binance candles, or connect IQ Option (automatic PRACTICE default).",
      btn_start_bot: "Start Auto-Bot",
      btn_emergency_stop: "Emergency STOP",
      btn_step_once: "Run 1 Live Signal Cycle",
      btn_reset_daily: "Reset Daily SL/TP",
      kpi_balance: "Account Balance & Mode",
      kpi_daily_pnl: "Daily Net PnL",
      kpi_winrate: "Session Win Rate vs Break-Even",
      kpi_guard_status: "Consec Losses & Live Payout",
      conn_title: "Connection Mode",
      conn_demo: "Demo Live Sim",
      conn_iq: "IQ Option Account",
      conn_demo_desc: "Streams real 1m/5m candles from public Binance REST API (EUR/USD, BTC, ETH, SOL, Gold, XRP) with realistic 82%–86% payout and $10,000 virtual Practice balance — zero login required.",
      label_demo_payout: "Test Payout Override (%)",
      btn_reset_bal: "Reset Demo $10k",
      conn_iq_note: "Direct IQ Option Auth/WebSocket adapter · Passwords stay strictly in memory (never written to disk/SQLite) and ALWAYS default to PRACTICE account.",
      label_password: "Password (memory only, never saved)",
      btn_iq_login: "Connect IQ Option (PRACTICE Default)",
      btn_disconnect: "Disconnect",
      btn_switch_real: "Switch to REAL (Gated)",
      guard_cfg_title: "Strategy & Hard Risk Guard (SL / TP / Circuit Breaker)",
      flat_stake_badge: "Fixed Flat Stake · Anti-Martingale",
      label_asset: "Asset",
      label_strategy: "Strategy",
      label_expiry: "Expiry",
      label_stake: "Flat Stake ($1–$500)",
      label_daily_tp: "Daily Take Profit ($)",
      label_daily_sl: "Daily Stop Loss ($)",
      label_max_consec: "Max Consec Losses",
      label_min_payout: "Min Payout Gate (%)",
      label_cooldown: "Cooldown (min)",
      btn_apply_cfg: "Save Guard Config",
      anti_martingale_short: "Fixed flat stake (recommended 1% of account) — avoids catastrophic Martingale blowups.",
      chart_live_title: "Live Price + EMA 20/50 + Bollinger Bands & CALL/PUT Signals",
      chart_gauge_title: "Daily Stop Loss / Take Profit Progress Gauge",
      feed_title: "Live Auto-Guard Activity Feed",
      bt_title: "Real Historical Strategy Backtest Lab (Zero-Lookahead)",
      bt_sub: "Backtests 500–1,000 real candles across all 3 strategies vs No-SL vs Random 50/50 vs Martingale 2.2x blowup comparison.",
      label_candles: "Candles",
      btn_run_bt: "Run Backtest",
      bt_kpi_pnl: "Net PnL (Auto-Guard)",
      bt_kpi_wr: "Win Rate vs Break-Even",
      bt_kpi_dd: "Max Drawdown & Profit Factor",
      bt_kpi_guard: "Auto-Guard Halt Days",
      chart_bt_eq_title: "Cumulative Equity Curve: Auto-Guard vs No-SL vs Random 50/50",
      chart_bt_bar_title: "Strategy Win Rate (%) & Net ROI (%) Comparison",
      chart_bt_bar_note: "Apples-to-apples on identical historical candles",
      chart_bt_donut_title: "WIN / LOSS / TIE Breakdown",
      chart_bt_hm_title: "Hourly Win-Rate Heatmap (UTC+7 · 00:00–23:00 ICT)",
      chart_bt_hm_note: "Emerald: above break-even · Crimson: below break-even · Neutral: no trades",
      bt_table_title: "All-Strategies + Martingale 2.2x Comparison Table",
      th_strategy: "Strategy",
      th_trades: "Trades",
      th_final_eq: "Final Equity",
      th_net_pnl: "Net PnL",
      th_status: "Status",
      math_title: "Break-Even Payout & Martingale Blowup Math Lab",
      math_sub: "Interactive fixed-payout expectancy calculator (1 / (1 + Payout)) and exact proof of how Martingale losing streaks wipe accounts.",
      label_assumed_wr: "Assumed Win Rate (%)",
      label_capital: "Starting Capital ($)",
      label_base_stake: "Base Stake ($)",
      label_mart_mult: "Martingale Multiplier",
      label_streak: "Losing Streak",
      btn_calc_math: "Calculate",
      anti_mart_title: "Risk Math Verdict:",
      math_kpi_be: "Break-Even Win Rate",
      math_kpi_ev: "Expected Value (Per Trade / 100)",
      math_kpi_blowup: "Martingale Blowup Streak",
      math_kpi_flat: "Flat Stake Loss at Same Streak",
      chart_math_be_title: "Payout % vs Break-Even Win Rate Curve (65%–95%)",
      chart_math_mart_title: "Flat Stake vs Martingale: Cumulative Capital Risked (Steps 1–8)",
      math_table_title: "Flat Stake vs Martingale Escalation Table (1–10 Consecutive Losses)",
      th_step: "Loss Streak",
      th_flat_cum: "Flat Cum. Loss",
      th_mart_cum: "Martingale Cum. Risk",
      th_streak_prob: "Prob in 100 Trades",
      j_title: "Persistent SQLite Trade Journal & Export",
      j_sub: "Local SQLite trade ledger stored next to the executable, filterable by strategy/outcome/mode with formula-safe CSV & JSON export.",
      btn_refresh: "Refresh",
      j_kpi_total: "Total Trades",
      j_kpi_wr: "Overall Win Rate",
      j_kpi_pnl: "Cumulative Net PnL",
      j_kpi_streak: "Best Win / Worst Loss Streak",
      filter_all_strat: "All Strategies",
      filter_all_mode: "All Modes",
      filter_all: "All",
      th_time: "Time (ICT)",
      th_mode: "Mode",
      th_asset: "Asset",
      th_dir: "Side",
      th_outcome: "Outcome",
      th_reason: "Guard / Reason",
      th_action: "Del",
      footer_disclaimer: "Fixed-time options carry high risk of capital loss. Always test in Demo/PRACTICE first · Not financial advice.",
      real_modal_title: "Confirm REAL IQ Option Account Activation",
      real_modal_sub: "Explicit safety gate required before trading real capital",
      real_modal_warn: "WARNING: REAL account trades live money on IQ Option. Verify Daily Stop Loss, Max Consecutive Losses, and Fixed Flat Stake before enabling.",
      real_modal_label: "Type exact confirmation phrase: ENABLE REAL ACCOUNT",
      btn_cancel: "Cancel (Stay in PRACTICE)",
      btn_confirm_real: "Confirm Switch to REAL",
      about_callout: "Works immediately in Zero-Login Demo Live Sim ($10,000) and supports real IQ Option accounts with automatic PRACTICE default. Passwords remain strictly in memory and are never persisted.",
      btn_close: "Close",
    },
  };

  // ------------------------------------------------------------------
  // Security & Strict Numeric Helpers
  // ------------------------------------------------------------------
  function escapeHtml(value) {
    if (value === null || value === undefined) return "";
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  /** Strict numeric parser that NEVER treats 0 as falsy! */
  function parseNumOrDefault(raw, fallback) {
    if (raw === null || raw === undefined) return fallback;
    const str = String(raw).trim();
    if (str === "") return fallback;
    const n = Number(str);
    return Number.isFinite(n) ? n : fallback;
  }

  function parseOptionalNum(raw) {
    if (raw === null || raw === undefined) return null;
    const str = String(raw).trim();
    if (str === "") return null;
    const n = Number(str);
    return Number.isFinite(n) ? n : null;
  }

  function fmtUsd(val, decimals = 2) {
    const n = Number(val);
    if (!Number.isFinite(n)) return "—";
    const sign = n < 0 ? "-" : "";
    return `${sign}$${Math.abs(n).toLocaleString("en-US", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    })}`;
  }

  function fmtSignedUsd(val, decimals = 2) {
    const n = Number(val);
    if (!Number.isFinite(n)) return "—";
    const sign = n > 0 ? "+" : n < 0 ? "-" : "";
    return `${sign}$${Math.abs(n).toLocaleString("en-US", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    })}`;
  }

  function fmtPct(val, decimals = 2, signed = false) {
    const n = Number(val);
    if (!Number.isFinite(n)) return "—";
    const sign = signed && n > 0 ? "+" : "";
    return `${sign}${n.toFixed(decimals)}%`;
  }

  function fmtAssetPrice(val, decimals = 2) {
    const n = Number(val);
    if (!Number.isFinite(n)) return "—";
    return n.toLocaleString("en-US", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    });
  }

  function pnlClass(val) {
    const n = Number(val);
    if (!Number.isFinite(n) || n === 0) return "";
    return n > 0 ? "pos-text" : "neg-text";
  }

  function $(id) {
    return document.getElementById(id);
  }

  function isCompactViewport() {
    return window.innerWidth <= 640;
  }

  /** Compute clean 1/2/2.5/5 * 10^k rounded Y-axis bounds & interval */
  function niceAxisBounds(minVal, maxVal, targetSplits = 5) {
    const rawSpan = Math.max(maxVal - minVal, Math.abs(maxVal) * 0.001, 1e-5);
    const roughStep = rawSpan / Math.max(2, targetSplits);
    const mag = Math.pow(10, Math.floor(Math.log10(roughStep)));
    const norm = roughStep / mag;
    let niceNorm = 1;
    if (norm <= 1) niceNorm = 1;
    else if (norm <= 2) niceNorm = 2;
    else if (norm <= 2.5) niceNorm = 2.5;
    else if (norm <= 5) niceNorm = 5;
    else niceNorm = 10;
    const step = niceNorm * mag;
    const niceMin = Math.floor((minVal - rawSpan * 0.08) / step) * step;
    const niceMax = Math.ceil((maxVal + rawSpan * 0.1) / step) * step;
    return {
      min: Number(niceMin.toFixed(6)),
      max: Number(niceMax.toFixed(6)),
      interval: Number(step.toFixed(6)),
    };
  }

  // ------------------------------------------------------------------
  // Global State
  // ------------------------------------------------------------------
  const state = {
    lang: "th",
    activeTab: "bot",
    meta: null,
    botStatus: null,
    backtestData: null,
    mathData: null,
    journalData: null,
    jOutcome: "ALL",
    charts: {},
    toastTimer: null,
    pollTimer: null,
    configSynced: false,
    lastCompactMode: window.innerWidth <= 640,
  };

  function t(key) {
    return (I18N[state.lang] && I18N[state.lang][key]) || I18N.th[key] || key;
  }

  function showToast(msg) {
    const el = $("toastBanner");
    if (!el) return;
    el.textContent = String(msg || "");
    el.classList.add("show");
    if (state.toastTimer) clearTimeout(state.toastTimer);
    state.toastTimer = setTimeout(() => el.classList.remove("show"), 3400);
  }

  async function apiFetch(url, options = {}) {
    const resp = await fetch(url, options);
    const ct = resp.headers.get("content-type") || "";
    const body = ct.includes("application/json") ? await resp.json() : await resp.text();
    if (!resp.ok) {
      const detail =
        (body && (body.detail || body.message || body.error)) || `HTTP ${resp.status}`;
      throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
    }
    return body;
  }

  function getOrInitChart(id) {
    const dom = $(id);
    if (!dom || typeof window.echarts === "undefined") return null;
    if (state.charts[id]) return state.charts[id];
    const inst = window.echarts.init(dom, null, { renderer: "canvas" });
    state.charts[id] = inst;
    return inst;
  }

  function resizeAllCharts() {
    Object.values(state.charts).forEach((inst) => {
      try {
        if (inst && !inst.isDisposed()) inst.resize();
      } catch (_) {}
    });
  }

  // ------------------------------------------------------------------
  // Language & Tab Switching
  // ------------------------------------------------------------------
  function applyLanguage(lang) {
    state.lang = lang === "en" ? "en" : "th";
    document.documentElement.lang = state.lang;
    document.querySelectorAll(".lang-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.lang === state.lang);
    });
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      if (key) el.textContent = t(key);
    });
    if (state.botStatus) renderBotStatus(state.botStatus);
    if (state.backtestData) renderBacktest(state.backtestData);
    if (state.mathData) renderMathLab(state.mathData);
    if (state.journalData) renderJournal(state.journalData);
  }

  function switchTab(tabId) {
    state.activeTab = tabId;
    document.querySelectorAll(".nav-tab").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.tab === tabId);
    });
    document.querySelectorAll(".tab-panel").forEach((panel) => {
      panel.classList.toggle("active", panel.id === `tab-${tabId}`);
    });

    if (tabId === "backtest" && !state.backtestData) {
      runBacktest();
    } else if (tabId === "math" && !state.mathData) {
      runMathLab();
    } else if (tabId === "journal") {
      loadJournal();
    }
    setTimeout(resizeAllCharts, 45);
  }

  // ------------------------------------------------------------------
  // Bootstrap Meta (Assets + Strategies)
  // ------------------------------------------------------------------
  async function loadMeta() {
    const meta = await apiFetch("/api/meta");
    state.meta = meta;
    const assets = meta.assets || [];
    ["cfgAsset", "btAsset"].forEach((id) => {
      const sel = $(id);
      if (!sel) return;
      sel.innerHTML = assets
        .map(
          (a) =>
            `<option value="${escapeHtml(a.symbol)}">${escapeHtml(a.display)} (${escapeHtml(a.category)})</option>`
        )
        .join("");
    });
    renderStrategyExplanation($("cfgStrategy").value);
  }

  function renderStrategyExplanation(stratId) {
    if (!state.meta || !state.meta.strategies) return;
    const found = state.meta.strategies.find((s) => s.id === stratId) || state.meta.strategies[0];
    if (!found) return;
    $("stratExplainTitle").textContent = state.lang === "th" ? found.name_th : found.name_en;
    $("stratExplainDesc").textContent = state.lang === "th" ? found.summary_th : found.summary_en;
    const rules = state.lang === "th" ? found.rules_th : found.rules_en;
    $("stratExplainRules").innerHTML = (rules || [])
      .map((r) => `<li>${escapeHtml(r)}</li>`)
      .join("");
  }

  // ------------------------------------------------------------------
  // TAB 1: AUTO-BOT & LIVE GUARD
  // ------------------------------------------------------------------
  async function loadBotStatus() {
    try {
      const data = await apiFetch("/api/bot/status");
      state.botStatus = data;
      if (!state.configSynced && data.config) {
        syncConfigInputs(data.config, data.connection);
        state.configSynced = true;
      }
      renderBotStatus(data);
    } catch (err) {
      showToast(`Status Error: ${err.message}`);
    }
  }

  function syncConfigInputs(cfg, conn) {
    if ($("cfgAsset")) $("cfgAsset").value = cfg.asset;
    if ($("cfgStrategy")) $("cfgStrategy").value = cfg.strategy;
    if ($("cfgExpiry")) $("cfgExpiry").value = String(cfg.expiry_min);
    if ($("cfgStake")) $("cfgStake").value = String(cfg.stake_usd);
    if ($("cfgDailyTp")) $("cfgDailyTp").value = String(cfg.daily_tp_usd);
    if ($("cfgDailySl")) $("cfgDailySl").value = String(cfg.daily_sl_usd);
    if ($("cfgMaxConsec")) $("cfgMaxConsec").value = String(cfg.max_consec_losses);
    if ($("cfgMinPayout")) $("cfgMinPayout").value = String(cfg.min_payout_pct);
    if ($("cfgCooldown")) $("cfgCooldown").value = String(cfg.cooldown_min);
    if ($("demoPayoutOverride") && conn && conn.demo_payout_override !== null && conn.demo_payout_override !== undefined) {
      $("demoPayoutOverride").value = String(conn.demo_payout_override);
    }
  }

  function renderBotStatus(data) {
    const conn = data.connection || {};
    const cfg = data.config || {};
    const mkt = data.market || {};
    const met = data.metrics || {};
    const sig = data.signal || {};
    const assetMeta = data.asset_meta || {};

    // Topbar status pill
    const dot = $("botStatusDot");
    const stTxt = $("botStatusText");
    const modeShort =
      conn.mode === "iq_real" ? "IQ REAL" : conn.mode === "iq_practice" ? "IQ PRACTICE" : "DEMO SIM";
    dot.className = "status-dot";
    if (conn.mode === "iq_real") dot.classList.add("real");
    else if (data.running) dot.classList.add("running");
    else if (data.stop_reason) dot.classList.add("halted");
    stTxt.textContent = `${modeShort} · ${data.state}`;

    // Connection card badges & panes
    const badge = $("connAccountBadge");
    badge.textContent = modeShort;
    badge.className = `pill ${conn.mode === "iq_real" ? "pill-danger" : conn.mode === "iq_practice" ? "pill-safe" : "pill-orange"}`;
    if (conn.connected_iq) {
      $("iqLoginForm").classList.add("hidden");
      $("iqConnectedBox").classList.remove("hidden");
      $("iqConnectedEmail").textContent = conn.email_masked || "IQ Connected";
      $("iqAdapterLabel").textContent = `${conn.adapter || "WS"} · ${conn.account_type}`;
    } else {
      $("iqLoginForm").classList.remove("hidden");
      $("iqConnectedBox").classList.add("hidden");
    }

    // Start / Stop button states
    $("btnStartBot").disabled = Boolean(data.running);
    $("btnEmergencyStop").disabled = !data.running && !data.pending_trade;

    // Guard halt / celebration banner
    const banner = $("guardAlertBanner");
    if (data.stop_reason && (data.stop_banner_th || data.stop_banner_en)) {
      banner.classList.remove("hidden", "banner-tp", "banner-sl", "banner-consec", "banner-warn");
      if (data.stop_reason === "DAILY_TP_HIT") {
        banner.classList.add("banner-tp");
        $("guardBannerTitle").textContent =
          state.lang === "th" ? "AUTO-GUARD: ถึงเป้ากำไรรายวันแล้ว (DAILY TP HIT)" : "AUTO-GUARD: DAILY TAKE PROFIT TARGET REACHED";
      } else if (data.stop_reason === "DAILY_SL_HIT") {
        banner.classList.add("banner-sl");
        $("guardBannerTitle").textContent =
          state.lang === "th" ? "AUTO-GUARD: ตัดขาดทุนรายวันอัตโนมัติ (DAILY SL HIT)" : "AUTO-GUARD: DAILY STOP LOSS LIMIT TRIGGERED";
      } else if (data.stop_reason === "MAX_CONSEC_LOSSES") {
        banner.classList.add("banner-consec");
        $("guardBannerTitle").textContent =
          state.lang === "th" ? "AUTO-GUARD: ตัดเบรกเกอร์แพ้ติดกัน (CIRCUIT BREAKER)" : "AUTO-GUARD: MAX CONSECUTIVE LOSSES BREAKER";
      } else {
        banner.classList.add("banner-warn");
        $("guardBannerTitle").textContent =
          state.lang === "th" ? "บอทหยุดทำงานชั่วคราว" : "AUTO-BOT STOPPED";
      }
      $("guardBannerSub").textContent = state.lang === "th" ? data.stop_banner_th : data.stop_banner_en;
    } else {
      banner.classList.add("hidden");
    }

    // 4 Live KPIs
    $("kpiBalance").textContent = fmtUsd(met.balance_usd);
    $("kpiModeSub").textContent = `${modeShort} · ${mkt.data_source === "binance_live" ? "Live Binance Feed" : mkt.data_source === "iq_live" ? "Live IQ Feed" : "Offline Sim Feed"}`;

    const dpEl = $("kpiDailyPnl");
    dpEl.textContent = fmtSignedUsd(met.daily_pnl_usd);
    dpEl.className = `kpi-value num ${pnlClass(met.daily_pnl_usd)}`;
    $("kpiSlTpTarget").textContent = `TP +$${cfg.daily_tp_usd} (${met.tp_progress_pct}%) · SL -$${cfg.daily_sl_usd} (${met.sl_progress_pct}%)`;

    const wrEl = $("kpiWinRate");
    wrEl.textContent = `${Number(met.win_rate_pct || 0).toFixed(1)}%`;
    wrEl.className = `kpi-value num ${met.trades > 0 ? (met.win_rate_pct >= mkt.break_even_wr_pct ? "pos-text" : "neg-text") : ""}`;
    $("kpiRecordSub").textContent = `${met.wins || 0}W · ${met.losses || 0}L · ${met.ties || 0}T | BE ${Number(mkt.break_even_wr_pct || 54.05).toFixed(2)}%`;

    const cpEl = $("kpiConsecPayout");
    cpEl.textContent = `${met.consecutive_losses || 0}/${cfg.max_consec_losses} · ${Number(mkt.payout_pct || 85).toFixed(0)}%`;
    cpEl.className = `kpi-value num ${!mkt.payout_gate_pass || met.consecutive_losses >= cfg.max_consec_losses ? "neg-text" : ""}`;
    $("kpiGateSub").textContent = mkt.payout_gate_pass
      ? state.lang === "th"
        ? `Payout ผ่านเกณฑ์ (>= ${cfg.min_payout_pct}%)`
        : `Payout Gate PASS (>= ${cfg.min_payout_pct}%)`
      : state.lang === "th"
        ? `บล็อก! Payout ต่ำกว่า ${cfg.min_payout_pct}%`
        : `BLOCKED! Payout < ${cfg.min_payout_pct}%`;

    // Signal strip
    const sigPill = $("liveSignalPill");
    const sigCode = sig.signal || "WAIT";
    sigPill.textContent = sig.blocked_by_payout ? "BLOCKED" : sigCode;
    sigPill.className = `pill ${
      sigCode === "CALL" ? "pill-safe" : sigCode === "PUT" ? "pill-danger" : sig.blocked_by_payout ? "pill-warn" : "pill-neutral"
    }`;
    $("liveSignalReason").textContent = state.lang === "th" ? sig.reason_th || "—" : sig.reason_en || "—";

    const ind = sig.indicators || {};
    const dec = assetMeta.decimals || 2;
    $("liveIndicatorsRow").innerHTML = [
      `<span>EMA20: <strong>${escapeHtml(ind.ema20 !== null && ind.ema20 !== undefined ? fmtAssetPrice(ind.ema20, dec) : "—")}</strong></span>`,
      `<span>EMA50: <strong>${escapeHtml(ind.ema50 !== null && ind.ema50 !== undefined ? fmtAssetPrice(ind.ema50, dec) : "—")}</strong></span>`,
      `<span>RSI(14): <strong>${escapeHtml(ind.rsi14 !== null && ind.rsi14 !== undefined ? Number(ind.rsi14).toFixed(1) : "—")}</strong></span>`,
      `<span>ADX(14): <strong>${escapeHtml(ind.adx14 !== null && ind.adx14 !== undefined ? Number(ind.adx14).toFixed(1) : "—")}</strong></span>`,
    ].join("");

    $("liveMarketTag").textContent = `${assetMeta.display || mkt.asset} · ${fmtAssetPrice(mkt.price, dec)} · ${mkt.interval}`;
    $("gaugeMetaTag").textContent = `-$${cfg.daily_sl_usd} ↔ +$${cfg.daily_tp_usd}`;
    $("pendingTradeMeta").textContent = data.pending_trade
      ? `OPEN ${data.pending_trade.direction} (${data.pending_trade.remaining_sec}s)`
      : met.cooldown_remaining_sec > 0
        ? `Cooldown ${met.cooldown_remaining_sec}s`
        : "";

    renderStrategyExplanation($("cfgStrategy").value);

    // Event feed
    const feed = data.events || [];
    $("botEventFeed").innerHTML = feed.length
      ? feed
          .slice(0, 14)
          .map(
            (ev) => `
          <div class="event-row lvl-${escapeHtml(ev.level || "info")}">
            <span class="event-time num">${escapeHtml(String(ev.time_ict || "").slice(11, 19))}</span>
            <span class="event-msg">${escapeHtml(state.lang === "th" ? ev.message_th : ev.message_en)}</span>
          </div>`
          )
          .join("")
      : `<div class="muted-note">—</div>`;

    renderLiveSignalChart(data);
    renderDailyGaugeChart(data);
  }

  // Chart 1: Live Price + EMA20/EMA50 & BB Signal Chart (endLabels + CALL/PUT markPoints)
  function renderLiveSignalChart(data) {
    const ch = getOrInitChart("chartLiveSignal");
    if (!ch || !data.chart || !data.chart.times || !data.chart.times.length) return;
    const compact = isCompactViewport();
    const c = data.chart;
    const dec = c.decimals || 2;
    const allNums = [
      ...(c.closes || []),
      ...(c.ema20 || []),
      ...(c.ema50 || []),
      ...(c.bb_upper || []),
      ...(c.bb_lower || []),
    ].filter((v) => v !== null && v !== undefined && Number.isFinite(Number(v)));
    const minP = allNums.length ? Math.min(...allNums) : 0;
    const maxP = allNums.length ? Math.max(...allNums) : 1;
    const bounds = niceAxisBounds(minP, maxP, compact ? 4 : 5);

    const axisNameStyle = {
      fontFamily: FONT_FAMILY,
      fontSize: compact ? 10 : 11,
      fontWeight: 600,
      color: COLORS.slate,
    };

    const mkEndLabel = (tag, color, borderColor) => ({
      show: true,
      distance: 5,
      fontFamily: FONT_FAMILY,
      fontSize: compact ? 9 : 10,
      fontWeight: 700,
      color,
      backgroundColor: "rgba(255,255,255,0.95)",
      borderColor,
      borderWidth: 1,
      borderRadius: 4,
      padding: [2, 5],
      formatter: (p) => `${tag} ${fmtAssetPrice(p.value, dec)}`,
    });

    // Space out CALL/PUT markers so badges never collide on narrow mobile screens
    const rawMarkers = c.markers || [];
    const minMarkerGap = compact ? 14 : 6;
    const maxMarkerCount = compact ? 4 : 8;
    const spacedMarkers = [];
    for (let i = 0; i < rawMarkers.length; i += 1) {
      const m = rawMarkers[i];
      if (
        !spacedMarkers.length ||
        Math.abs(m.x_idx - spacedMarkers[spacedMarkers.length - 1].x_idx) >= minMarkerGap
      ) {
        spacedMarkers.push(m);
      }
    }
    const finalMarkers = spacedMarkers.slice(-maxMarkerCount);

    const markPoints = finalMarkers.map((m) => ({
      name: m.direction,
      coord: [m.x_idx, m.price],
      value: m.direction,
      symbol: "triangle",
      symbolRotate: m.direction === "CALL" ? 0 : 180,
      symbolSize: compact ? 9 : 11,
      itemStyle: {
        color: m.direction === "CALL" ? COLORS.pos : COLORS.neg,
        borderColor: "#FFFFFF",
        borderWidth: 1.2,
      },
      label: {
        show: true,
        position: m.direction === "CALL" ? "bottom" : "top",
        distance: 5,
        fontFamily: FONT_FAMILY,
        fontSize: compact ? 8.5 : 9.5,
        fontWeight: 700,
        color: m.direction === "CALL" ? COLORS.pos : COLORS.neg,
        backgroundColor: "rgba(255,255,255,0.94)",
        borderColor: m.direction === "CALL" ? "#A7F3D0" : "#FECACA",
        borderWidth: 1,
        borderRadius: 3,
        padding: [1, 4],
        formatter: m.direction,
      },
    }));

    ch.setOption(
      {
        textStyle: { fontFamily: FONT_FAMILY, color: COLORS.text },
        tooltip: {
          trigger: "axis",
          textStyle: { fontFamily: FONT_FAMILY, fontSize: 12 },
        },
        legend: {
          top: 0,
          left: compact ? "center" : 0,
          itemWidth: compact ? 10 : 14,
          itemHeight: compact ? 8 : 10,
          itemGap: compact ? 8 : 12,
          textStyle: { fontFamily: FONT_FAMILY, fontSize: compact ? 9.5 : 11, color: COLORS.slate },
        },
        grid: {
          left: compact ? 62 : 76,
          right: compact ? 94 : 128,
          top: compact ? 62 : 40,
          bottom: 42,
        },
        xAxis: {
          type: "category",
          name: state.lang === "th" ? "เวลา (ICT)" : "Time (ICT)",
          nameLocation: "middle",
          nameGap: 25,
          nameTextStyle: axisNameStyle,
          data: c.times,
          boundaryGap: false,
          axisLine: { lineStyle: { color: COLORS.border } },
          axisLabel: { fontFamily: FONT_FAMILY, fontSize: compact ? 9.5 : 10.5, color: COLORS.muted },
        },
        yAxis: {
          type: "value",
          name: state.lang === "th" ? "ราคา" : "Price",
          nameLocation: "middle",
          nameGap: compact ? 48 : 60,
          nameTextStyle: axisNameStyle,
          min: bounds.min,
          max: bounds.max,
          interval: bounds.interval,
          axisLabel: {
            fontFamily: FONT_FAMILY,
            fontSize: compact ? 9.5 : 10.5,
            color: COLORS.muted,
            formatter: (v) => fmtAssetPrice(v, dec >= 4 ? dec : 0),
          },
          splitLine: { lineStyle: { color: COLORS.gridLine } },
        },
        series: [
          {
            name: state.lang === "th" ? "ราคาปิด" : "Close Price",
            type: "line",
            showSymbol: false,
            lineStyle: { width: 2.3, color: COLORS.text },
            itemStyle: { color: COLORS.text },
            endLabel: mkEndLabel("Px", COLORS.text, "#D6D3D1"),
            labelLayout: { moveOverlap: "shiftY" },
            markPoint: { data: markPoints },
            data: c.closes,
          },
          {
            name: "EMA 20",
            type: "line",
            showSymbol: false,
            lineStyle: { width: 1.8, color: COLORS.accent },
            itemStyle: { color: COLORS.accent },
            endLabel: mkEndLabel("E20", COLORS.accent, COLORS.accentBorder),
            labelLayout: { moveOverlap: "shiftY" },
            data: c.ema20,
          },
          {
            name: "EMA 50",
            type: "line",
            showSymbol: false,
            lineStyle: { width: 1.6, type: "dashed", color: COLORS.blueRef },
            itemStyle: { color: COLORS.blueRef },
            endLabel: mkEndLabel("E50", COLORS.blueRef, "#BFDBFE"),
            labelLayout: { moveOverlap: "shiftY" },
            data: c.ema50,
          },
          {
            name: "BB Upper",
            type: "line",
            showSymbol: false,
            lineStyle: { width: 1.1, type: "dotted", color: "#A8A29E" },
            itemStyle: { color: "#A8A29E" },
            data: c.bb_upper,
          },
          {
            name: "BB Lower",
            type: "line",
            showSymbol: false,
            lineStyle: { width: 1.1, type: "dotted", color: "#A8A29E" },
            itemStyle: { color: "#A8A29E" },
            data: c.bb_lower,
          },
        ],
      },
      true
    );
  }

  // Chart 2: Daily SL/TP Progress Gauge (clean ticks, zero needle-text overlap)
  function renderDailyGaugeChart(data) {
    const ch = getOrInitChart("chartDailyGauge");
    if (!ch) return;
    const compact = isCompactViewport();
    const cfg = data.config || {};
    const met = data.metrics || {};
    const sl = Math.max(5, Number(cfg.daily_sl_usd || 30));
    const tp = Math.max(5, Number(cfg.daily_tp_usd || 50));
    const pnl = Number(met.daily_pnl_usd || 0);
    const clamped = Math.max(-sl, Math.min(tp, pnl));
    const zeroFrac = sl / (sl + tp);
    const valColor = pnl > 0 ? COLORS.pos : pnl < 0 ? COLORS.neg : COLORS.text;

    ch.setOption(
      {
        textStyle: { fontFamily: FONT_FAMILY, color: COLORS.text },
        series: [
          {
            type: "gauge",
            startAngle: 195,
            endAngle: -15,
            min: -sl,
            max: tp,
            splitNumber: 4,
            center: ["50%", "58%"],
            radius: compact ? "86%" : "92%",
            axisLine: {
              lineStyle: {
                width: compact ? 14 : 16,
                color: [
                  [Math.max(0.08, zeroFrac * 0.55), COLORS.neg],
                  [zeroFrac, "#F59E0B"],
                  [Math.min(0.95, zeroFrac + (1 - zeroFrac) * 0.55), COLORS.accentSoft],
                  [1, COLORS.pos],
                ],
              },
            },
            pointer: {
              width: 5,
              length: "46%",
              offsetCenter: [0, "-6%"],
              itemStyle: { color: COLORS.text },
            },
            anchor: {
              show: true,
              showAbove: true,
              size: 10,
              itemStyle: { borderWidth: 2.5, borderColor: COLORS.text, color: "#FFFFFF" },
            },
            axisTick: {
              splitNumber: 5,
              distance: compact ? -14 : -16,
              length: 6,
              lineStyle: { color: "#FFFFFF", width: 1 },
            },
            splitLine: {
              distance: compact ? -14 : -16,
              length: compact ? 14 : 16,
              lineStyle: { color: "#FFFFFF", width: 2.5 },
            },
            axisLabel: {
              color: COLORS.slate,
              distance: compact ? 18 : 22,
              fontSize: compact ? 10 : 11,
              fontWeight: 600,
              fontFamily: FONT_FAMILY,
              formatter: (v) => `${v > 0 ? "+" : v < 0 ? "-" : ""}$${Math.abs(Math.round(v))}`,
            },
            detail: {
              valueAnimation: true,
              formatter: () => fmtSignedUsd(pnl, 2),
              color: valColor,
              fontFamily: FONT_FAMILY,
              fontSize: compact ? 20 : 24,
              fontWeight: 800,
              offsetCenter: [0, "34%"],
            },
            title: {
              offsetCenter: [0, "62%"],
              fontSize: compact ? 10.5 : 11.5,
              fontWeight: 600,
              fontFamily: FONT_FAMILY,
              color: COLORS.slate,
            },
            data: [
              {
                value: clamped,
                name:
                  state.lang === "th"
                    ? `SL -$${sl} · TP +$${tp} (Daily PnL)`
                    : `SL -$${sl} · TP +$${tp} (Daily PnL)`,
              },
            ],
          },
        ],
      },
      true
    );
  }

  // ------------------------------------------------------------------
  // TAB 2: STRATEGY BACKTEST LAB (4 Data-Labeled ECharts)
  // ------------------------------------------------------------------
  async function runBacktest() {
    const btn = $("btRunBtn");
    if (btn) btn.disabled = true;
    try {
      const payload = {
        asset: $("btAsset").value || "BTCUSDT",
        interval: $("btInterval").value || "5m",
        candles_count: parseNumOrDefault($("btCandles").value, 750),
        strategy: $("btStrategy").value || "trend_pullback",
        expiry_min: $("btInterval").value === "1m" ? 1 : 5,
        starting_balance_usd: 1000.0,
        stake_usd: parseNumOrDefault($("btStake").value, 10),
        payout_pct: parseNumOrDefault($("btPayout").value, 85),
        min_payout_pct: 80.0,
        daily_tp_usd: parseNumOrDefault($("btDailyTp").value, 50),
        daily_sl_usd: parseNumOrDefault($("btDailySl").value, 30),
        max_consec_losses: parseNumOrDefault($("btMaxConsec").value, 3),
        cooldown_min: 5,
      };
      const data = await apiFetch("/api/backtest", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      state.backtestData = data;
      renderBacktest(data);
    } catch (err) {
      showToast(`Backtest Error: ${err.message}`);
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  function renderBacktest(data) {
    const meta = data.meta || {};
    const s = data.summary || {};

    $("btSourceTag").textContent = `${meta.data_source === "binance_live" ? "Binance Live" : "Offline Sim"} · ${meta.candles_count} × ${meta.interval}`;
    $("btDateRangeMeta").textContent = `${meta.asset_display} · ${meta.start_time_ict} → ${meta.end_time_ict}`;
    $("btTradesCountTag").textContent = `${s.trades || 0} ${state.lang === "th" ? "ไม้" : "trades"}`;

    const pnlEl = $("btNetPnl");
    pnlEl.textContent = fmtSignedUsd(s.net_pnl_usd);
    pnlEl.className = `kpi-value num ${pnlClass(s.net_pnl_usd)}`;
    $("btFinalEq").textContent = `ROI ${fmtPct(s.net_roi_pct, 2, true)} · Final ${fmtUsd(s.final_equity_usd)}`;

    const wrEl = $("btWinRate");
    wrEl.textContent = `${Number(s.win_rate_pct || 0).toFixed(1)}%`;
    wrEl.className = `kpi-value num ${s.win_rate_pct >= s.break_even_win_rate_pct ? "pos-text" : "neg-text"}`;
    $("btEdgeSub").textContent = `BE ${s.break_even_win_rate_pct}% · Edge ${fmtPct(s.edge_vs_break_even_pct, 2, true)}`;

    $("btMaxDd").textContent = `-${Number(s.max_drawdown_pct || 0).toFixed(2)}%`;
    $("btPfSub").textContent = `PF ${Number(s.profit_factor || 0).toFixed(2)} · No-SL DD -${Number(s.no_sl_max_drawdown_pct || 0).toFixed(2)}%`;

    $("btGuardHalts").textContent = `${s.guard_total_halts || 0}`;
    $("btMartStatus").textContent = s.martingale_blown_up
      ? state.lang === "th"
        ? `Martingale 2.2x พอร์ตแตก! (DD -${s.martingale_max_drawdown_pct}%)`
        : `Martingale 2.2x BLOWN UP! (DD -${s.martingale_max_drawdown_pct}%)`
      : `TP ${s.guard_tp_days}d · SL ${s.guard_sl_days}d · Consec ${s.guard_consec_days}d`;

    // Comparison table
    const cmp = data.strategy_comparison || [];
    $("btCompareBody").innerHTML = cmp
      .map((r) => {
        const badge = r.blown_up
          ? `<span class="pill pill-danger">BLOWN UP</span>`
          : r.is_selected
            ? `<span class="pill pill-orange">${escapeHtml(state.lang === "th" ? "เลือกอยู่" : "ACTIVE")}</span>`
            : r.net_pnl_usd >= 0
              ? `<span class="pill pill-safe">${escapeHtml(state.lang === "th" ? "รอดปลอดภัย" : "POSITIVE")}</span>`
              : `<span class="pill pill-neutral">${escapeHtml(state.lang === "th" ? "ควบคุม DD" : "CONTROLLED")}</span>`;
        return `
          <tr>
            <td><strong>${escapeHtml(state.lang === "th" ? r.name_th : r.name_en)}</strong></td>
            <td class="num-col">${escapeHtml(r.trades)}</td>
            <td class="num-col">${escapeHtml(r.wins)} / ${escapeHtml(r.losses)} / ${escapeHtml(r.ties)}</td>
            <td class="num-col ${r.win_rate_pct >= meta.break_even_win_rate_pct ? "pos-text" : "neg-text"}"><strong>${escapeHtml(Number(r.win_rate_pct).toFixed(1))}%</strong></td>
            <td class="num-col">${escapeHtml(fmtUsd(r.final_equity_usd))}</td>
            <td class="num-col ${pnlClass(r.net_pnl_usd)}"><strong>${escapeHtml(fmtSignedUsd(r.net_pnl_usd))}</strong></td>
            <td class="num-col ${pnlClass(r.net_roi_pct)}">${escapeHtml(fmtPct(r.net_roi_pct, 2, true))}</td>
            <td class="num-col neg-text">-${escapeHtml(Number(r.max_drawdown_pct).toFixed(2))}%</td>
            <td>${badge}</td>
          </tr>`;
      })
      .join("");

    renderBacktestCharts(data);
  }

  function renderBacktestCharts(data) {
    const compact = isCompactViewport();
    const eq = data.equity_curve || {};
    const cmp = data.strategy_comparison || [];
    const ob = data.outcome_breakdown || {};
    const hm = data.hourly_heatmap || {};
    const s = data.summary || {};
    const axisNameStyle = {
      fontFamily: FONT_FAMILY,
      fontSize: compact ? 10 : 11,
      fontWeight: 600,
      color: COLORS.slate,
    };

    // Chart 3: Cumulative Equity Curve (Auto-Guard vs No-SL vs Random 50/50 + Peak/Min markPoints + bordered endLabels)
    const cEq = getOrInitChart("chartBtEquity");
    if (cEq && eq.timestamps && eq.timestamps.length) {
      const allEq = [
        ...(eq.auto_guard || []),
        ...(eq.no_sl || []),
        ...(eq.random_50_50 || []),
      ].filter((v) => Number.isFinite(Number(v)));
      const minEq = allEq.length ? Math.min(...allEq) : 850;
      const maxEq = allEq.length ? Math.max(...allEq) : 1150;
      const span = Math.max(40, maxEq - minEq);
      const yMin = Math.max(0, Math.floor((minEq - span * 0.16) / 10) * 10);
      const yMax = Math.ceil((maxEq + span * 0.18) / 10) * 10;

      const mkEnd = (tag, roiPct, color, borderColor) => ({
        show: true,
        distance: 5,
        fontFamily: FONT_FAMILY,
        fontSize: compact ? 9 : 10.5,
        fontWeight: 700,
        color,
        backgroundColor: "rgba(255,255,255,0.95)",
        borderColor,
        borderWidth: 1,
        borderRadius: 4,
        padding: compact ? [2, 4] : [2, 6],
        formatter: (p) => `${tag} $${Math.round(Number(p.value)).toLocaleString("en-US")} (${fmtPct(roiPct, 1, true)})`,
      });

      cEq.setOption(
        {
          textStyle: { fontFamily: FONT_FAMILY, color: COLORS.text },
          tooltip: {
            trigger: "axis",
            textStyle: { fontFamily: FONT_FAMILY, fontSize: 12 },
            valueFormatter: (v) => fmtUsd(v, 2),
          },
          legend: {
            top: 0,
            right: compact ? undefined : 8,
            left: compact ? "center" : undefined,
            textStyle: { fontFamily: FONT_FAMILY, fontSize: compact ? 10 : 11.5, color: COLORS.slate },
          },
          grid: {
            left: compact ? 56 : 74,
            right: compact ? 112 : 190,
            top: compact ? 50 : 38,
            bottom: 44,
          },
          xAxis: {
            type: "category",
            name: state.lang === "th" ? "เวลา (ICT)" : "Timestamp (ICT)",
            nameLocation: "middle",
            nameGap: 26,
            nameTextStyle: axisNameStyle,
            data: eq.timestamps,
            boundaryGap: false,
            axisLine: { lineStyle: { color: COLORS.border } },
            axisLabel: { fontFamily: FONT_FAMILY, fontSize: compact ? 9.5 : 10.5, color: COLORS.muted },
          },
          yAxis: {
            type: "value",
            name: state.lang === "th" ? "มูลค่าพอร์ต ($)" : "Equity ($)",
            nameLocation: "middle",
            nameGap: compact ? 42 : 56,
            nameTextStyle: axisNameStyle,
            min: yMin,
            max: yMax,
            axisLabel: {
              fontFamily: FONT_FAMILY,
              fontSize: compact ? 9.5 : 10.5,
              color: COLORS.muted,
              formatter: (v) => `$${Math.round(v)}`,
            },
            splitLine: { lineStyle: { color: COLORS.gridLine } },
          },
          series: [
            {
              name: "Auto-Guard",
              type: "line",
              showSymbol: false,
              lineStyle: { width: 2.5, color: COLORS.accent },
              itemStyle: { color: COLORS.accent },
              endLabel: mkEnd("Guard", s.net_roi_pct, COLORS.accent, COLORS.accentBorder),
              labelLayout: { moveOverlap: "shiftY" },
              markPoint: {
                symbol: "circle",
                symbolSize: 8,
                data: [
                  {
                    type: "max",
                    name: "Peak",
                    itemStyle: { color: COLORS.pos, borderColor: "#FFFFFF", borderWidth: 1.5 },
                    label: {
                      show: true,
                      position: "top",
                      distance: 5,
                      fontFamily: FONT_FAMILY,
                      fontSize: compact ? 9 : 10,
                      fontWeight: 700,
                      color: COLORS.pos,
                      backgroundColor: "rgba(255,255,255,0.93)",
                      borderColor: "#A7F3D0",
                      borderWidth: 1,
                      borderRadius: 4,
                      padding: [2, 5],
                      formatter: (p) => `Peak $${Math.round(Number(p.value))}`,
                    },
                  },
                  {
                    type: "min",
                    name: "Min",
                    itemStyle: { color: COLORS.neg, borderColor: "#FFFFFF", borderWidth: 1.5 },
                    label: {
                      show: true,
                      position: "bottom",
                      distance: 5,
                      fontFamily: FONT_FAMILY,
                      fontSize: compact ? 9 : 10,
                      fontWeight: 700,
                      color: COLORS.neg,
                      backgroundColor: "rgba(255,255,255,0.93)",
                      borderColor: "#FECACA",
                      borderWidth: 1,
                      borderRadius: 4,
                      padding: [2, 5],
                      formatter: (p) => `Min $${Math.round(Number(p.value))}`,
                    },
                  },
                ],
              },
              data: eq.auto_guard,
            },
            {
              name: "No-SL",
              type: "line",
              showSymbol: false,
              lineStyle: { width: 1.9, color: COLORS.blueRef },
              itemStyle: { color: COLORS.blueRef },
              endLabel: mkEnd("No-SL", s.no_sl_net_roi_pct, COLORS.blueRef, "#BFDBFE"),
              labelLayout: { moveOverlap: "shiftY" },
              data: eq.no_sl,
            },
            {
              name: "Random 50/50",
              type: "line",
              showSymbol: false,
              lineStyle: { width: 1.7, type: "dashed", color: "#78716C" },
              itemStyle: { color: "#78716C" },
              endLabel: mkEnd("50/50", s.random_net_roi_pct, COLORS.neg, "#FECACA"),
              labelLayout: { moveOverlap: "shiftY" },
              data: eq.random_50_50,
            },
          ],
        },
        true
      );
    }

    // Chart 4: Strategy Win-Rate & Net ROI Grouped Bar (direct % labels, moveOverlap: 'shiftY', clean round Y-axis ticks)
    const cBar = getOrInitChart("chartBtStrategyBar");
    if (cBar && cmp.length) {
      const vals = cmp.flatMap((r) => [Number(r.win_rate_pct || 0), Number(r.net_roi_pct || 0)]);
      const rawMax = Math.max(65, ...vals);
      const rawMin = Math.min(-10, ...vals);
      const yStep = rawMax - rawMin > 100 ? 50 : 25;
      const yMax = Math.ceil((rawMax + 18) / yStep) * yStep;
      const yMin = Math.floor((rawMin - 18) / yStep) * yStep;

      cBar.setOption(
        {
          textStyle: { fontFamily: FONT_FAMILY, color: COLORS.text },
          tooltip: {
            trigger: "axis",
            axisPointer: { type: "shadow" },
            textStyle: { fontFamily: FONT_FAMILY, fontSize: 12 },
            valueFormatter: (v) => `${Number(v).toFixed(1)}%`,
          },
          legend: {
            top: 0,
            right: 4,
            textStyle: { fontFamily: FONT_FAMILY, fontSize: compact ? 10 : 11, color: COLORS.slate },
          },
          grid: {
            left: compact ? 52 : 60,
            right: 14,
            top: 38,
            bottom: compact ? 70 : 48,
          },
          xAxis: {
            type: "category",
            name: state.lang === "th" ? "กลยุทธ์ที่ทดสอบ" : "Tested Strategy",
            nameLocation: "middle",
            nameGap: compact ? 50 : 30,
            nameTextStyle: axisNameStyle,
            data: cmp.map((r) => (state.lang === "th" ? r.name_th : r.name_en)),
            axisLine: { lineStyle: { color: COLORS.border } },
            axisLabel: {
              fontFamily: FONT_FAMILY,
              fontSize: compact ? 9 : 11,
              color: COLORS.slate,
              interval: 0,
              rotate: compact ? 18 : 0,
            },
          },
          yAxis: {
            type: "value",
            name: state.lang === "th" ? "ร้อยละ (%)" : "Percentage (%)",
            nameLocation: "middle",
            nameGap: compact ? 38 : 46,
            nameTextStyle: axisNameStyle,
            min: yMin,
            max: yMax,
            interval: yStep,
            axisLabel: {
              fontFamily: FONT_FAMILY,
              fontSize: compact ? 9.5 : 11,
              color: COLORS.muted,
              formatter: "{value}%",
            },
            splitLine: { lineStyle: { color: COLORS.gridLine } },
          },
          series: [
            {
              name: "Win Rate %",
              type: "bar",
              barMaxWidth: compact ? 18 : 24,
              barGap: "20%",
              itemStyle: { color: COLORS.accent, borderRadius: [3, 3, 0, 0] },
              label: {
                show: true,
                position: "top",
                distance: 4,
                fontFamily: FONT_FAMILY,
                fontSize: compact ? 9 : 10,
                fontWeight: 700,
                color: COLORS.accent,
                formatter: (p) => `${Number(p.value).toFixed(1)}%`,
              },
              labelLayout: { moveOverlap: "shiftY" },
              data: cmp.map((r) => Number(r.win_rate_pct || 0)),
            },
            {
              name: "Net ROI %",
              type: "bar",
              barMaxWidth: compact ? 18 : 24,
              itemStyle: { color: COLORS.pos },
              label: {
                show: true,
                distance: 4,
                fontFamily: FONT_FAMILY,
                fontSize: compact ? 9 : 10,
                fontWeight: 700,
                formatter: (p) => `${Number(p.value) >= 0 ? "+" : ""}${Number(p.value).toFixed(1)}%`,
              },
              labelLayout: { moveOverlap: "shiftY" },
              data: cmp.map((r) => {
                const v = Number(r.net_roi_pct || 0);
                return {
                  value: v,
                  label: {
                    position: v >= 0 ? "top" : "bottom",
                    color: v >= 0 ? COLORS.pos : COLORS.neg,
                  },
                  itemStyle: {
                    color: v >= 0 ? COLORS.pos : COLORS.neg,
                    borderRadius: v >= 0 ? [3, 3, 0, 0] : [0, 0, 3, 3],
                  },
                };
              }),
            },
          ],
        },
        true
      );
    }

    // Chart 5: Win / Loss / Tie Outcome Donut (outside leader-line labels + bold center Win Rate vs BE)
    const cDonut = getOrInitChart("chartBtDonut");
    if (cDonut) {
      const unit = state.lang === "th" ? " ไม้" : "";
      const wrVal = Number(ob.win_rate_pct || 0);
      const beVal = Number(ob.break_even_win_rate_pct || 54.05);
      cDonut.setOption(
        {
          textStyle: { fontFamily: FONT_FAMILY, color: COLORS.text },
          title: {
            text: `${wrVal.toFixed(1)}%`,
            subtext: `vs BE ${beVal.toFixed(1)}%`,
            left: "center",
            top: compact ? "38%" : "39%",
            itemGap: 2,
            textStyle: {
              fontFamily: FONT_FAMILY,
              fontSize: compact ? 16 : 22,
              fontWeight: 800,
              color: wrVal >= beVal ? COLORS.pos : COLORS.neg,
            },
            subtextStyle: {
              fontFamily: FONT_FAMILY,
              fontSize: compact ? 9.5 : 11,
              fontWeight: 600,
              color: COLORS.slate,
            },
          },
          tooltip: {
            trigger: "item",
            textStyle: { fontFamily: FONT_FAMILY, fontSize: 12 },
            formatter: (p) => `${escapeHtml(p.name)}: <strong>${p.value}${unit}</strong> (${Number(p.percent).toFixed(1)}%)`,
          },
          legend: {
            bottom: 2,
            left: "center",
            itemWidth: 10,
            itemHeight: 10,
            textStyle: { fontFamily: FONT_FAMILY, fontSize: compact ? 10.5 : 11.5, color: COLORS.slate },
          },
          series: [
            {
              name: "Outcome",
              type: "pie",
              radius: compact ? ["34%", "50%"] : ["46%", "65%"],
              center: ["50%", "46%"],
              avoidLabelOverlap: true,
              minShowLabelAngle: 0,
              itemStyle: { borderColor: "#FFFFFF", borderWidth: 2, borderRadius: 4 },
              label: {
                show: true,
                position: "outside",
                bleedMargin: compact ? 2 : 6,
                fontFamily: FONT_FAMILY,
                fontSize: compact ? 9.5 : 11,
                fontWeight: 600,
                lineHeight: compact ? 12.5 : 15,
                color: COLORS.text,
                formatter: (p) =>
                  compact
                    ? `${p.name}\n${p.value}${unit}\n(${Number(p.percent).toFixed(0)}%)`
                    : `${p.name}\n${p.value}${unit} (${Number(p.percent).toFixed(1)}%)`,
              },
              labelLine: {
                show: true,
                length: compact ? 6 : 12,
                length2: compact ? 5 : 12,
                smooth: 0.15,
                lineStyle: { color: "#A8A29E" },
              },
              labelLayout: { moveOverlap: "shiftY" },
              data: [
                {
                  value: ob.wins || 0,
                  name: "WIN",
                  itemStyle: { color: COLORS.pos },
                },
                {
                  value: ob.losses || 0,
                  name: "LOSS",
                  itemStyle: { color: COLORS.neg },
                },
                ...(ob.ties > 0
                  ? [{ value: ob.ties, name: "TIE", itemStyle: { color: "#A8A29E" } }]
                  : []),
              ],
            },
          ],
        },
        true
      );
    }

    // Chart 6: Hourly Win-Rate Heatmap (UTC+7 · all 24 hours: seriesIndex 0 active via visualMap, seriesIndex 1 neutral empty tiles)
    const cHm = getOrInitChart("chartBtHeatmap");
    if (cHm && hm.cells) {
      const activeCells = [];
      const emptyCells = [];
      hm.cells.forEach((cell) => {
        const hasData = cell.win_rate_pct !== null && cell.trades > 0;
        if (hasData) {
          const val = Number(cell.win_rate_pct);
          // Only switch to white ink on genuinely deep emerald (>=86%) or deep crimson (<=20%) cells
          const darkBg = val >= 86 || val <= 20;
          activeCells.push({
            value: [cell.col_idx, cell.row_idx, val],
            hourLabel: cell.hour_label,
            trades: cell.trades,
            wins: cell.wins,
            isEmpty: false,
            label: {
              color: darkBg ? "#FFFFFF" : "#1C1917",
              fontWeight: darkBg ? 700 : 600,
            },
          });
        } else {
          emptyCells.push({
            value: [cell.col_idx, cell.row_idx, 0],
            hourLabel: cell.hour_label,
            trades: 0,
            wins: 0,
            isEmpty: true,
          });
        }
      });

      cHm.setOption(
        {
          textStyle: { fontFamily: FONT_FAMILY, color: COLORS.text },
          tooltip: {
            position: "top",
            textStyle: { fontFamily: FONT_FAMILY, fontSize: 12 },
            formatter: (p) => {
              const d = p.data || {};
              if (d.isEmpty) {
                const emptyTxt = state.lang === "th" ? "ไม่มีสัญญาณ" : "No trades";
                return `<strong>${escapeHtml(d.hourLabel || "")} ICT (UTC+7)</strong><br/>Win Rate: ${escapeHtml(emptyTxt)}<br/>Trades: 0`;
              }
              const rawV = d.value ? Number(d.value[2]) : 0;
              return `<strong>${escapeHtml(d.hourLabel || "")} ICT (UTC+7)</strong><br/>Win Rate: ${escapeHtml(rawV.toFixed(1))}%<br/>Trades: ${escapeHtml(d.wins || 0)}W / ${escapeHtml(d.trades || 0)} total`;
            },
          },
          grid: {
            left: compact ? 92 : 102,
            right: 16,
            top: 14,
            bottom: 72,
          },
          xAxis: {
            type: "category",
            name: state.lang === "th" ? "ชั่วโมงภายในช่วงเวลา (UTC+7)" : "Hour Offset in Block (UTC+7)",
            nameLocation: "middle",
            nameGap: 25,
            nameTextStyle: axisNameStyle,
            data: hm.cols || [],
            splitArea: { show: false },
            axisLabel: { fontFamily: FONT_FAMILY, fontSize: compact ? 9.5 : 11, color: COLORS.slate },
          },
          yAxis: {
            type: "category",
            name: state.lang === "th" ? "ช่วงเวลาไทย" : "ICT Session",
            nameLocation: "middle",
            nameGap: compact ? 76 : 82,
            nameTextStyle: axisNameStyle,
            data: hm.rows || [],
            splitArea: { show: false },
            axisLabel: { fontFamily: FONT_FAMILY, fontSize: compact ? 9 : 11, color: COLORS.slate },
          },
          visualMap: {
            seriesIndex: 0,
            min: 0,
            max: 100,
            calculable: false,
            orient: "horizontal",
            left: "center",
            bottom: 2,
            itemWidth: 12,
            itemHeight: compact ? 110 : 160,
            text: ["100% Win", "0% Win"],
            textGap: 8,
            textStyle: { fontFamily: FONT_FAMILY, fontSize: 10.5, fontWeight: 600, color: COLORS.slate },
            inRange: {
              color: ["#B91C1C", "#FCA5A5", "#FEF3C7", "#A7F3D0", "#047857"],
            },
          },
          series: [
            {
              name: "Hourly Win Rate",
              type: "heatmap",
              data: activeCells,
              label: {
                show: true,
                fontFamily: FONT_FAMILY,
                fontSize: compact ? 9 : 10.5,
                lineHeight: compact ? 11.5 : 14,
                formatter: (p) => {
                  const d = p.data || {};
                  const v = d.value ? Number(d.value[2]) : 0;
                  return `${d.hourLabel}\n${v.toFixed(0)}%`;
                },
              },
              itemStyle: { borderColor: "#FFFFFF", borderWidth: 2, borderRadius: 4 },
            },
            {
              name: "No Signals",
              type: "heatmap",
              data: emptyCells,
              itemStyle: {
                color: "#F5F5F4",
                borderColor: "#FFFFFF",
                borderWidth: 2,
                borderRadius: 4,
              },
              label: {
                show: true,
                fontFamily: FONT_FAMILY,
                fontSize: compact ? 9 : 10.5,
                lineHeight: compact ? 11.5 : 14,
                color: "#78716C",
                fontWeight: 500,
                formatter: (p) => `${(p.data && p.data.hourLabel) || ""}\n—`,
              },
            },
          ],
        },
        true
      );
    }
  }

  // ------------------------------------------------------------------
  // TAB 3: BREAK-EVEN & MARTINGALE MATH LAB (2 Data-Labeled ECharts)
  // ------------------------------------------------------------------
  async function runMathLab() {
    const btn = $("mathCalcBtn");
    if (btn) btn.disabled = true;
    try {
      const payload = {
        payout_pct: parseNumOrDefault($("mathPayout").value, 85),
        assumed_win_rate_pct: parseNumOrDefault($("mathWinRate").value, 57),
        capital_usd: parseNumOrDefault($("mathCapital").value, 1000),
        base_stake_usd: parseNumOrDefault($("mathStake").value, 10),
        martingale_multiplier: parseNumOrDefault($("mathMult").value, 2.2),
        losing_streak: parseNumOrDefault($("mathStreak").value, 6),
        trades_horizon: 100,
      };
      const data = await apiFetch("/api/math-lab", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      state.mathData = data;
      renderMathLab(data);
    } catch (err) {
      showToast(`Math Lab Error: ${err.message}`);
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  function renderMathLab(data) {
    const inp = data.inputs || {};
    const s = data.summary || {};

    $("mathPayoutVal").textContent = String(Math.round(inp.payout_pct || 85));
    $("mathVerdictText").textContent = state.lang === "th" ? s.verdict_th : s.verdict_en;

    $("mathBeWr").textContent = `${Number(s.break_even_win_rate_pct).toFixed(2)}%`;
    $("mathRandomEv").textContent =
      state.lang === "th"
        ? `สุ่ม 50/50 ขาดทุน ${fmtPct(s.random_50_ev_pct, 2, true)} ต่อไม้`
        : `50/50 coin flip EV: ${fmtPct(s.random_50_ev_pct, 2, true)} / trade`;

    const evEl = $("mathEvTrade");
    evEl.textContent = fmtSignedUsd(s.ev_per_trade_usd, 2);
    evEl.className = `kpi-value num ${pnlClass(s.ev_per_trade_usd)}`;
    $("mathEv100").textContent = `100 ${state.lang === "th" ? "ไม้คาดการณ์" : "trades EV"}: ${fmtSignedUsd(s.ev_over_horizon_usd, 2)}`;

    $("mathBlowupStep").textContent =
      s.martingale_blowup_step !== null
        ? state.lang === "th"
          ? `ไม้ที่ ${s.martingale_blowup_step}`
          : `Step #${s.martingale_blowup_step}`
        : "> 10";
    $("mathBlowupProb").textContent =
      state.lang === "th"
        ? `โอกาสเกิดใน 100 ไม้: ${s.martingale_blowup_prob_pct}%`
        : `Prob in 100 trades: ${s.martingale_blowup_prob_pct}%`;

    $("mathFlatSurvive").textContent = `-${fmtUsd(s.selected_streak_flat_loss_usd, 0)}`;
    $("mathFlatDd").textContent =
      state.lang === "th"
        ? `พอร์ตลดแค่ -${s.selected_streak_flat_dd_pct}% (รอด 100%)`
        : `Only -${s.selected_streak_flat_dd_pct}% drawdown (survives)`;

    $("mathRecoveryTag").textContent = `Recovery Mult ${s.true_recovery_multiplier}x`;
    $("mathCapLineTag").textContent = `Capital ${fmtUsd(inp.capital_usd, 0)}`;

    // Table
    $("mathTableBody").innerHTML = (data.escalation_steps || [])
      .map((row) => {
        const badge = row.blown_up
          ? `<span class="pill pill-danger">BLOWN UP</span>`
          : row.martingale_drawdown_pct >= 50
            ? `<span class="pill pill-warn">${escapeHtml(state.lang === "th" ? "อันตรายมาก" : "CRITICAL")}</span>`
            : `<span class="pill pill-safe">${escapeHtml(state.lang === "th" ? "ยังรับไหว" : "SURVIVES")}</span>`;
        return `
          <tr>
            <td class="num"><strong>#${escapeHtml(row.step)}</strong></td>
            <td class="num-col">${escapeHtml(fmtUsd(row.flat_stake_usd))}</td>
            <td class="num-col pos-text">${escapeHtml(fmtUsd(row.flat_cumulative_loss_usd))}</td>
            <td class="num-col">${escapeHtml(row.flat_drawdown_pct)}%</td>
            <td class="num-col neg-text"><strong>${escapeHtml(fmtUsd(row.martingale_stake_usd))}</strong></td>
            <td class="num-col neg-text"><strong>${escapeHtml(fmtUsd(row.martingale_cumulative_loss_usd))}</strong></td>
            <td class="num-col">${escapeHtml(row.streak_prob_pct)}%</td>
            <td>${badge}</td>
          </tr>`;
      })
      .join("");

    renderMathCharts(data);
  }

  function renderMathCharts(data) {
    const compact = isCompactViewport();
    const inp = data.inputs || {};
    const s = data.summary || {};
    const curve = data.break_even_curve || [];
    const steps = (data.escalation_steps || []).slice(0, 8);
    const axisNameStyle = {
      fontFamily: FONT_FAMILY,
      fontSize: compact ? 10 : 11,
      fontWeight: 600,
      color: COLORS.slate,
    };

    // Chart 7: Payout % vs Break-Even Win Rate Curve (direct % point labels + current payout markPoint + 50% markLine)
    const cBe = getOrInitChart("chartMathBreakEven");
    if (cBe && curve.length) {
      cBe.setOption(
        {
          textStyle: { fontFamily: FONT_FAMILY, color: COLORS.text },
          tooltip: {
            trigger: "axis",
            textStyle: { fontFamily: FONT_FAMILY, fontSize: 12 },
            formatter: (params) => {
              const p = params[0];
              if (!p) return "";
              return `Payout <strong>${p.name}</strong><br/>Break-Even Win Rate: <strong>${Number(p.value).toFixed(2)}%</strong>`;
            },
          },
          grid: {
            left: compact ? 52 : 64,
            right: 22,
            top: 34,
            bottom: 44,
          },
          xAxis: {
            type: "category",
            name: state.lang === "th" ? "อัตราจ่าย Broker Payout (%)" : "Broker Payout (%)",
            nameLocation: "middle",
            nameGap: 26,
            nameTextStyle: axisNameStyle,
            data: curve.map((c) => `${c.payout_pct}%`),
            axisLine: { lineStyle: { color: COLORS.border } },
            axisLabel: { fontFamily: FONT_FAMILY, fontSize: compact ? 10 : 11.5, color: COLORS.slate },
          },
          yAxis: {
            type: "value",
            name: state.lang === "th" ? "Win Rate จุดคุ้มทุน (%)" : "Break-Even Win Rate (%)",
            nameLocation: "middle",
            nameGap: compact ? 38 : 48,
            nameTextStyle: axisNameStyle,
            min: 48,
            max: 64,
            interval: 2,
            axisLabel: {
              fontFamily: FONT_FAMILY,
              fontSize: compact ? 10 : 11,
              color: COLORS.muted,
              formatter: "{value}%",
            },
            splitLine: { lineStyle: { color: COLORS.gridLine } },
          },
          series: [
            {
              name: "Break-Even WR %",
              type: "line",
              smooth: 0.25,
              symbol: "circle",
              symbolSize: 8,
              lineStyle: { width: 2.6, color: COLORS.accent },
              itemStyle: { color: COLORS.accent, borderColor: "#FFFFFF", borderWidth: 1.5 },
              areaStyle: { color: "rgba(234, 88, 12, 0.10)" },
              label: {
                show: true,
                position: "top",
                distance: 6,
                fontFamily: FONT_FAMILY,
                fontSize: compact ? 9.5 : 10.5,
                fontWeight: 700,
                color: COLORS.text,
                formatter: (p) => `${Number(p.value).toFixed(1)}%`,
              },
              labelLayout: { moveOverlap: "shiftY" },
              markLine: {
                silent: true,
                symbol: "none",
                lineStyle: { color: COLORS.neg, type: "dashed", width: 1.5 },
                label: {
                  show: true,
                  position: "insideStartTop",
                  distance: [6, 5],
                  fontFamily: FONT_FAMILY,
                  fontSize: 10,
                  fontWeight: 600,
                  color: COLORS.neg,
                  backgroundColor: "rgba(255,255,255,0.94)",
                  borderColor: "#FECACA",
                  borderWidth: 1,
                  borderRadius: 4,
                  padding: [2, 5],
                  formatter: "50% Random Coin-Flip",
                },
                data: [{ yAxis: 50 }],
              },
              data: curve.map((c) => Number(c.break_even_wr_pct)),
            },
          ],
        },
        true
      );
    }

    // Chart 8: Flat Stake vs Martingale Blowup Comparison Bar Chart (direct $ labels + non-overlapping Blowup markLine)
    const cMart = getOrInitChart("chartMathMartingale");
    if (cMart && steps.length) {
      const cap = Number(inp.capital_usd || 1000);
      const maxBar = Math.max(
        cap * 1.2,
        ...steps.map((r) => Math.min(cap * 3.5, Number(r.martingale_cumulative_loss_usd || 0)))
      );
      const yStepM = maxBar > 2500 ? 1000 : maxBar > 1000 ? 500 : 250;
      const yMax = Math.ceil((maxBar * 1.08) / yStepM) * yStepM;

      cMart.setOption(
        {
          textStyle: { fontFamily: FONT_FAMILY, color: COLORS.text },
          tooltip: {
            trigger: "axis",
            axisPointer: { type: "shadow" },
            textStyle: { fontFamily: FONT_FAMILY, fontSize: 12 },
            valueFormatter: (v) => fmtUsd(v, 2),
          },
          legend: {
            top: 0,
            right: 4,
            textStyle: { fontFamily: FONT_FAMILY, fontSize: compact ? 10 : 11, color: COLORS.slate },
          },
          grid: {
            left: compact ? 56 : 68,
            right: 16,
            top: 38,
            bottom: 44,
          },
          xAxis: {
            type: "category",
            name: state.lang === "th" ? "จำนวนไม้ที่แพ้ติดต่อกัน" : "Consecutive Losing Streak",
            nameLocation: "middle",
            nameGap: 26,
            nameTextStyle: axisNameStyle,
            data: steps.map((r) => `#${r.step}`),
            axisLine: { lineStyle: { color: COLORS.border } },
            axisLabel: { fontFamily: FONT_FAMILY, fontSize: compact ? 10 : 11, color: COLORS.slate },
          },
          yAxis: {
            type: "value",
            name: state.lang === "th" ? "ทุนสะสมที่เสี่ยง ($)" : "Cumulative Risk ($)",
            nameLocation: "middle",
            nameGap: compact ? 44 : 54,
            nameTextStyle: axisNameStyle,
            min: 0,
            max: yMax,
            interval: yStepM,
            axisLabel: {
              fontFamily: FONT_FAMILY,
              fontSize: compact ? 9.5 : 10.5,
              color: COLORS.muted,
              formatter: (v) => `$${Math.round(v).toLocaleString("en-US")}`,
            },
            splitLine: { lineStyle: { color: COLORS.gridLine } },
          },
          series: [
            {
              name: "Flat Stake",
              type: "bar",
              barMaxWidth: compact ? 11 : 18,
              barGap: compact ? "24%" : "18%",
              itemStyle: { color: COLORS.pos, borderRadius: [3, 3, 0, 0] },
              label: {
                show: true,
                position: "top",
                distance: compact ? 2 : 3,
                offset: compact ? [-2, 0] : [0, 0],
                fontFamily: FONT_FAMILY,
                fontSize: compact ? 8 : 9.5,
                fontWeight: 600,
                color: COLORS.pos,
                formatter: (p) => `$${Math.round(Number(p.value))}`,
              },
              labelLayout: { hideOverlap: true },
              data: steps.map((r) => Number(r.flat_cumulative_loss_usd)),
            },
            {
              name: `Martingale ${inp.martingale_multiplier}x`,
              type: "bar",
              barMaxWidth: compact ? 11 : 18,
              itemStyle: { color: COLORS.neg, borderRadius: [3, 3, 0, 0] },
              label: {
                show: true,
                position: "top",
                distance: compact ? 3 : 4,
                offset: compact ? [2, 0] : [0, 0],
                fontFamily: FONT_FAMILY,
                fontSize: compact ? 8 : 9.5,
                fontWeight: 700,
                color: COLORS.neg,
                formatter: (p) => {
                  const raw = steps[p.dataIndex] ? steps[p.dataIndex].martingale_cumulative_loss_usd : p.value;
                  return raw >= 1000 ? `$${(raw / 1000).toFixed(1)}k` : `$${Math.round(raw)}`;
                },
              },
              labelLayout: { moveOverlap: "shiftY" },
              markLine: {
                silent: true,
                symbol: "none",
                lineStyle: { color: COLORS.accent, type: "dashed", width: 1.8 },
                label: {
                  show: true,
                  position: "insideStartTop",
                  distance: [6, 5],
                  fontFamily: FONT_FAMILY,
                  fontSize: compact ? 9.5 : 10,
                  fontWeight: 700,
                  color: COLORS.accent,
                  backgroundColor: "rgba(255,255,255,0.94)",
                  borderColor: COLORS.accentBorder,
                  borderWidth: 1,
                  borderRadius: 4,
                  padding: [2, 6],
                  formatter: `Account Blowup $${Math.round(cap).toLocaleString("en-US")}`,
                },
                data: [{ yAxis: cap }],
              },
              data: steps.map((r) => Math.min(yMax * 0.94, Number(r.martingale_cumulative_loss_usd))),
            },
          ],
        },
        true
      );
    }
  }

  // ------------------------------------------------------------------
  // TAB 4: PERSISTENT TRADE JOURNAL (SQLite)
  // ------------------------------------------------------------------
  async function loadJournal() {
    try {
      const strat = $("jStrategyFilter").value;
      const mode = $("jModeFilter").value;
      const params = new URLSearchParams();
      if (strat && strat !== "all") params.set("strategy", strat);
      if (mode && mode !== "all") params.set("mode", mode);
      if (state.jOutcome && state.jOutcome !== "ALL") params.set("outcome", state.jOutcome);
      const q = params.toString();
      const data = await apiFetch(`/api/journal${q ? `?${q}` : ""}`);
      state.journalData = data;
      $("jCsvLink").href = `/api/export/trades.csv${q ? `?${q}` : ""}`;
      renderJournal(data);
    } catch (err) {
      showToast(`Journal Error: ${err.message}`);
    }
  }

  function renderJournal(data) {
    const s = data.summary || {};
    const trades = data.trades || [];

    $("jTotalTrades").textContent = String(s.total_trades || 0);
    $("jWltSub").textContent = `${s.wins || 0}W · ${s.losses || 0}L · ${s.ties || 0}T`;

    const wrEl = $("jWinRate");
    wrEl.textContent = `${Number(s.win_rate_pct || 0).toFixed(1)}%`;
    wrEl.className = `kpi-value num ${s.settled_trades > 0 ? (s.win_rate_pct >= s.break_even_win_rate_pct ? "pos-text" : "neg-text") : ""}`;
    $("jAvgPayout").textContent = `Avg Payout ${Number(s.avg_payout_pct || 85).toFixed(1)}% · BE ${Number(s.break_even_win_rate_pct || 54.05).toFixed(2)}%`;

    const pnlEl = $("jTotalPnl");
    pnlEl.textContent = fmtSignedUsd(s.total_pnl_usd || 0);
    pnlEl.className = `kpi-value num ${pnlClass(s.total_pnl_usd)}`;
    $("jProfitFactor").textContent = `Profit Factor ${Number(s.profit_factor || 0).toFixed(2)}`;

    $("jStreaks").textContent = `${s.best_win_streak || 0}W / ${s.worst_loss_streak || 0}L`;
    $("jTurnover").textContent = `Turnover ${fmtUsd(s.total_staked_usd || 0)}`;

    const tbody = $("jTableBody");
    if (!trades.length) {
      tbody.innerHTML = `<tr><td colspan="11" class="empty-cell">${escapeHtml(
        state.lang === "th"
          ? 'ยังไม่มีประวัติการเทรด — ลองกด "จำลอง 1 รอบสัญญาณจริง" ในแท็บ Auto-Bot'
          : 'No trades recorded yet — click "Run 1 Live Signal Cycle" in Auto-Bot tab'
      )}</td></tr>`;
      return;
    }

    tbody.innerHTML = trades
      .map((tr) => {
        const dirPill =
          tr.direction === "CALL"
            ? `<span class="pill pill-safe">CALL</span>`
            : `<span class="pill pill-danger">PUT</span>`;
        const outPill =
          tr.outcome === "WIN"
            ? `<span class="pill pill-safe">WIN</span>`
            : tr.outcome === "LOSS"
              ? `<span class="pill pill-danger">LOSS</span>`
              : tr.outcome === "TIE"
                ? `<span class="pill pill-neutral">TIE</span>`
                : `<span class="pill pill-orange">OPEN</span>`;
        const modePill =
          tr.mode === "iq_real"
            ? `<span class="pill pill-danger">REAL</span>`
            : tr.mode === "iq_practice"
              ? `<span class="pill pill-safe">PRACTICE</span>`
              : `<span class="pill pill-orange">DEMO</span>`;
        const reasonTxt = tr.stop_reason ? `[${tr.stop_reason}] ${tr.signal_reason}` : tr.signal_reason;
        return `
          <tr>
            <td class="num">${escapeHtml(tr.timestamp_ict)}</td>
            <td>${modePill}</td>
            <td><strong>${escapeHtml(tr.asset)}</strong><span class="sub-val">${escapeHtml(tr.expiry_min)}m</span></td>
            <td>${escapeHtml(tr.strategy)}</td>
            <td>${dirPill}</td>
            <td class="num-col">${escapeHtml(fmtUsd(tr.stake_usd))}<span class="sub-val">${escapeHtml(tr.payout_pct)}%</span></td>
            <td class="num-col">${escapeHtml(tr.entry_price)} → ${escapeHtml(tr.exit_price !== null ? tr.exit_price : "—")}</td>
            <td>${outPill}</td>
            <td class="num-col ${pnlClass(tr.pnl_usd)}"><strong>${escapeHtml(fmtSignedUsd(tr.pnl_usd))}</strong><span class="sub-val">Day ${escapeHtml(fmtSignedUsd(tr.running_daily_pnl_usd))}</span></td>
            <td class="muted-note" title="${escapeHtml(reasonTxt)}">${escapeHtml(String(reasonTxt || "—").slice(0, 42))}</td>
            <td class="action-col"><button class="btn btn-danger-outline btn-xs" data-del-tid="${tr.id}" type="button">&times;</button></td>
          </tr>`;
      })
      .join("");
  }

  // ------------------------------------------------------------------
  // Action Handlers
  // ------------------------------------------------------------------
  async function saveBotConfig() {
    const btn = $("btnSaveConfig");
    if (btn) btn.disabled = true;
    try {
      const overrideVal = parseOptionalNum($("demoPayoutOverride").value);
      const payload = {
        asset: $("cfgAsset").value,
        strategy: $("cfgStrategy").value,
        expiry_min: parseNumOrDefault($("cfgExpiry").value, 5),
        stake_usd: parseNumOrDefault($("cfgStake").value, 10),
        daily_tp_usd: parseNumOrDefault($("cfgDailyTp").value, 50),
        daily_sl_usd: parseNumOrDefault($("cfgDailySl").value, 30),
        max_consec_losses: parseNumOrDefault($("cfgMaxConsec").value, 3),
        min_payout_pct: parseNumOrDefault($("cfgMinPayout").value, 80),
        cooldown_min: parseNumOrDefault($("cfgCooldown").value, 2),
        demo_payout_override: overrideVal,
        clear_demo_payout_override: overrideVal === null,
      };
      const res = await apiFetch("/api/bot/config", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      state.botStatus = res.status;
      renderBotStatus(res.status);
      showToast(state.lang === "th" ? "บันทึกการตั้งค่า Auto-Guard เรียบร้อย" : "Auto-Guard config updated");
    } catch (err) {
      showToast(`Config Error: ${err.message}`);
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  async function startBot() {
    try {
      await saveBotConfig();
      const res = await apiFetch("/api/bot/start", { method: "POST" });
      state.botStatus = res.status;
      renderBotStatus(res.status);
      showToast(
        res.result && res.result.started
          ? state.lang === "th"
            ? "เริ่มทำงาน Auto-Bot แล้ว — ระบบ SL/TP Guard กำลังเฝ้าระวัง"
            : "Auto-Bot running with active SL/TP Guard"
          : res.result.message || "Blocked by active Guard"
      );
    } catch (err) {
      showToast(`Start Error: ${err.message}`);
    }
  }

  async function emergencyStop() {
    try {
      const res = await apiFetch("/api/bot/stop", { method: "POST" });
      state.botStatus = res.status;
      renderBotStatus(res.status);
      showToast(state.lang === "th" ? "หยุดฉุกเฉิน Emergency STOP เรียบร้อย" : "Emergency STOP executed");
    } catch (err) {
      showToast(`Stop Error: ${err.message}`);
    }
  }

  async function stepOnceDemo() {
    const btn = $("btnStepOnce");
    if (btn) btn.disabled = true;
    try {
      const res = await apiFetch("/api/bot/step", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ fast_demo_cycle: true }),
      });
      state.botStatus = res.status;
      renderBotStatus(res.status);
      const act = res.result && res.result.action;
      if (act === "BLOCKED_LOW_PAYOUT") {
        showToast(state.lang === "th" ? "Min Payout Gate บล็อกไม้ไว้เพราะ Payout ต่ำกว่าเกณฑ์!" : "Blocked by Min Payout Gate!");
      } else if (act === "HALTED") {
        showToast(state.lang === "th" ? `Auto-Guard หยุดบอทไว้: ${res.result.stop_reason}` : `Halted by Auto-Guard: ${res.result.stop_reason}`);
      } else if (res.result && res.result.trade) {
        const tr = res.result.trade;
        showToast(`${tr.direction} ${tr.outcome} (${fmtSignedUsd(tr.pnl_usd)})`);
      }
    } catch (err) {
      showToast(`Step Error: ${err.message}`);
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  async function resetDaily(resetBal = false) {
    try {
      const res = await apiFetch("/api/bot/reset-daily", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reset_demo_balance: Boolean(resetBal) }),
      });
      state.botStatus = res.status;
      renderBotStatus(res.status);
      showToast(
        resetBal
          ? state.lang === "th"
            ? "รีเซ็ตทุน Demo $10,000 และตัวนับรายวันแล้ว"
            : "Reset Demo $10,000 balance & daily counters"
          : state.lang === "th"
            ? "รีเซ็ตตัวนับ Daily SL/TP เรียบร้อย"
            : "Daily SL/TP counters reset"
      );
    } catch (err) {
      showToast(`Reset Error: ${err.message}`);
    }
  }

  async function connectIQ() {
    const btn = $("btnIqConnect");
    const fb = $("iqLoginFeedback");
    const email = $("iqEmail").value.trim();
    const password = $("iqPassword").value;
    if (!email || !password) {
      fb.textContent = state.lang === "th" ? "กรุณากรอกอีเมลและรหัสผ่าน IQ Option" : "Please enter IQ Option email and password.";
      return;
    }
    btn.disabled = true;
    fb.textContent = state.lang === "th" ? "กำลังเชื่อมต่อ IQ Option (ตั้งค่าเริ่มต้น PRACTICE)..." : "Connecting to IQ Option (PRACTICE default)...";
    try {
      const res = await apiFetch("/api/iq/connect", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      // Immediately clear password field from DOM memory!
      $("iqPassword").value = "";
      fb.textContent = "";
      state.botStatus = res.status;
      renderBotStatus(res.status);
      showToast(state.lang === "th" ? "เชื่อมต่อ IQ Option สำเร็จ (บัญชี PRACTICE)" : "Connected to IQ Option (PRACTICE)");
    } catch (err) {
      $("iqPassword").value = "";
      fb.textContent = err.message;
      showToast(err.message);
    } finally {
      btn.disabled = false;
    }
  }

  async function switchAccountType(target, phrase = "") {
    try {
      const res = await apiFetch("/api/iq/switch-account", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ account_type: target, confirm_phrase: phrase }),
      });
      state.botStatus = res.status;
      renderBotStatus(res.status);
      $("realConfirmModal").classList.add("hidden");
      $("realConfirmInput").value = "";
      showToast(`Account switched to ${target}`);
    } catch (err) {
      showToast(err.message);
    }
  }

  // ------------------------------------------------------------------
  // Event Binding & Polling Loop
  // ------------------------------------------------------------------
  function bindEvents() {
    document.querySelectorAll(".nav-tab").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });
    $("brandHomeBtn").addEventListener("click", () => switchTab("bot"));
    $("brandHomeBtn").addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") switchTab("bot");
    });

    document.querySelectorAll(".lang-btn").forEach((btn) => {
      btn.addEventListener("click", () => applyLanguage(btn.dataset.lang));
    });

    // Connection mode tabs
    $("connModeTabs").addEventListener("click", (e) => {
      const btn = e.target.closest(".seg-btn");
      if (!btn) return;
      const mode = btn.dataset.conn;
      $("connModeTabs")
        .querySelectorAll(".seg-btn")
        .forEach((b) => b.classList.toggle("active", b === btn));
      $("connDemoPane").classList.toggle("hidden", mode !== "demo");
      $("connIqPane").classList.toggle("hidden", mode !== "iq");
    });

    // Bot controls
    $("btnStartBot").addEventListener("click", startBot);
    $("btnEmergencyStop").addEventListener("click", emergencyStop);
    $("btnStepOnce").addEventListener("click", stepOnceDemo);
    $("btnResetDaily").addEventListener("click", () => resetDaily(false));
    $("guardBannerResetBtn").addEventListener("click", () => resetDaily(false));
    $("btnResetDemoBal").addEventListener("click", () => resetDaily(true));
    $("btnSaveConfig").addEventListener("click", saveBotConfig);
    $("cfgStrategy").addEventListener("change", (e) => renderStrategyExplanation(e.target.value));
    $("cfgAsset").addEventListener("change", saveBotConfig);

    // IQ Auth controls
    $("btnIqConnect").addEventListener("click", connectIQ);
    $("btnSwitchPractice").addEventListener("click", () => switchAccountType("PRACTICE"));
    $("btnOpenRealModal").addEventListener("click", () => {
      $("realConfirmInput").value = "";
      $("realConfirmModal").classList.remove("hidden");
    });
    $("realModalClose").addEventListener("click", () => $("realConfirmModal").classList.add("hidden"));
    $("realModalCancel").addEventListener("click", () => $("realConfirmModal").classList.add("hidden"));
    $("realModalConfirm").addEventListener("click", () =>
      switchAccountType("REAL", $("realConfirmInput").value.trim())
    );
    $("btnIqDisconnect").addEventListener("click", async () => {
      try {
        const res = await apiFetch("/api/iq/disconnect", { method: "POST" });
        state.botStatus = res.status;
        renderBotStatus(res.status);
        showToast(state.lang === "th" ? "ตัดการเชื่อมต่อ IQ Option และกลับสู่ Demo Sim แล้ว" : "Disconnected IQ Option (returned to Demo Sim)");
      } catch (err) {
        showToast(err.message);
      }
    });

    // Tab 2: Backtest
    $("btRunBtn").addEventListener("click", runBacktest);

    // Tab 3: Math Lab
    $("mathPayout").addEventListener("input", (e) => {
      $("mathPayoutVal").textContent = e.target.value;
    });
    $("mathPayout").addEventListener("change", runMathLab);
    $("mathCalcBtn").addEventListener("click", runMathLab);

    // Tab 4: Journal
    $("jRefreshBtn").addEventListener("click", loadJournal);
    $("jStrategyFilter").addEventListener("change", loadJournal);
    $("jModeFilter").addEventListener("change", loadJournal);
    $("jOutcomeFilter").addEventListener("click", (e) => {
      const btn = e.target.closest(".seg-btn");
      if (!btn) return;
      state.jOutcome = btn.dataset.out;
      $("jOutcomeFilter")
        .querySelectorAll(".seg-btn")
        .forEach((b) => b.classList.toggle("active", b === btn));
      loadJournal();
    });
    $("jTableBody").addEventListener("click", async (e) => {
      const btn = e.target.closest("button[data-del-tid]");
      if (!btn) return;
      try {
        await apiFetch(`/api/journal/${btn.dataset.delTid}`, { method: "DELETE" });
        await loadJournal();
        showToast(state.lang === "th" ? "ลบรายการเทรดแล้ว" : "Trade entry deleted");
      } catch (err) {
        showToast(err.message);
      }
    });

    // About Modal
    const closeAbout = () => $("aboutModal").classList.add("hidden");
    $("aboutBtn").addEventListener("click", () => $("aboutModal").classList.remove("hidden"));
    $("aboutCloseBtn").addEventListener("click", closeAbout);
    $("aboutOkBtn").addEventListener("click", closeAbout);
    $("aboutModal").addEventListener("click", (e) => {
      if (e.target === $("aboutModal")) closeAbout();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        $("aboutModal").classList.add("hidden");
        $("realConfirmModal").classList.add("hidden");
      }
    });

    // Responsive chart resize
    window.addEventListener("resize", () => {
      clearTimeout(window.__iqResizeT);
      window.__iqResizeT = setTimeout(() => {
        const nowCompact = isCompactViewport();
        if (nowCompact !== state.lastCompactMode) {
          state.lastCompactMode = nowCompact;
          if (state.botStatus) {
            renderLiveSignalChart(state.botStatus);
            renderDailyGaugeChart(state.botStatus);
          }
          if (state.backtestData) renderBacktestCharts(state.backtestData);
          if (state.mathData) renderMathCharts(state.mathData);
        }
        resizeAllCharts();
      }, 90);
    });
  }

  function startStatusPoller() {
    if (state.pollTimer) clearInterval(state.pollTimer);
    state.pollTimer = setInterval(() => {
      if (state.activeTab === "bot" && state.botStatus && (state.botStatus.running || state.botStatus.pending_trade)) {
        loadBotStatus();
      }
    }, 5000);
  }

  async function init() {
    bindEvents();
    applyLanguage("th");
    await loadMeta();
    await loadBotStatus();
    startStatusPoller();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
