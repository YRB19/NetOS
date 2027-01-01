"""Fixed trial settings: the operator-selected limits on a local receipt clock.

Two things differ from the strict lane, both named in every record: the book time is the
local arrival time, and records are sealed with a local key instead of operator authority.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from research.intraday_screen import ScreenPlan
from research.orb15 import Orb15Spec
from risk_execution.broker.adapters.paper_internal import InternalPaperConfig, PaperAssumptions
from risk_execution.broker.quote_policy import TRIAL_RECEIPT_BASIS, ExecutionQuotePolicy
from risk_execution.risk_engine.config import RiskConfig
from risk_execution.sizing.sizer import SizingConfig
from shared.costs.models import TradeType

IST = ZoneInfo("Asia/Kolkata")
LABEL = "TRIAL_PAPER_LOCAL_RECEIPT_CLOCK"
VENUE = "NSE"
SOURCE = "UPSTOX_V3"


@dataclass(frozen=True)
class Stock:
    symbol: str
    key: str
    tick_size: Decimal

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[A-Z0-9]{1,20}", self.symbol):
            raise ValueError("stock symbol must be capital letters and digits")
        if not re.fullmatch(r"NSE_EQ\|INE[A-Z0-9]{9}", self.key):
            raise ValueError("stock key must be an NSE share")
        if not Decimal("0.01") <= self.tick_size <= 10:
            raise ValueError("stock tick size is out of range")


TEST_STOCK = Stock("SUNPHARMA", "NSE_EQ|INE044A01036", Decimal("0.10"))


@dataclass(frozen=True)
class TrialConfig:
    session_date: date
    stock: Stock = TEST_STOCK
    max_shares: int = 2
    daily_loss_limit: Decimal = Decimal("200")
    max_signal_delay: timedelta = timedelta(seconds=3)
    # A finished candle is used once unchanged for bar_settle, or at the bar_wait deadline.
    bar_settle: timedelta = timedelta(seconds=2)
    bar_wait: timedelta = timedelta(seconds=55)
    exit_retry: timedelta = timedelta(seconds=20)
    capital: Decimal = Decimal("10000")
    position_fraction: Decimal = Decimal("0.5")
    cash_reserve: Decimal = Decimal("200")
    loss_budget: Decimal = Decimal("100")
    # How long a buy waits for the AI's opinion. Zero means the fixed rule decides alone.
    ai_wait: timedelta = timedelta(0)

    def at(self, hour: int, minute: int, second: int = 0) -> datetime:
        local = datetime.combine(self.session_date, time(hour, minute, second), IST)
        return local.astimezone(UTC)

    @property
    def session_open(self) -> datetime:
        return self.at(9, 15)

    @property
    def last_signal_close(self) -> datetime:
        return self.at(11, 0)

    @property
    def entry_cutoff(self) -> datetime:
        return self.at(11, 0, 15) + self.ai_wait

    @property
    def liquidate_at(self) -> datetime:
        return self.at(15, 5)

    @property
    def flat_by(self) -> datetime:
        return self.at(15, 10)

    @property
    def continuous_close(self) -> datetime:
        return self.at(15, 15)

    @property
    def account(self) -> str:
        return f"trial-paper-{self.stock.symbol.lower()}-{self.session_date:%Y%m%d}"

    def spec(self) -> Orb15Spec:
        spec = Orb15Spec(
            self.stock.symbol,
            SOURCE,
            self.last_signal_close,
            ScreenPlan(
                capital=self.capital,
                position_fraction=self.position_fraction,
                cash_reserve=self.cash_reserve,
                modelled_loss_budget=self.loss_budget,
                target_multiple=Decimal("2"),
                sizing_slippage_bps=Decimal("10"),
                scenario_slippage_bps=tuple(Decimal(x) for x in ("0", "5", "10", "25")),
                tick_size=self.stock.tick_size,
                delivery_lag_seconds=int(self.bar_wait.total_seconds()),
                cost_schedule_version="india-equity-v3-2026-12-upstox",
            ),
        )
        problems = spec.errors(self.session_open)
        if problems:
            raise ValueError("; ".join(problems))
        return spec

    def broker(self) -> InternalPaperConfig:
        return InternalPaperConfig(
            self.account,
            self.spec().plan.capital,
            PaperAssumptions(
                version_id=f"{self.stock.symbol.lower()}-trial-uncalibrated-v1",
                latency_seconds=Decimal("1"),
                extra_slippage_bps=Decimal("10"),
                max_participation=Decimal("0.1"),
                order_ttl_seconds=Decimal("30"),
                notes="Paper assumptions; not calibrated to real fills.",
            ),
            TradeType.INTRADAY,
            ExecutionQuotePolicy(
                f"{self.stock.symbol.lower()}-trial-receipt-clock-v1",
                frozenset({self.stock.symbol}),
                frozenset({VENUE}),
                frozenset({TRIAL_RECEIPT_BASIS}),
                max_receive_age=timedelta(seconds=2),
                max_book_age=timedelta(seconds=2),
                max_book_delivery_lag=timedelta(seconds=2),
                max_ltp_age=timedelta(seconds=30),
            ),
        )

    def risk(self) -> RiskConfig:
        return RiskConfig(
            label=f"{self.stock.symbol.lower()}-trial-v1",
            effective_from=self.at(9, 0),
            max_position_fraction=self.position_fraction,
            max_gross_exposure_fraction=self.position_fraction,
            max_leverage=Decimal("1"),
            max_drawdown_fraction=Decimal("1"),
            order_rate_window_seconds=60,
            max_orders_per_window=4,
            permitted_account_scope=self.account,
            allow_exit_of_removed_instruments=True,
        )

    def sizing(self) -> SizingConfig:
        return SizingConfig(f"{self.stock.symbol.lower()}-trial-v1", Decimal("0.02"), Decimal("0"))

    def payload(self) -> dict:
        broker = self.broker()
        assert broker.quote_policy is not None
        return {
            "label": LABEL,
            "session_date": self.session_date.isoformat(),
            "instrument_key": self.stock.key,
            "spec": self.spec().payload(),
            "initial_cash": broker.initial_cash_inr,
            "assumptions": broker.assumptions.payload(),
            "quote_policy": broker.quote_policy.payload(),
            "risk": self.risk().payload(),
            "sizing": self.sizing().payload(),
            "max_shares": self.max_shares,
            "daily_loss_limit": self.daily_loss_limit,
            "max_signal_delay_seconds": self.max_signal_delay.total_seconds(),
            "bar_settle_seconds": self.bar_settle.total_seconds(),
            "bar_wait_seconds": self.bar_wait.total_seconds(),
            "exit_retry_seconds": self.exit_retry.total_seconds(),
            "ai_wait_seconds": self.ai_wait.total_seconds(),
            "entry_cutoff": self.entry_cutoff,
            "liquidate_at": self.liquidate_at,
            "flat_by": self.flat_by,
        }


@dataclass(frozen=True)
class BookConfig:
    """Several stocks sharing the operator's one account and one daily loss stop.

    The 10,000 rupees are cut into equal slots. Many stocks are watched and the first
    `max_buys` that qualify are bought, so no more than the account can ever be spent.
    """

    session_date: date
    stocks: tuple[Stock, ...]
    max_buys: int = 10
    capital: Decimal = Decimal("10000")
    daily_loss_limit: Decimal = Decimal("200")
    max_shares: int = 2  # of each stock
    ai: bool = True
    review_every: timedelta = timedelta(minutes=10)

    def __post_init__(self) -> None:
        if not self.max_buys <= len(self.stocks) <= 60 or self.max_buys < 1:
            raise ValueError("watch at least as many stocks as may be bought, and 60 at most")
        if type(self.max_shares) is not int or self.max_shares < 1:
            raise ValueError("max_shares must be a whole number of at least one")
        if not 0 < self.daily_loss_limit <= self.capital / 20:
            raise ValueError("the daily loss stop must be above zero and at most 5% of the account")
        for name in ("symbol", "key"):
            if len({getattr(s, name) for s in self.stocks}) != len(self.stocks):
                raise ValueError(f"the same stock {name} appears twice")

    def slot(self, stock: Stock) -> TrialConfig:
        share = self.capital / self.max_buys
        return TrialConfig(
            self.session_date,
            stock,
            max_shares=self.max_shares,
            daily_loss_limit=self.daily_loss_limit,
            capital=share,
            position_fraction=Decimal("0.98"),
            cash_reserve=share * Decimal("0.02"),
            loss_budget=self.daily_loss_limit / self.max_buys,
            ai_wait=timedelta(seconds=30 if self.ai else 0),
        )

    @property
    def clock(self) -> TrialConfig:
        """Session times, which are the same for every stock."""
        return self.slot(self.stocks[0])

    def at(self, hour: int, minute: int, second: int = 0) -> datetime:
        return self.clock.at(hour, minute, second)

    def payload(self) -> dict:
        return {
            "label": LABEL,
            "max_buys": self.max_buys,
            "capital": self.capital,
            "daily_loss_limit": self.daily_loss_limit,
            "max_shares": self.max_shares,
            "ai": self.ai,
            "review_every_seconds": self.review_every.total_seconds(),
            "stocks": [self.slot(stock).payload() for stock in self.stocks],
        }
