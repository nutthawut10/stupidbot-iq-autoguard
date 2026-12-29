"""
StupidBot IQ Auto-Guard v1.0.0 — FastAPI Backend Application.

100% Free & Open-Source (MIT) IQ Option Automated Trading Bot, Hard SL/TP Guard,
Real Historical Backtest Lab, & Break-Even / Martingale Math Suite
by Stupid Bot (@nutthawut10).

Works immediately out-of-the-box in Zero-Login Live Market Simulation (Demo) Mode
using real Binance 1m/5m/15m candles, AND supports real IQ Option accounts
(automatic PRACTICE default + explicit typed confirmation gate for REAL).
"""

from __future__ import annotations

import asyncio
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from app.models import (
    BacktestRequest,
    BotConfigRequest,
    BotStepRequest,
    IQConnectRequest,
    IQSwitchAccountRequest,
    MathLabRequest,
    ResetDailyRequest,
)
from engine.backtester import run_strategy_backtest
from engine.bot_runner import AutoGuardBotRunner
from engine.iq_connector import (
    ASSET_CATALOG,
    REAL_ACCOUNT_CONFIRM_PHRASE,
    SUPPORTED_ASSETS,
    IQConnector,
    normalize_asset,
)
from engine.math_lab import calculate_math_lab
from engine.storage import (
    APP_VERSION,
    BRAND_DIR,
    STATIC_DIR,
    THAILAND_TZ,
    IQAutoGuardStorage,
    scrub_sensitive_text,
)
from engine.strategies import STRATEGIES_META, STRATEGY_KEYS, normalize_strategy


class IQAutoGuardAppState:
    def __init__(
        self,
        db_path: Optional[Path | str] = None,
        prefer_offline: bool = False,
    ) -> None:
        self.storage = IQAutoGuardStorage(db_path=db_path)
        self.connector = IQConnector(prefer_offline=prefer_offline)
        self.bot = AutoGuardBotRunner(self.connector, self.storage)


