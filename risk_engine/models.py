"""Value types for the risk engine.

Money is Decimal everywhere. Floats are refused at the boundary rather than
silently rounded -- a position-size check that is off by a cent is a bug you
find in production, not in review.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Any, Iterable, Mapping

__all__ = [
    "EQUITY_SYMBOL",
    "GICS_SECTORS",
    "OCC_OPTION",
    "Rule",
    "Side",
    "Violation",
    "ValidationResult",
    "Position",
    "Reservation",
    "PortfolioState",
    "OrderProposal",
    "require_collection",
    "to_money",
]


class Rule(str, Enum):
    """Every mechanised rule in memory/TRADING-STRATEGY.md.

    The enum *is* the contract: a violation names the rule it broke, so a
    refusal is auditable rather than a bare False. Values are stable strings
    because they get written to the ledger.
    """

    PAPER_ACCOUNT_ONLY = "paper_account_only"
    STOCKS_ONLY = "stocks_only"
    MAX_POSITIONS = "max_positions"
    MAX_POSITION_PCT = "max_position_pct"
    MAX_TRADES_PER_WEEK = "max_trades_per_week"
    SUFFICIENT_CASH = "sufficient_cash"
    MAX_DEPLOYMENT_PCT = "max_deployment_pct"
    STOP_REQUIRED = "stop_required"
    STOP_NEVER_LOWERED = "stop_never_lowered"
    STOP_DISTANCE = "stop_distance"
    MAX_SECTOR_POSITIONS = "max_sector_positions"  # v2 rule 3: sector concentration cap
    REENTRY_COOLDOWN = "reentry_cooldown"  # v2 rule 14: no re-entry after a stop-out
    UNIVERSE = "universe"  # v2 rule 9: sector ETFs are not active positions
    COMPOSITION_MANDATE = "composition_mandate"  # v1 rule 14: next new position is a single name


class Side(str, Enum):
    BUY = "buy"
    SELL = "sell"


def to_money(value: object, field_name: str) -> Decimal:
    """Coerce to Decimal, hard-failing on anything lossy or nonsensical.

    Floats are rejected outright rather than converted: accepting 0.1 as
    Decimal('0.1000000000000000055511151231257827021181583404541015625') is
    exactly the silent failure this module exists to prevent.
    """
    if isinstance(value, float):
        raise TypeError(f"{field_name}: float is not accepted for money; pass str/int/Decimal")
    if isinstance(value, bool):
        # bool subclasses int: without this, True is one share.
        raise TypeError(f"{field_name}: bool is not a number")
    if isinstance(value, Decimal):
        candidate = value
    elif isinstance(value, (int, str)):
        try:
            candidate = Decimal(value)
        except (InvalidOperation, ValueError) as exc:
            raise ValueError(f"{field_name}: not a valid decimal: {value!r}") from exc
    else:
        raise TypeError(f"{field_name}: unsupported type {type(value).__name__}")
    if not candidate.is_finite():
        raise ValueError(f"{field_name}: must be finite, got {candidate}")
    return candidate


def require_collection(value: object, name: str) -> tuple[Any, ...]:
    """A collection of records, as a tuple, or a TypeError.

    A string iterates as its characters and a mapping as its keys, so either
    would be read as a garbled collection or, when empty, as an empty one: a
    book with no positions, a week with no trades. Both are refused, as is
    anything that is not iterable at all.
    """
    if isinstance(value, (str, bytes, bytearray, Mapping)) or not isinstance(value, Iterable):
        raise TypeError(f"{name} must be a collection, got {type(value).__name__}")
    return tuple(value)


@dataclass(frozen=True)
class Violation:
    rule: Rule
    detail: str

    def __str__(self) -> str:  # pragma: no cover - trivial
        return f"{self.rule.value}: {self.detail}"


@dataclass(frozen=True)
class ValidationResult:
    """The engine's verdict. Falsy when the order must not be sent.

    `waived` holds what a caller-supplied waiver excused (rule 14's
    composition waiver is the only one), each detail carrying the reason, so
    an approval says what it was approved despite.
    """

    violations: tuple[Violation, ...] = ()
    waived: tuple[Violation, ...] = ()

    @property
    def approved(self) -> bool:
        return not self.violations

    def __bool__(self) -> bool:
        return self.approved

    def broke(self, rule: Rule) -> bool:
        return any(v.rule is rule for v in self.violations)

    def reasons(self) -> list[str]:
        return [str(v) for v in self.violations]

    def waivers(self) -> list[str]:
        return [str(v) for v in self.waived]


# OCC option symbol, e.g. AAPL260116C00150000. Rule 1 is "NO OPTIONS -- ever",
# so this is a shape check on the symbol itself, not a lookup.
OCC_OPTION = re.compile(r"^[A-Z]{1,6}\d{6}[CP]\d{8}$")
# An equity ticker, ASCII only. A share class is written with a dot, as the
# broker writes it (BRK.B); BRK-B is refused rather than read as a second name.
EQUITY_SYMBOL = re.compile(r"^[A-Z][A-Z0-9]*(?:[.][A-Z0-9]+)?$")

# The eleven GICS sectors. A sector is compared by exact name (the v2 sector
# cap counts by it), so a misspelt one is refused rather than counted apart.
GICS_SECTORS = frozenset(
    {
        "Communication Services",
        "Consumer Discretionary",
        "Consumer Staples",
        "Energy",
        "Financials",
        "Health Care",
        "Industrials",
        "Information Technology",
        "Materials",
        "Real Estate",
        "Utilities",
    }
)

# How far a position's market_value may sit from qty x current_price, when
# the broker's price is given: rounding to the cent, no more.
MARK_TOLERANCE = Decimal("0.005")


@dataclass(frozen=True)
class Position:
    """A long holding, as the broker reports it.

    The book is long only and cash only (rule 13), so a holding has positive
    shares and a positive value. A short (negative qty), an empty row, or a
    value whose sign contradicts the shares is refused: each would subtract
    from exposure and could turn a size or deployment refusal into an approval.
    The symbol must be an equity ticker, or the holding would hide from the
    lookup that sizes a buy of the same name. When the broker's price is given,
    the value must be the shares at that price.
    """

    symbol: str
    qty: Decimal
    market_value: Decimal
    # GICS sector as recorded in the decision record. Optional under v1; a
    # version with a sector cap refuses to count a position that lacks it.
    sector: str | None = None
    # The broker's per-share price (Alpaca `current_price`), when known.
    current_price: Decimal | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "symbol", _held_symbol(self.symbol, "Position"))
        object.__setattr__(self, "sector", _clean_sector(self.sector))
        object.__setattr__(self, "qty", to_money(self.qty, "Position.qty"))
        object.__setattr__(
            self, "market_value", to_money(self.market_value, "Position.market_value")
        )
        if self.qty <= 0:
            raise ValueError(
                f"Position {self.symbol}: qty must be positive (long-only, cash-only book), "
                f"got {self.qty}"
            )
        if self.market_value <= 0:
            raise ValueError(
                f"Position {self.symbol}: market_value must be positive for {self.qty} shares "
                f"held, got {self.market_value}"
            )
        if self.current_price is not None:
            price = to_money(self.current_price, "Position.current_price")
            object.__setattr__(self, "current_price", price)
            if abs(self.market_value - self.qty * price) > MARK_TOLERANCE:
                raise ValueError(
                    f"Position {self.symbol}: market_value {self.market_value} is not "
                    f"{self.qty} shares at {price}"
                )

    @property
    def mark(self) -> Decimal:
        """The broker's per-share mark: market_value / qty."""
        return self.market_value / self.qty

    @classmethod
    def from_broker(cls, row: object, sector: str | None = None) -> Position:
        """A broker position row (Alpaca `/v2/positions`), every field the
        engine reads required. `side` must be "long": a short reported with a
        positive qty and value would otherwise pass as a holding (ADR 0017)."""
        if not isinstance(row, Mapping):
            raise TypeError(f"position row must be an object, got {type(row).__name__}")
        missing = [
            k
            for k in ("symbol", "side", "qty", "market_value", "current_price")
            if row.get(k) in (None, "")
        ]
        if missing:
            raise ValueError(f"position {row.get('symbol')!r} missing {missing}")
        if row["side"] != "long":
            raise ValueError(
                f"Position {row['symbol']}: side must be 'long' (long-only, cash-only book), "
                f"got {row['side']!r}"
            )
        return cls(
            row["symbol"],
            to_money(str(row["qty"]), "Position.qty"),
            to_money(str(row["market_value"]), "Position.market_value"),
            sector,
            to_money(str(row["current_price"]), "Position.current_price"),
        )


