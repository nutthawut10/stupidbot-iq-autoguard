"""
StupidBot IQ Auto-Guard v1.0.0 — Strict Pydantic v2 Request Models.

Enforces `ConfigDict(allow_inf_nan=False)` across every model so NaN / Infinity
inputs are rejected cleanly with HTTP 422 (zero HTTP 500s).
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class BotConfigRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="ignore")

    asset: Optional[str] = Field(default=None, min_length=2, max_length=24)
    strategy: Optional[str] = Field(default=None, min_length=2, max_length=32)
    expiry_min: Optional[int] = Field(default=None, ge=1, le=5)
    stake_usd: Optional[float] = Field(default=None, ge=1.0, le=500.0)
    daily_tp_usd: Optional[float] = Field(default=None, ge=5.0, le=50000.0)
    daily_sl_usd: Optional[float] = Field(default=None, ge=5.0, le=50000.0)
    max_consec_losses: Optional[int] = Field(default=None, ge=1, le=10)
    min_payout_pct: Optional[float] = Field(default=None, ge=60.0, le=95.0)
    cooldown_min: Optional[int] = Field(default=None, ge=1, le=15)
    demo_payout_override: Optional[float] = Field(default=None, ge=50.0, le=98.0)
    clear_demo_payout_override: bool = Field(default=False)


class BotStepRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="ignore")

    fast_demo_cycle: bool = Field(default=True)
    force_offline: bool = Field(default=False)


class ResetDailyRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="ignore")

    reset_demo_balance: bool = Field(default=False)


class IQConnectRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="ignore")

    email: str = Field(..., min_length=4, max_length=160)
    password: str = Field(..., min_length=4, max_length=160)


class IQSwitchAccountRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="ignore")

    account_type: Literal["PRACTICE", "REAL"] = Field(default="PRACTICE")
    confirm_phrase: str = Field(default="", max_length=64)


class BacktestRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="ignore")

    asset: str = Field(default="BTCUSDT", min_length=2, max_length=24)
    interval: Literal["1m", "5m", "15m"] = Field(default="5m")
    candles_count: int = Field(default=750, ge=500, le=1000)
    strategy: str = Field(default="trend_pullback", min_length=2, max_length=32)
    expiry_min: int = Field(default=5, ge=1, le=15)
    starting_balance_usd: float = Field(default=1000.0, gt=0.0, le=1_000_000.0)
    stake_usd: float = Field(default=10.0, ge=1.0, le=500.0)
    payout_pct: float = Field(default=85.0, ge=50.0, le=98.0)
    min_payout_pct: float = Field(default=80.0, ge=50.0, le=95.0)
    daily_tp_usd: float = Field(default=50.0, ge=5.0, le=50000.0)
    daily_sl_usd: float = Field(default=30.0, ge=5.0, le=50000.0)
    max_consec_losses: int = Field(default=3, ge=1, le=10)
    cooldown_min: int = Field(default=5, ge=0, le=60)
    force_offline: bool = Field(default=False)


class MathLabRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="ignore")

    payout_pct: float = Field(default=85.0, ge=50.0, le=99.0)
    assumed_win_rate_pct: float = Field(default=57.0, ge=1.0, le=99.0)
    capital_usd: float = Field(default=1000.0, gt=0.0, le=10_000_000.0)
    base_stake_usd: float = Field(default=10.0, ge=1.0, le=50000.0)
    martingale_multiplier: float = Field(default=2.2, ge=1.5, le=3.5)
    losing_streak: int = Field(default=6, ge=1, le=10)
    trades_horizon: int = Field(default=100, ge=10, le=1000)
