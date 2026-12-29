"""
Comprehensive Automated Test Suite for StupidBot IQ Auto-Guard v1.0.0.

Covers:
  1. Break-Even Win Rate, Expected Value, Markov losing-streak probability & Martingale blowup math
  2. Asset, interval & strategy strict allowlist normalization (valid + injection rejection)
  3. All 3 trading strategies (`trend_pullback`, `bb_rsi_adx`, `confluence_guard`) & Min Payout Gate
  4. Hard Risk Guards: Daily Take Profit (`DAILY_TP_HIT`), Daily Stop Loss (`DAILY_SL_HIT`),
     Max Consecutive Losses Circuit Breaker (`MAX_CONSEC_LOSSES`), Min Payout Gate (`< 80%`),
     and 1-Click Emergency STOP (`MANUAL_STOP`)
  5. IQ Option Connector: Zero-Login Demo Mode, Practice-first login default, 2FA challenge handling,
     explicit `ENABLE REAL ACCOUNT` typed confirmation gate, zero plain password persistence & scrubbing
  6. Real Historical Backtester (500–1,000 candles, all 3 strategies + No-SL + Random 50/50 + Martingale 2.2x + UTC+7 Heatmap)
  7. Frozen-safe PyInstaller path resolution (`BUNDLE_DIR == _MEIPASS` vs `RUNTIME_DIR == exe_parent`)
  8. SQLite Trade Journal & Session persistence across restart + `_session()` handle close + CSV formula neutralization
  9. Strict Pydantic v2 NaN/Infinity rejection -> clean HTTP 422 (zero HTTP 500s)
 10. All FastAPI REST endpoints + HTML/static/brand/font serving
 11. Windows v1.0.0 Packaging Hardening (strict 127.0.0.1 bind, port picker 8050..8065, certifi SSL env,
     None stdout guard, app.manifest XML, version_info.txt PE spec, build_exe.py Drive D & --noupx)
 12. Frontend static verification (Signature Orange #EA580C, escapeHtml, parseNumOrDefault, all 8 data-labeled ECharts)
"""

from __future__ import annotations

import json
import math
import os
import socket
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import build_exe
import launcher
from app.main import APP_VERSION, create_app
from engine.backtester import run_strategy_backtest
from engine.bot_runner import AutoGuardBotRunner
from engine.iq_connector import (
    REAL_ACCOUNT_CONFIRM_PHRASE,
    SUPPORTED_ASSETS,
    IQConnector,
    generate_offline_candles,
    normalize_asset,
    normalize_interval,
)
from engine.math_lab import (
    break_even_win_rate,
    calculate_math_lab,
    expected_value_per_dollar,
    streak_hit_probability,
)
from engine.storage import (
    IQAutoGuardStorage,
    mask_email,
    resolve_app_paths,
    sanitize_csv_cell,
    scrub_sensitive_text,
)
from engine.strategies import (
    STRATEGY_KEYS,
    build_live_chart_payload,
    compute_indicators,
    evaluate_latest_signal,
    evaluate_signal_at_index,
    normalize_strategy,
)
from launcher import pick_available_port


@pytest.fixture()
def offline_connector() -> IQConnector:
    return IQConnector(prefer_offline=True)


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    app = create_app(db_path=tmp_path / "test_iq_autoguard.db", prefer_offline=True)
    return TestClient(app)