@dataclass(frozen=True)
class Reservation:
    """Capacity an unfinished entry intent holds until the broker shows it.

    Derived by the caller from a non-terminal entry intent (ADR 0010 §6):
    `qty` is the still-unfilled quantity and `price` the price that intent was
    validated at. The engine counts it against rules 2, 3, 8 and 13.
    """

    intent_id: str
    symbol: str
    qty: Decimal
    price: Decimal
    sector: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.intent_id, str):
            raise TypeError(
                f"Reservation.intent_id must be a string, got {type(self.intent_id).__name__}"
            )
        if not self.intent_id.strip():
            raise ValueError("Reservation.intent_id must not be empty")
        object.__setattr__(self, "symbol", _held_symbol(self.symbol, "Reservation"))
        object.__setattr__(self, "sector", _clean_sector(self.sector))
        object.__setattr__(self, "qty", to_money(self.qty, "Reservation.qty"))
        object.__setattr__(self, "price", to_money(self.price, "Reservation.price"))
        if self.qty <= 0 or self.qty != self.qty.to_integral_value():
            raise ValueError(f"Reservation.qty must be positive whole shares, got {self.qty}")
        if self.price <= 0:
            raise ValueError(f"Reservation.price must be positive, got {self.price}")

    @property
    def notional(self) -> Decimal:
        return self.qty * self.price