def create_app(
    db_path: Optional[Path | str] = None,
    prefer_offline: Optional[bool] = None,
) -> FastAPI:
    offline_env = os.getenv("STUPIDBOT_OFFLINE", "0").strip().lower() in ("1", "true", "yes")
    use_offline = offline_env if prefer_offline is None else bool(prefer_offline)

    state = IQAutoGuardAppState(db_path=db_path, prefer_offline=use_offline)

    app = FastAPI(
        title="StupidBot IQ Auto-Guard",
        version=APP_VERSION,
        description="100% Free Open-Source (MIT) IQ Option Auto-Bot, Hard SL/TP Guard & Backtest Lab by Stupid Bot (@nutthawut10)",
    )
    app.state.iq_state = state

    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=r"^https?://(127\.0\.0\.1|localhost)(:\d+)?$",
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        clean_errors = []
        for err in exc.errors():
            loc = ".".join(str(x) for x in err.get("loc", []))
            clean_errors.append(
                {
                    "field": loc,
                    "message": scrub_sensitive_text(str(err.get("msg", "Invalid input value"))),
                    "type": str(err.get("type", "validation_error")),
                }
            )
        return JSONResponse(
            status_code=422,
            content={
                "error": "Validation Error",
                "message": "ข้อมูลพารามิเตอร์ไม่ถูกต้อง กรุณาตรวจสอบค่าตัวเลข (ห้ามส่ง NaN, Infinity หรือค่านอกช่วงที่กำหนด)",
                "details": clean_errors,
            },
        )

    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
        return JSONResponse(
            status_code=400,
            content={
                "error": "Bad Request",
                "detail": scrub_sensitive_text(str(exc)),
            },
        )

    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    if BRAND_DIR.exists():
        app.mount("/brand", StaticFiles(directory=str(BRAND_DIR)), name="brand")

    def _validate_asset(raw: str) -> str:
        try:
            return normalize_asset(raw)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    def _validate_strategy(raw: str) -> str:
        try:
            return normalize_strategy(raw)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    # ------------------------------------------------------------------
    # Dashboard & Health
    # ------------------------------------------------------------------
    @app.get("/", include_in_schema=False)
    async def serve_dashboard() -> FileResponse:
        index_path = STATIC_DIR / "index.html"
        if not index_path.exists():
            raise HTTPException(status_code=404, detail="Dashboard index.html not found.")
        return FileResponse(
            str(index_path),
            media_type="text/html; charset=utf-8",
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
        )

    @app.get("/api/health")
    async def api_health() -> Dict[str, Any]:
        return {
            "status": "ok",
            "app": "StupidBot IQ Auto-Guard",
            "version": APP_VERSION,
            "supported_assets": list(SUPPORTED_ASSETS),
            "strategies": list(STRATEGY_KEYS),
            "mode": state.connector.mode,
            "real_confirm_phrase": REAL_ACCOUNT_CONFIRM_PHRASE,
            "db_path": str(state.storage.db_path),
            "prefer_offline": state.connector.prefer_offline,
            "server_time": datetime.now(THAILAND_TZ).strftime("%Y-%m-%d %H:%M:%S ICT"),
        }

    @app.get("/api/meta")
    async def api_meta() -> Dict[str, Any]:
        return {
            "version": APP_VERSION,
            "assets": list(ASSET_CATALOG.values()),
            "strategies": list(STRATEGIES_META.values()),
            "real_confirm_phrase": REAL_ACCOUNT_CONFIRM_PHRASE,
        }

    @app.get("/api/assets")
    async def api_assets(force_offline: bool = Query(default=False)) -> Dict[str, Any]:
        assets = await asyncio.to_thread(state.connector.list_assets_status, force_offline)
        return {"assets": assets, "mode": state.connector.mode}

    # ------------------------------------------------------------------
    # Tab 1: Auto-Bot & Hard Risk Guard
    # ------------------------------------------------------------------
    @app.get("/api/bot/status")
    async def api_bot_status(force_offline: bool = Query(default=False)) -> Dict[str, Any]:
        return await asyncio.to_thread(state.bot.get_status, force_offline)

    @app.post("/api/bot/config")
    async def api_bot_config(req: BotConfigRequest) -> Dict[str, Any]:
        if req.asset is not None:
            _validate_asset(req.asset)
        if req.strategy is not None:
            _validate_strategy(req.strategy)
        try:
            cfg = await asyncio.to_thread(
                state.bot.update_config,
                asset=req.asset,
                strategy=req.strategy,
                expiry_min=req.expiry_min,
                stake_usd=req.stake_usd,
                daily_tp_usd=req.daily_tp_usd,
                daily_sl_usd=req.daily_sl_usd,
                max_consec_losses=req.max_consec_losses,
                min_payout_pct=req.min_payout_pct,
                cooldown_min=req.cooldown_min,
                demo_payout_override=req.demo_payout_override,
                clear_demo_payout_override=req.clear_demo_payout_override,
            )
            status = await asyncio.to_thread(state.bot.get_status, False)
            return {"config": cfg, "status": status}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/bot/start")
    async def api_bot_start() -> Dict[str, Any]:
        res = await asyncio.to_thread(state.bot.start)
        status = await asyncio.to_thread(state.bot.get_status, False)
        return {"result": res, "status": status}

    @app.post("/api/bot/stop")
    async def api_bot_stop() -> Dict[str, Any]:
        res = await asyncio.to_thread(state.bot.emergency_stop)
        status = await asyncio.to_thread(state.bot.get_status, False)
        return {"result": res, "status": status}

    @app.post("/api/bot/step")
    async def api_bot_step(req: Optional[BotStepRequest] = None) -> Dict[str, Any]:
        body = req if req is not None else BotStepRequest()
        res = await asyncio.to_thread(
            state.bot.step_once,
            fast_demo_cycle=body.fast_demo_cycle,
            force_offline=body.force_offline,
        )
        status = await asyncio.to_thread(state.bot.get_status, body.force_offline)
        return {"result": res, "status": status}

    @app.post("/api/bot/reset-daily")
    async def api_bot_reset_daily(req: Optional[ResetDailyRequest] = None) -> Dict[str, Any]:
        body = req if req is not None else ResetDailyRequest()
        res = await asyncio.to_thread(state.bot.reset_daily_guard, body.reset_demo_balance)
        status = await asyncio.to_thread(state.bot.get_status, False)
        return {"result": res, "status": status}

    # ------------------------------------------------------------------
    # Real IQ Option Connection & Safe Account Switch
    # ------------------------------------------------------------------
    @app.post("/api/iq/connect")
    async def api_iq_connect(req: IQConnectRequest) -> Dict[str, Any]:
        try:
            res = await asyncio.to_thread(state.connector.connect_iq, req.email, req.password)
            if not res.get("ok"):
                return JSONResponse(status_code=401, content=res)
            status = await asyncio.to_thread(state.bot.get_status, False)
            return {"connection_result": res, "status": status}
        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail=scrub_sensitive_text(str(exc), extra_secrets=[req.password]),
            ) from None

    @app.post("/api/iq/switch-account")
    async def api_iq_switch_account(req: IQSwitchAccountRequest) -> Dict[str, Any]:
        try:
            conn_info = await asyncio.to_thread(
                state.connector.switch_account_type,
                req.account_type,
                req.confirm_phrase,
            )
            status = await asyncio.to_thread(state.bot.get_status, False)
            return {"connection": conn_info, "status": status}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=502, detail=scrub_sensitive_text(str(exc))) from exc

    @app.post("/api/iq/disconnect")
    async def api_iq_disconnect() -> Dict[str, Any]:
        await asyncio.to_thread(state.bot.emergency_stop, "DISCONNECTED")
        conn_info = await asyncio.to_thread(state.connector.disconnect_iq)
        status = await asyncio.to_thread(state.bot.get_status, False)
        return {"connection": conn_info, "status": status}

    # ------------------------------------------------------------------
    # Tab 2: Real Historical Strategy Backtester (async thread)
    # ------------------------------------------------------------------
    @app.post("/api/backtest")
    async def api_backtest(req: BacktestRequest) -> Dict[str, Any]:
        sym = _validate_asset(req.asset)
        strat = _validate_strategy(req.strategy)
        try:
            return await asyncio.to_thread(
                run_strategy_backtest,
                state.connector,
                asset=sym,
                interval=req.interval,
                candles_count=req.candles_count,
                strategy=strat,
                expiry_min=req.expiry_min,
                starting_balance_usd=req.starting_balance_usd,
                stake_usd=req.stake_usd,
                payout_pct=req.payout_pct,
                min_payout_pct=req.min_payout_pct,
                daily_tp_usd=req.daily_tp_usd,
                daily_sl_usd=req.daily_sl_usd,
                max_consec_losses=req.max_consec_losses,
                cooldown_min=req.cooldown_min,
                force_offline=req.force_offline,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    # ------------------------------------------------------------------
    # Tab 3: Break-Even & Martingale Math Lab
    # ------------------------------------------------------------------
    @app.post("/api/math-lab")
    async def api_math_lab(req: MathLabRequest) -> Dict[str, Any]:
        try:
            return await asyncio.to_thread(
                calculate_math_lab,
                payout_pct=req.payout_pct,
                assumed_win_rate_pct=req.assumed_win_rate_pct,
                capital_usd=req.capital_usd,
                base_stake_usd=req.base_stake_usd,
                martingale_multiplier=req.martingale_multiplier,
                losing_streak=req.losing_streak,
                trades_horizon=req.trades_horizon,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    # ------------------------------------------------------------------
    # Tab 4: Persistent SQLite Trade Journal & Formula-Safe Exports
    # ------------------------------------------------------------------
    @app.get("/api/journal")
    async def api_journal(
        strategy: Optional[str] = Query(default=None),
        outcome: Optional[str] = Query(default=None),
        mode: Optional[str] = Query(default=None),
        asset: Optional[str] = Query(default=None),
    ) -> Dict[str, Any]:
        if strategy and strategy.strip().lower() not in ("", "all"):
            _validate_strategy(strategy)
        if outcome and outcome.strip().upper() not in ("", "ALL", "WIN", "LOSS", "TIE", "OPEN"):
            raise HTTPException(status_code=400, detail="Invalid outcome filter.")
        if mode and mode.strip().lower() not in ("", "all", "demo_sim", "iq_practice", "iq_real"):
            raise HTTPException(status_code=400, detail="Invalid mode filter.")
        if asset and asset.strip().upper() not in ("", "ALL"):
            asset = _validate_asset(asset)

        def _load() -> Dict[str, Any]:
            return {
                "summary": state.storage.get_journal_summary(
                    strategy=strategy, outcome=outcome, mode=mode, asset=asset
                ),
                "trades": state.storage.list_trades(
                    strategy=strategy, outcome=outcome, mode=mode, asset=asset, limit=300
                ),
                "sessions": state.storage.list_sessions(limit=30),
            }

        return await asyncio.to_thread(_load)

    @app.delete("/api/journal/{trade_id}")
    async def api_delete_trade(trade_id: int) -> Dict[str, Any]:
        deleted = await asyncio.to_thread(state.storage.delete_trade, trade_id)
        if not deleted:
            raise HTTPException(status_code=404, detail=f"Trade {trade_id} not found.")
        return {
            "deleted": True,
            "id": trade_id,
            "summary": await asyncio.to_thread(state.storage.get_journal_summary),
        }

    @app.get("/api/export/trades.csv")
    async def api_export_trades_csv(
        strategy: Optional[str] = Query(default=None),
        outcome: Optional[str] = Query(default=None),
        mode: Optional[str] = Query(default=None),
    ) -> Response:
        csv_body = await asyncio.to_thread(
            state.storage.export_trades_csv, strategy, outcome, mode
        )
        return Response(
            content=csv_body.encode("utf-8"),
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": 'attachment; filename="stupidbot_iq_autoguard_trades.csv"'
            },
        )

    @app.get("/api/export/trades.json")
    async def api_export_trades_json() -> Response:
        payload = await asyncio.to_thread(state.storage.export_trades_json)
        body = json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False)
        return Response(
            content=body.encode("utf-8"),
            media_type="application/json; charset=utf-8",
            headers={
                "Content-Disposition": 'attachment; filename="stupidbot_iq_autoguard_trades.json"'
            },
        )

    return app


app = create_app()