# ------------------------------------------------------------------
# 1. Break-Even & Martingale Math Lab
# ------------------------------------------------------------------
def test_break_even_and_martingale_blowup_math() -> None:
    # Exact closed-form Break-Even Win Rate: 1 / (1 + p)
    assert break_even_win_rate(85.0) == pytest.approx(54.054054, abs=1e-4)
    assert break_even_win_rate(80.0) == pytest.approx(55.555556, abs=1e-4)
    assert break_even_win_rate(90.0) == pytest.approx(52.631579, abs=1e-4)
    assert break_even_win_rate(100.0) == pytest.approx(50.0, abs=1e-6)

    # 50/50 random entry at 85% payout -> -7.5% EV per dollar risked
    assert expected_value_per_dollar(50.0, 85.0) == pytest.approx(-0.075, abs=1e-6)
    # Exactly at break-even -> 0.0 EV
    assert expected_value_per_dollar(break_even_win_rate(85.0), 85.0) == pytest.approx(0.0, abs=1e-6)

    # Markov streak probability boundaries
    assert streak_hit_probability(0.0, 3, 100) == 0.0
    assert streak_hit_probability(1.0, 3, 100) == 100.0
    # At 43% loss rate over 100 trades, prob of >= 6 consec losses is meaningful (> 25%)
    prob6 = streak_hit_probability(0.43, 6, 100)
    assert 20.0 < prob6 < 50.0

    # Full math lab payload: $1,000 capital, $10 flat stake, 2.2x Martingale
    # Step 6 cumulative = 10*(1 + 2.2 + 4.84 + 10.648 + 23.4256 + 51.53632) = 936.50 -> blows up at step 7 (2070 > 1000)
    res = calculate_math_lab(
        payout_pct=85.0,
        assumed_win_rate_pct=57.0,
        capital_usd=1000.0,
        base_stake_usd=10.0,
        martingale_multiplier=2.2,
        losing_streak=6,
    )
    assert res["summary"]["break_even_win_rate_pct"] == pytest.approx(54.05, abs=0.01)
    assert res["summary"]["ev_per_trade_usd"] > 0
    assert res["summary"]["martingale_blowup_step"] == 7
    assert res["summary"]["selected_streak_flat_loss_usd"] == 60.0
    assert res["summary"]["selected_streak_flat_dd_pct"] == 6.0
    assert len(res["break_even_curve"]) == 7
    assert len(res["escalation_steps"]) == 10


# ------------------------------------------------------------------
# 2. Allowlists (Assets, Intervals, Strategies)
# ------------------------------------------------------------------
def test_asset_interval_and_strategy_allowlists() -> None:
    assert normalize_asset("EUR/USD") == "EURUSDT"
    assert normalize_asset("eurusd") == "EURUSDT"
    assert normalize_asset("btc") == "BTCUSDT"
    assert normalize_asset("XAUUSD") == "PAXGUSDT"
    assert normalize_asset("gold") == "PAXGUSDT"
    assert len(SUPPORTED_ASSETS) == 6

    for bad_asset in ("FAKEUSD", "../../etc/passwd", "BTC;DROP TABLE", ""):
        with pytest.raises(ValueError):
            normalize_asset(bad_asset)

    assert normalize_interval("1m") == "1m"
    assert normalize_interval("5m") == "5m"
    assert normalize_interval("15m") == "15m"
    with pytest.raises(ValueError):
        normalize_interval("4h")

    assert STRATEGY_KEYS == ("trend_pullback", "bb_rsi_adx", "confluence_guard")
    for k in STRATEGY_KEYS:
        assert normalize_strategy(k) == k
    with pytest.raises(ValueError):
        normalize_strategy("martingale_magic")


# ------------------------------------------------------------------
# 3. All 3 Strategies & Min Payout Gate
# ------------------------------------------------------------------
def test_all_three_strategies_generate_signals_and_respect_payout_gate() -> None:
    candles = generate_offline_candles("EURUSDT", "5m", 600)
    ind = compute_indicators(candles)

    for strat in STRATEGY_KEYS:
        hits = []
        for idx in range(52, len(candles)):
            ev = evaluate_signal_at_index(candles, ind, idx, strat, payout_pct=85.0, min_payout_pct=80.0)
            if ev["signal"] in ("CALL", "PUT"):
                hits.append((idx, ev["signal"]))
        assert len(hits) >= 2, f"Expected signals for strategy {strat}"

        # Exact same index with low payout (70% < 80%) MUST be blocked!
        first_idx = hits[0][0]
        blocked = evaluate_signal_at_index(candles, ind, first_idx, strat, payout_pct=70.0, min_payout_pct=80.0)
        assert blocked["signal"] == "WAIT"
        assert blocked["blocked_by_payout"] is True

    latest = evaluate_latest_signal(candles, "trend_pullback", payout_pct=85.0, min_payout_pct=80.0)
    assert "indicators" in latest and latest["indicators"]["rsi14"] is not None

    chart = build_live_chart_payload(candles, "trend_pullback", display_bars=80)
    assert len(chart["times"]) == 80
    assert len(chart["closes"]) == 80
    assert len(chart["ema20"]) == 80