# How far broker equity may sit from cash plus the positions' market value
# before the snapshot is refused as self-contradictory. The broker reports the
# identity exactly (account and positions read together, 2026-12-08); the slack
# covers a price tick between the two reads and replay inputs rebuilt from logs
# (worst recorded: 0.92%). Inside it the engine sizes on the lower figure.
EQUITY_IDENTITY_TOLERANCE_PCT = Decimal("1")


@dataclass(frozen=True)
class PortfolioState:
    """A snapshot of the account, as read from the broker.

    `is_paper` is not defaulted on purpose. A caller that forgets to say which
    account this is must fail loudly rather than inherit a convenient default.
    `reservations` is not defaulted for the same reason: they are the one part
    that is not broker fact, and a buy decision that forgot them would permit
    capacity another intent already holds (ADR 0010 §6). Pass () when none.

    The numbers must agree with each other (ADR 0017): cash is never negative
    (no margin debit), and equity is cash plus the positions' market value,
    within EQUITY_IDENTITY_TOLERANCE_PCT. A snapshot that contradicts itself
    is refused; the engine cannot know which figure is the wrong one.
    """

    equity: Decimal
    cash: Decimal
    is_paper: bool
    reservations: tuple[Reservation, ...]
    positions: tuple[Position, ...] = ()
    trades_this_week: int = 0
    # Symbols inside a re-entry cooldown (v2 rule 14), computed by the caller
    # from the fill-based blotter with the active version's window.
    cooldown_symbols: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        object.__setattr__(self, "equity", to_money(self.equity, "PortfolioState.equity"))
        object.__setattr__(self, "cash", to_money(self.cash, "PortfolioState.cash"))
        if not isinstance(self.is_paper, bool):
            raise TypeError("PortfolioState.is_paper must be an explicit bool")
        if self.equity <= 0:
            raise ValueError(f"PortfolioState.equity must be positive, got {self.equity}")
        if self.cash < 0:
            raise ValueError(
                f"PortfolioState.cash must not be negative (rule 13: cash only), got {self.cash}"
            )
        if isinstance(self.trades_this_week, bool):
            raise TypeError("PortfolioState.trades_this_week: bool is not a number")
        if not isinstance(self.trades_this_week, int) or self.trades_this_week < 0:
            raise ValueError("PortfolioState.trades_this_week must be a non-negative int")
        positions = require_collection(self.positions, "PortfolioState.positions")
        for p in positions:
            if not isinstance(p, Position):
                raise TypeError(
                    f"PortfolioState.positions holds a {type(p).__name__}, not a Position"
                )
        held = [p.symbol for p in positions]
        twice = sorted({s for s in held if held.count(s) > 1})
        if twice:
            # position_for() would see only the first row and understate the holding.
            raise ValueError(f"PortfolioState.positions: {', '.join(twice)} held more than once")
        object.__setattr__(self, "positions", positions)
        reservations = require_collection(self.reservations, "PortfolioState.reservations")
        for r in reservations:
            if not isinstance(r, Reservation):
                raise TypeError(
                    f"PortfolioState.reservations holds a {type(r).__name__}, not a Reservation"
                )
        ids = [r.intent_id for r in reservations]
        duplicates = sorted({i for i in ids if ids.count(i) > 1})
        if duplicates:
            raise ValueError(
                f"PortfolioState.reservations: intent {', '.join(duplicates)} reserves more than once"
            )
        object.__setattr__(self, "reservations", reservations)
        # A bare "AAPL" would otherwise become {"A", "P", "L"} and lose the refusal.
        cooldown = require_collection(self.cooldown_symbols, "PortfolioState.cooldown_symbols")
        object.__setattr__(
            self, "cooldown_symbols", frozenset(_held_symbol(s, "cooldown") for s in cooldown)
        )
        implied = self.cash + self.deployed_value
        if abs(implied - self.equity) > self.equity * EQUITY_IDENTITY_TOLERANCE_PCT / 100:
            raise ValueError(
                f"PortfolioState: equity {self.equity} is not cash {self.cash} plus positions "
                f"{self.deployed_value} (= {implied}) within {EQUITY_IDENTITY_TOLERANCE_PCT}%"
            )

    def position_for(self, symbol: str) -> Position | None:
        target = _clean_symbol(symbol)
        return next((p for p in self.positions if p.symbol == target), None)

    @property
    def deployed_value(self) -> Decimal:
        return sum((p.market_value for p in self.positions), Decimal(0))

    @property
    def sizing_equity(self) -> Decimal:
        """The equity percentage limits are measured against: the lower of the
        broker's figure and cash plus positions, so the identity's tolerance
        can only tighten a limit, never loosen it."""
        return min(self.equity, self.cash + self.deployed_value)