# ------------------------------------------------------------------
# 4. Hard Daily TP, Daily SL, Max Consec Losses, Min Payout Gate & Emergency STOP
# ------------------------------------------------------------------
def test_hard_risk_guards_tp_sl_consec_payout_and_emergency_stop(tmp_path: Path) -> None:
    db_path = tmp_path / "guards.db"
    store = IQAutoGuardStorage(db_path=db_path)
    conn = IQConnector(prefer_offline=True)
    bot = AutoGuardBotRunner(conn, store)

    # A. Daily Take Profit kill-switch (+$15 target with $10 stake @ 86% = +$8.60/win -> 2 wins = +$17.20)
    bot.update_config(asset="EURUSDT", stake_usd=10.0, daily_tp_usd=15.0, daily_sl_usd=30.0, max_consec_losses=3, min_payout_pct=80.0)
    r1 = bot.record_manual_or_demo_settlement_result(direction="CALL", entry_price=1.0800, exit_price=1.0850)
    assert r1["executed"] is True
    assert r1["trade"]["outcome"] == "WIN"
    assert bot.state != "STOPPED_TP"

    r2 = bot.record_manual_or_demo_settlement_result(direction="CALL", entry_price=1.0800, exit_price=1.0850)
    assert r2["executed"] is True
    assert bot.state == "STOPPED_TP"
    assert bot.stop_reason == "DAILY_TP_HIT"
    assert bot.daily_pnl_usd >= 15.0

    # Further entries MUST be refused once DAILY_TP_HIT until daily reset!
    r3 = bot.record_manual_or_demo_settlement_result(direction="CALL", entry_price=1.0800, exit_price=1.0850)
    assert r3["executed"] is False
    assert r3["blocked_reason"] == "DAILY_TP_HIT"
    start_blocked = bot.start()
    assert start_blocked["started"] is False
    assert start_blocked["stop_reason"] == "DAILY_TP_HIT"

    # B. Daily Stop Loss kill-switch (-$20 SL with $10 stake -> 2 losses = -$20 -> DAILY_SL_HIT)
    bot.reset_daily_guard(reset_demo_balance=True)
    bot.update_config(stake_usd=10.0, daily_tp_usd=50.0, daily_sl_usd=20.0, max_consec_losses=5)
    bot.record_manual_or_demo_settlement_result(direction="CALL", entry_price=1.0850, exit_price=1.0800)
    bot.record_manual_or_demo_settlement_result(direction="CALL", entry_price=1.0850, exit_price=1.0800)
    assert bot.state == "STOPPED_SL"
    assert bot.stop_reason == "DAILY_SL_HIT"
    assert bot.daily_pnl_usd == -20.0

    # C. Max Consecutive Losses Circuit Breaker (max_consec_losses=2 while daily_sl=$100)
    bot.reset_daily_guard(reset_demo_balance=True)
    bot.update_config(stake_usd=10.0, daily_tp_usd=100.0, daily_sl_usd=100.0, max_consec_losses=2)
    bot.record_manual_or_demo_settlement_result(direction="PUT", entry_price=1.0800, exit_price=1.0850)
    bot.record_manual_or_demo_settlement_result(direction="PUT", entry_price=1.0800, exit_price=1.0850)
    assert bot.state == "STOPPED_CONSEC_LOSS"
    assert bot.stop_reason == "MAX_CONSEC_LOSSES"
    assert bot.consecutive_losses == 2

    # D. Min Payout Gate blocks trade when payout < min_payout_pct
    bot.reset_daily_guard(reset_demo_balance=True)
    bot.update_config(min_payout_pct=82.0, demo_payout_override=72.0)
    blocked_p = bot.record_manual_or_demo_settlement_result(direction="CALL", entry_price=1.0800, exit_price=1.0850)
    assert blocked_p["executed"] is False
    assert blocked_p["blocked_reason"] == "LOW_PAYOUT"

    # E. 1-Click Emergency STOP
    bot.update_config(clear_demo_payout_override=True)
    st = bot.start()
    assert st["started"] is True
    assert bot.state == "RUNNING"
    stop_res = bot.emergency_stop()
    assert stop_res["stopped"] is True
    assert bot.state == "STOPPED_MANUAL"
    assert bot.stop_reason == "MANUAL_STOP"


# ------------------------------------------------------------------
# 5. IQ Option Connector: Practice-First, 2FA, REAL Gate & Credential Scrubbing
# ------------------------------------------------------------------
def test_iq_connector_practice_default_2fa_real_gate_and_password_scrubbing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    conn = IQConnector(prefer_offline=True)
    assert conn.mode == "demo_sim"
    assert conn.account_type == "PRACTICE"
    assert conn.get_balance() == 10000.0

    # Cannot switch to REAL while in Demo Sim
    with pytest.raises(ValueError):
        conn.switch_account_type("REAL", REAL_ACCOUNT_CONFIRM_PHRASE)

    # Mock 2FA challenge from native login
    secret_pw = "SuperSecretIQPass!9988"
    monkeypatch.setattr(
        conn._native_iq,
        "login",
        lambda email, pw: {
            "ok": False,
            "requires_2fa": True,
            "code": "2FA_REQUIRED",
            "message": f"2FA required for password={pw}",
        },
    )
    r_2fa = conn.connect_iq("trader@example.com", secret_pw)
    assert r_2fa["ok"] is False
    assert r_2fa["requires_2fa"] is True
    assert secret_pw not in json.dumps(r_2fa)

    # Mock successful login -> MUST land strictly on PRACTICE default!
    def _mock_ok_login(email: str, pw: str) -> dict:
        conn._native_iq._ssid = "mock_ssid_token_xyz123"
        conn._native_iq._connected = True
        conn._native_iq._balances = {
            "PRACTICE": {"id": 1001, "amount": 10000.0, "currency": "USD", "type": 4},
            "REAL": {"id": 2002, "amount": 250.0, "currency": "USD", "type": 1},
        }
        return {"ok": True, "requires_2fa": False, "adapter": "native_ws"}

    monkeypatch.setattr(conn._native_iq, "login", _mock_ok_login)
    monkeypatch.setattr(
        conn._native_iq,
        "get_balance",
        lambda acc="PRACTICE": 250.0 if acc == "REAL" else 10000.0,
    )

    r_ok = conn.connect_iq("trader@example.com", secret_pw)
    assert r_ok["ok"] is True
    assert r_ok["mode"] == "iq_practice"
    assert r_ok["account_type"] == "PRACTICE"
    assert secret_pw not in json.dumps(r_ok)
    assert secret_pw not in json.dumps(conn.get_connection_info())
    assert "***" in mask_email("trader@example.com")

    # Switching to REAL with wrong/blank phrase MUST FAIL!
    for bad_phrase in ("", "yes", "enable real account", "REAL"):
        with pytest.raises(ValueError):
            conn.switch_account_type("REAL", bad_phrase)
    assert conn.mode == "iq_practice"

    # Switching to REAL with exact phrase succeeds
    real_info = conn.switch_account_type("REAL", REAL_ACCOUNT_CONFIRM_PHRASE)
    assert real_info["mode"] == "iq_real"
    assert real_info["account_type"] == "REAL"
    assert real_info["balance_usd"] == 250.0

    # Disconnect reverts cleanly back to Demo Sim & clears SSID
    disc = conn.disconnect_iq()
    assert disc["mode"] == "demo_sim"
    assert disc["connected_iq"] is False
    assert conn._native_iq.connected is False

    # Scrubbing utility strips passwords, SSIDs, and bearer tokens
    dirty = f"Auth error password={secret_pw} ssid=abc123XYZ Bearer tok_999"
    clean = scrub_sensitive_text(dirty, extra_secrets=[secret_pw])
    assert secret_pw not in clean
    assert "abc123XYZ" not in clean
    assert "tok_999" not in clean


# ------------------------------------------------------------------
# 6. Real Historical Backtester (All 3 Strategies + No-SL + Random + Martingale + Heatmap)
# ------------------------------------------------------------------
def test_historical_backtester_full_structure(offline_connector: IQConnector) -> None:
    res = run_strategy_backtest(
        offline_connector,
        asset="EURUSDT",
        interval="5m",
        candles_count=750,
        strategy="trend_pullback",
        expiry_min=5,
        starting_balance_usd=1000.0,
        stake_usd=10.0,
        payout_pct=85.0,
        daily_tp_usd=50.0,
        daily_sl_usd=30.0,
        max_consec_losses=3,
        force_offline=True,
    )
    assert res["meta"]["candles_count"] == 750
    assert res["meta"]["break_even_win_rate_pct"] == pytest.approx(54.05, abs=0.01)
    assert len(res["equity_curve"]["timestamps"]) > 50
    assert len(res["equity_curve"]["auto_guard"]) == len(res["equity_curve"]["timestamps"])
    assert len(res["equity_curve"]["no_sl"]) == len(res["equity_curve"]["timestamps"])
    assert len(res["equity_curve"]["random_50_50"]) == len(res["equity_curve"]["timestamps"])
    # 3 strategies + Random 50/50 + Martingale 2.2x = 5 rows
    assert len(res["strategy_comparison"]) == 5
    # All 24 UTC+7 hours present in 4x6 heatmap
    assert len(res["hourly_heatmap"]["rows"]) == 4
    assert len(res["hourly_heatmap"]["cols"]) == 6
    assert len(res["hourly_heatmap"]["cells"]) == 24
    assert math.isfinite(res["summary"]["net_pnl_usd"])