@dataclass(frozen=True)
class OrderProposal:
    """A trade the model wants to make. Untrusted input by definition."""

    symbol: str
    qty: Decimal
    side: Side
    price: Decimal
    stop_price: Decimal | None = None
    trail_percent: Decimal | None = None
    sector: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict, compare=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "symbol", _clean_symbol(self.symbol))
        object.__setattr__(self, "sector", _clean_sector(self.sector))
        object.__setattr__(self, "side", Side(self.side))
        object.__setattr__(self, "qty", to_money(self.qty, "OrderProposal.qty"))
        object.__setattr__(self, "price", to_money(self.price, "OrderProposal.price"))
        if self.qty <= 0:
            raise ValueError(f"OrderProposal.qty must be positive, got {self.qty}")
        if self.qty != self.qty.to_integral_value():
            raise ValueError(f"OrderProposal.qty must be whole shares, got {self.qty}")
        if self.price <= 0:
            raise ValueError(f"OrderProposal.price must be positive, got {self.price}")
        if self.stop_price is not None:
            object.__setattr__(
                self, "stop_price", to_money(self.stop_price, "OrderProposal.stop_price")
            )
            if self.stop_price <= 0:
                raise ValueError(
                    f"OrderProposal.stop_price must be positive, got {self.stop_price}"
                )
        if self.trail_percent is not None:
            object.__setattr__(
                self,
                "trail_percent",
                to_money(self.trail_percent, "OrderProposal.trail_percent"),
            )
            if not 0 < self.trail_percent < 100:
                raise ValueError(
                    f"OrderProposal.trail_percent must be in (0, 100), got {self.trail_percent}"
                )

    @property
    def notional(self) -> Decimal:
        return self.qty * self.price


def _clean_symbol(symbol: object) -> str:
    if not isinstance(symbol, str):
        raise TypeError(f"symbol must be a string, got {type(symbol).__name__}")
    cleaned = symbol.strip().upper()
    if not cleaned:
        raise ValueError("symbol must not be empty")
    return cleaned


def _held_symbol(symbol: object, owner: str) -> str:
    """A symbol the book holds or reserves: an equity ticker, or a ValueError.

    A proposal's symbol is judged by rule 1 (a refusal); a held one that is not
    a ticker (an option, a zero-width or non-ASCII character) would hide from
    position_for() and drop out of the sizing of a buy of the real name.
    """
    cleaned = _clean_symbol(symbol)
    if OCC_OPTION.match(cleaned) or not EQUITY_SYMBOL.fullmatch(cleaned):
        raise ValueError(f"{owner} symbol {cleaned!r} is not an equity ticker")
    return cleaned


def _clean_sector(sector: object) -> str | None:
    if sector is None:
        return None
    if not isinstance(sector, str):
        raise TypeError(f"sector must be a string or None, got {type(sector).__name__}")
    cleaned = sector.strip()
    if not cleaned:
        raise ValueError("sector must not be empty; use None when unknown")
    if cleaned not in GICS_SECTORS:
        raise ValueError(f"sector {cleaned!r} is not a GICS sector name")
    return cleaned