# ------------------------------------------------------------------
# 7. Frozen Path Resolution & SQLite Persistence + CSV Formula Neutralization
# ------------------------------------------------------------------
def test_frozen_path_resolution_and_sqlite_csv_injection(tmp_path: Path) -> None:
    meipass_dir = tmp_path / "_MEI54321"
    exe_dir = tmp_path / "IQAutoGuardApp"
    fake_exe = exe_dir / "StupidBot_IQ_AutoGuard_v1.0.0.exe"

    bundle_dir, runtime_dir = resolve_app_paths(
        frozen=True, meipass=meipass_dir, executable=fake_exe
    )
    assert bundle_dir == meipass_dir.resolve()
    assert runtime_dir == exe_dir.resolve()
    assert (runtime_dir / "data" / "iq_autoguard.db").parent != bundle_dir

    src_bundle, src_runtime = resolve_app_paths(frozen=False)
    assert src_bundle == src_runtime
    assert (src_bundle / "launcher.py").exists()

    # SQLite persistence + formula injection neutralization + zero file lock on unlink
    db_file = tmp_path / "data" / "iq_autoguard.db"
    store = IQAutoGuardStorage(db_path=db_file)
    rec = store.record_trade(
        session_id="SES-TEST01",
        mode="demo_sim",
        asset="EURUSDT",
        strategy="trend_pullback",
        direction="CALL",
        expiry_min=5,
        stake_usd=10.0,
        payout_pct=86.0,
        entry_price=1.0812,
        exit_price=1.0840,
        outcome="WIN",
        pnl_usd=8.60,
        running_daily_pnl_usd=8.60,
        balance_after_usd=10008.60,
        signal_reason='=CMD|" /C calc"!A0',
        notes="  +SUM(A1:A5) @EVIL",
    )
    assert rec["outcome"] == "WIN"

    # Re-open from disk to prove persistence
    store2 = IQAutoGuardStorage(db_path=db_file)
    reloaded = store2.get_trade(rec["id"])
    assert reloaded is not None and reloaded["pnl_usd"] == 8.60

    csv_body = store2.export_trades_csv()
    assert "'=CMD|" in csv_body
    assert "'  +SUM(A1:A5)" in csv_body

    for dangerous in ("=1+1", "+cmd", "-2+3", "@SUM(1,2)", "\t=1", "\r=1", "\n=CMD()", "  =HYPERLINK()"):
        assert sanitize_csv_cell(dangerous).startswith("'")
    assert sanitize_csv_cell(42.5) == "42.5"

    # Verify _session() closed all handles so Windows allows unlinking DB cleanly
    db_file.unlink()
    assert not db_file.exists()


# ------------------------------------------------------------------
# 8. FastAPI REST Endpoints & Security Hardening (NaN -> 422, Bad Asset -> 400)
# ------------------------------------------------------------------
def test_api_endpoints_and_nan_422_hardening(client: TestClient) -> None:
    r_home = client.get("/")
    assert r_home.status_code == 200
    assert "StupidBot IQ Auto-Guard" in r_home.text
    assert "v1.0.0" in r_home.text
    assert "/static/vendor/echarts.min.js" in r_home.text

    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "ok"
    assert r_health.json()["version"] == "1.0.0"

    # Static fonts & brand assets served
    for w in ("Regular", "Medium", "SemiBold", "Bold", "ExtraBold", "Black"):
        assert client.get(f"/static/fonts/Prompt-{w}.ttf").status_code == 200
    assert client.get("/brand/stupidbot-logo.svg").status_code == 200
    assert client.get("/brand/stupidbot-logo.png").status_code == 200

    # Meta & Assets
    assert len(client.get("/api/meta").json()["strategies"]) == 3
    assert len(client.get("/api/assets").json()["assets"]) == 6

    # Bot Status, Config, Step, Start, Stop, Reset
    st = client.get("/api/bot/status")
    assert st.status_code == 200
    assert st.json()["connection"]["mode"] == "demo_sim"

    cfg_r = client.post(
        "/api/bot/config",
        json={
            "asset": "BTCUSDT",
            "strategy": "bb_rsi_adx",
            "expiry_min": 5,
            "stake_usd": 15,
            "daily_tp_usd": 60,
            "daily_sl_usd": 35,
            "max_consec_losses": 3,
            "min_payout_pct": 80,
            "cooldown_min": 2,
        },
    )
    assert cfg_r.status_code == 200
    assert cfg_r.json()["config"]["asset"] == "BTCUSDT"

    step_r = client.post("/api/bot/step", json={"fast_demo_cycle": True, "force_offline": True})
    assert step_r.status_code == 200
    assert step_r.json()["result"]["action"] in ("DEMO_FAST_TRADE", "WAIT", "SETTLED")

    assert client.post("/api/bot/start").status_code == 200
    assert client.post("/api/bot/stop").status_code == 200
    assert client.post("/api/bot/reset-daily", json={"reset_demo_balance": True}).status_code == 200

    # Backtest & Math Lab endpoints
    bt_r = client.post(
        "/api/backtest",
        json={"asset": "EURUSDT", "interval": "5m", "candles_count": 500, "strategy": "trend_pullback", "force_offline": True},
    )
    assert bt_r.status_code == 200
    assert len(bt_r.json()["strategy_comparison"]) == 5

    math_r = client.post(
        "/api/math-lab",
        json={"payout_pct": 85, "assumed_win_rate_pct": 57, "capital_usd": 1000, "base_stake_usd": 10, "martingale_multiplier": 2.2},
    )
    assert math_r.status_code == 200
    assert math_r.json()["summary"]["break_even_win_rate_pct"] == pytest.approx(54.05, abs=0.01)

    # Journal + CSV/JSON export
    j_r = client.get("/api/journal")
    assert j_r.status_code == 200
    assert j_r.json()["summary"]["total_trades"] >= 1
    first_tid = j_r.json()["trades"][0]["id"]

    csv_r = client.get("/api/export/trades.csv")
    assert csv_r.status_code == 200
    assert "Timestamp_ICT" in csv_r.text

    json_r = client.get("/api/export/trades.json")
    assert json_r.status_code == 200
    assert json_r.json()["version"] == "1.0.0"

    assert client.delete(f"/api/journal/{first_tid}").status_code == 200
    assert client.delete(f"/api/journal/{first_tid}").status_code == 404

    # Strict Pydantic NaN / Infinity rejection -> MUST return clean HTTP 422 (ZERO HTTP 500s!)
    for endpoint, raw_body in (
        ("/api/bot/config", '{"stake_usd":NaN}'),
        ("/api/backtest", '{"asset":"EURUSDT","stake_usd":Infinity}'),
        ("/api/math-lab", '{"payout_pct":NaN}'),
    ):
        resp = client.post(endpoint, content=raw_body, headers={"Content-Type": "application/json"})
        assert resp.status_code == 422

    # Invalid asset / strategy -> clean HTTP 400
    assert client.post("/api/backtest", json={"asset": "HACKCOIN", "strategy": "trend_pullback"}).status_code == 400
    assert client.post("/api/bot/config", json={"strategy": "invalid_strat"}).status_code == 400
    assert client.post("/api/iq/switch-account", json={"account_type": "REAL", "confirm_phrase": "wrong"}).status_code == 400


# ------------------------------------------------------------------
# 9. Windows Packaging Hardening, Launcher & Frontend Chart Contracts
# ------------------------------------------------------------------
def test_windows_packaging_launcher_and_frontend_contracts(monkeypatch: pytest.MonkeyPatch) -> None:
    assert APP_VERSION == "1.0.0"
    assert launcher.APP_VERSION == "1.0.0"
    assert build_exe.APP_VERSION == "1.0.0"

    # Strict loopback-only 127.0.0.1 bind & port range 8050..8065
    assert launcher.BIND_HOST == "127.0.0.1"
    assert launcher.DEFAULT_PORT_START == 8050
    assert launcher.DEFAULT_PORT_END == 8065
    args = launcher.parse_args(["--no-browser", "--port", "8055"])
    assert args.no_browser is True and args.port == 8055

    # Port picker skips occupied port cleanly
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        busy_port = s.getsockname()[1]
        s.listen(1)
        chosen = pick_available_port("127.0.0.1", preferred_port=busy_port, fallback_end=busy_port + 5)
        assert busy_port < chosen <= busy_port + 5

    # certifi SSL env
    monkeypatch.delenv("SSL_CERT_FILE", raising=False)
    monkeypatch.delenv("REQUESTS_CA_BUNDLE", raising=False)
    ca_path = launcher._configure_ssl_certs()
    assert ca_path is not None and Path(ca_path).exists()
    assert os.environ.get("SSL_CERT_FILE") == ca_path

    # None stdout/stderr guard
    orig_out, orig_err = sys.stdout, sys.stderr
    try:
        monkeypatch.setattr(sys, "stdout", None)
        monkeypatch.setattr(sys, "stderr", None)
        launcher._configure_console_utf8()
        assert sys.stdout is not None and sys.stderr is not None
    finally:
        if sys.stdout not in (None, orig_out):
            sys.stdout.close()
        if sys.stderr not in (None, orig_err):
            sys.stderr.close()
        sys.stdout, sys.stderr = orig_out, orig_err

    repo_root = Path(__file__).resolve().parent.parent

    # app.manifest XML validity
    manifest_xml = (repo_root / "app.manifest").read_text(encoding="utf-8")
    root = ET.fromstring(manifest_xml)
    assert root.tag.endswith("assembly")
    assert 'level="asInvoker"' in manifest_xml
    assert "{8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a}" in manifest_xml
    assert "PerMonitorV2" in manifest_xml
    assert 'version="1.0.0.0"' in manifest_xml

    # version_info.txt PE spec
    ver_text = (repo_root / "version_info.txt").read_text(encoding="utf-8")
    assert "filevers=(1, 0, 0, 0)" in ver_text
    assert "Stupid Bot (@nutthawut10)" in ver_text
    assert "StupidBot_IQ_AutoGuard_v1.0.0.exe" in ver_text

    # build_exe.py Drive D staging (NEVER Drive C!) + --noupx + certifi + manifest + version-file + icon
    assert str(build_exe.DEFAULT_DIST_DIR).startswith(r"D:\stupidbot-render\exe_build\iq_autoguard")
    assert str(build_exe.DEFAULT_WORK_DIR).startswith(r"D:\stupidbot-render\exe_build\iq_autoguard")
    cmd_one = build_exe._base_pyinstaller_cmd(build_exe.DEFAULT_DIST_DIR, build_exe.DEFAULT_WORK_DIR, onefile=True)
    cmd_dir = build_exe._base_pyinstaller_cmd(build_exe.DEFAULT_DIST_DIR, build_exe.DEFAULT_WORK_DIR, onefile=False)
    for cmd in (cmd_one, cmd_dir):
        assert "--noupx" in cmd
        assert "--manifest" in cmd
        assert "--version-file" in cmd
        assert "--icon" in cmd
        assert "--collect-data" in cmd
        assert "certifi" in cmd
    assert "--onefile" in cmd_one and "--onedir" in cmd_dir

    # Frontend signature orange palette, security helpers & all 8 data-labeled ECharts
    css_text = (repo_root / "static" / "styles.css").read_text(encoding="utf-8")
    assert "#EA580C" in css_text and "#FAF9F7" in css_text
    js_text = (repo_root / "static" / "app.js").read_text(encoding="utf-8")
    assert "function escapeHtml(" in js_text
    assert "function parseNumOrDefault(" in js_text
    assert "endLabel:" in js_text
    assert "markPoint:" in js_text
    assert 'moveOverlap: "shiftY"' in js_text
    for chart_id in (
        "chartLiveSignal",
        "chartDailyGauge",
        "chartBtEquity",
        "chartBtStrategyBar",
        "chartBtDonut",
        "chartBtHeatmap",
        "chartMathBreakEven",
        "chartMathMartingale",
    ):
        assert chart_id in js_text
