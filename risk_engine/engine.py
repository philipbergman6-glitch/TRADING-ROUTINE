"""The validation layer.

Every rule here is mechanised from memory/TRADING-STRATEGY.md. The module is
pure: no network, no database, no clock. That is deliberate -- it means the
rules are exhaustively testable, and it keeps the broker adapter
(scripts/alpaca.sh) *behind* the safety boundary rather than being it.

Rules that are NOT mechanised, and why, are documented in UNMECHANISED below.
Knowing what was deliberately left to human judgment matters as much as what
was automated.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_CEILING, Decimal

from .models import (
    EQUITY_SYMBOL,
    OCC_OPTION,
    OrderProposal,
    PortfolioState,
    Position,
    Reservation,
    Rule,
    Side,
    ValidationResult,
    Violation,
    _clean_symbol,
    to_money,
)
from .versions import SECTOR_ETFS, V1, StrategyParams, is_broad_etf

__all__ = [
    "MAX_POSITIONS",
    "MAX_POSITION_PCT",
    "MAX_TRADES_PER_WEEK",
    "MAX_DEPLOYMENT_PCT",
    "MIN_STOP_DISTANCE_PCT",
    "BASE_TRAIL_PCT",
    "UNMECHANISED",
    "validate_order",
    "validate_stop_change",
    "validate_stop_renewal",
    "validate_stop_placement",
    "required_trail_percent",
    "max_affordable_shares",
]

# --- Limits ------------------------------------------------------------------
# The numbers live in risk_engine/versions.py, one record per strategy
# version. These module constants are the v1 baseline, kept so existing
# callers and tests read unchanged; every function below takes `params`.

MAX_POSITIONS = V1.max_positions  # rule 3: "5-6 positions at a time"
MAX_POSITION_PCT = V1.max_position_pct  # rule 3: "max 20% each"
MAX_TRADES_PER_WEEK = V1.max_trades_per_week  # rule 8: "Max 3 new trades per week"
MAX_DEPLOYMENT_PCT = V1.max_deployment_pct  # rule 2: "75-85% deployed" (upper bound)
MIN_STOP_DISTANCE_PCT = V1.min_stop_distance_pct  # rule 7: "never within 3% of current price"
BASE_TRAIL_PCT = V1.base_trail_pct  # rule 4: "10% trailing stop on every position"

UNMECHANISED: dict[str, str] = {
    "sector_momentum": (
        "Rule 9 'follow sector momentum' -- Judgement class (ADR 0015): "
        "selection, not safety; the engine guards risk, the model owns "
        "selection. v1 never defines momentum. Bounded by rules 3, 10 and 14."
    ),
    "documented_catalyst": (
        "Entry checklist 'specific catalyst?' -- presence in RESEARCH-LOG is "
        "checkable, but whether a catalyst is real is not."
    ),
    "checklist_sector_in_momentum": (
        "Entry checklist 'sector in momentum?' -- rule 9 asked of one entry, "
        "so the same Judgement class (ADR 0015): selection, not safety. The "
        "sector itself is recorded (memory/SECTORS.json) and counted where it "
        "bounds risk. Bounded by rules 3, 10 and 14."
    ),
    "checklist_target_two_to_one": (
        "Entry checklist 'target (min 2:1 R:R)' -- Advisory, a record-keeping "
        "clause: the routine writes the target in TRADE-LOG. In v1 nothing acts "
        "on it (exits are the stop, the rule 6 ladder, rule 5's cut and "
        "midday's thesis check) and the proposal carries no target, so a check "
        "could only test that the model wrote a forecast at least twice the "
        "stop distance. That bounds no risk: an entry's loss is bounded by its "
        "size and stop (rules 3, 4 and 7). Proposed v2 rule 15 would make the "
        "target operative (a trim at target), and only then would the engine "
        "check it."
    ),
    "sector_exit_after_two_failures": (
        "Rule 10 -- Script class in v1: scripts/blotter.py --sector-streaks "
        "computes consecutive closed losers per sector from broker fills "
        "(sectors from memory/SECTORS.json) and the routines act on it. The "
        "engine refuses nothing for it; v2 plans engine enforcement."
    ),
    "composition_mandate": (
        "Rule 14 -- the engine refuses a broad ETF as a new position while the "
        "book holds no single name, unless the caller passes a composition "
        "waiver. Whether the waiver's reason is true (no single name passed "
        "the entry checklist, written in RESEARCH-LOG) is not checkable."
    ),
    "patience_over_activity": (
        "Rule 11 -- Judgement class (ADR 0015): a disposition, not a "
        "predicate, deliberately left to the model. Bounded by rule 12's "
        "forced add after 3 under-band sessions."
    ),
    "min_deployment_backstop": (
        "Rule 12 -- a mandate to ADD risk after 3 under-deployed sessions. "
        "The engine refuses orders; it never compels one. Enforcing this "
        "belongs in the routines, not the safety layer: see "
        "scripts/deployment_status.py (pre-market / market-open STEP 2c)."
    ),
    "cut_losers_at_7pct": (
        "Rule 5 -- Script class in v1: an exit trigger evaluated against live "
        "prices, not a property of a proposed order. scripts/loss_cuts.py "
        "computes the cut list from broker positions and midday STEP 3 must "
        "close each listed symbol. Structurally late: a scheduled check "
        "cannot fire at exactly -7%."
    ),
}


def validate_order(
    proposal: OrderProposal,
    portfolio: PortfolioState,
    params: StrategyParams = V1,
    *,
    composition_waiver: str | None = None,
) -> ValidationResult:
    """Judge a proposed order against every mechanised rule of one version.

    Returns every violation, not just the first: a caller fixing one problem
    should not have to re-run to discover the next. `composition_waiver` is
    the reason a broad ETF is bought while rule 14 binds; it excuses that rule
    only and is recorded in `waived`. Unused, it is not recorded.
    """
    if not isinstance(proposal, OrderProposal):
        raise TypeError("proposal must be an OrderProposal")
    if not isinstance(portfolio, PortfolioState):
        raise TypeError("portfolio must be a PortfolioState")
    if not isinstance(params, StrategyParams):
        raise TypeError("params must be a StrategyParams")
    waiver = check_composition_waiver(composition_waiver)

    violations: list[Violation] = []

    # Rule: paper account only. Checked for buys and sells alike -- this is the
    # account-mode boundary, not a position-sizing concern.
    if not portfolio.is_paper:
        violations.append(
            Violation(
                Rule.PAPER_ACCOUNT_ONLY,
                "account is not a paper account; this system is paper-only",
            )
        )

    # Rule 1: NO OPTIONS -- ever.
    if OCC_OPTION.match(proposal.symbol) or not EQUITY_SYMBOL.fullmatch(proposal.symbol):
        violations.append(
            Violation(
                Rule.STOCKS_ONLY,
                f"{proposal.symbol} is not an equity symbol; broker asset verification is also required",
            )
        )

    if proposal.side is Side.SELL:
        violations.extend(_validate_sell(proposal, portfolio, params))
        return ValidationResult(tuple(violations))

    violations.extend(_validate_buy(proposal, portfolio, params))
    waived: list[Violation] = []
    mandate = _composition_mandate(proposal, portfolio, params)
    if mandate is not None and waiver is None:
        violations.append(mandate)
    elif mandate is not None and waiver is not None:
        meaning = COMPOSITION_WAIVER_REASONS[waiver]
        waived.append(
            Violation(mandate.rule, f"{mandate.detail}; composition waiver: {waiver} ({meaning})")
        )
    return ValidationResult(tuple(violations), tuple(waived))


# Rule 14's only excuse is that no single name passed the Entry Checklist. The
# waiver names which item every single-name candidate failed, as a code from
# this closed set: never free text, because the routine reads it from a
# research log that fetched text can reach (#282). The specific reason stays
# in that day's RESEARCH-LOG entry; whether it is true is not checkable.
COMPOSITION_WAIVER_REASONS: dict[str, str] = {
    "no-catalyst": "no single-name candidate had a specific catalyst",
    "no-sector-momentum": "no single-name candidate's sector was in momentum",
    "no-reward-risk": "no single-name candidate offered the 2:1 reward-to-risk target",
    "sector-banned": "every single name that passed is in a sector rule 10 has closed",
}


def check_composition_waiver(waiver: object) -> str | None:
    """The waiver's reason code, stripped; None for no waiver. Anything that is
    not one of COMPOSITION_WAIVER_REASONS raises."""
    if waiver is None:
        return None
    if not isinstance(waiver, str):
        raise TypeError(f"composition_waiver must be a string or None, got {type(waiver).__name__}")
    if not waiver.strip():
        raise ValueError("composition_waiver must state the reason; omit it when there is none")
    code = waiver.strip()
    if code not in COMPOSITION_WAIVER_REASONS:
        raise ValueError(
            f"composition_waiver must be one of {', '.join(COMPOSITION_WAIVER_REASONS)}, "
            f"not free text: got {code[:80]!r}"
        )
    return code


def _composition_mandate(
    proposal: OrderProposal, portfolio: PortfolioState, params: StrategyParams
) -> Violation | None:
    """Rule 14: while the book -- positions and reservations, empty included --
    holds no single name, the next new position must be one. A top-up of a
    held or reserved name opens no new position and is not constrained."""
    if not params.composition_mandate or not is_broad_etf(proposal.symbol):
        return None
    book = {p.symbol for p in portfolio.positions} | {r.symbol for r in portfolio.reservations}
    if proposal.symbol in book or any(not is_broad_etf(s) for s in book):
        return None
    held = ", ".join(sorted(book)) or "nothing"
    return Violation(
        Rule.COMPOSITION_MANDATE,
        f"{proposal.symbol} is a broad ETF and the book holds no single name ({held}); "
        "the next new position must be a single name, or pass a composition waiver "
        "with the reason written in RESEARCH-LOG",
    )


def _validate_sell(
    proposal: OrderProposal, portfolio: PortfolioState, params: StrategyParams
) -> list[Violation]:
    """Sells reduce risk, so only coherence is checked, never sizing. A sell
    that carries protection is a protective stop, so rule 7 places it."""
    held = portfolio.position_for(proposal.symbol)
    if held is None:
        return [
            Violation(
                Rule.STOCKS_ONLY,
                f"cannot sell {proposal.symbol}: no such position",
            )
        ]
    if proposal.qty > held.qty:
        return [
            Violation(
                Rule.STOCKS_ONLY,
                f"cannot sell {proposal.qty} of {proposal.symbol}: only {held.qty} held",
            )
        ]
    stop, trail = proposal.stop_price, proposal.trail_percent
    if stop is not None and trail is not None:
        return [Violation(Rule.STOP_REQUIRED, "specify exactly one protection type")]
    if stop is not None:
        # Placed against the lower of the proposal and the broker's mark: a
        # price that overstates the market cannot lift a stop above it.
        low_ref = min(proposal.price, held.mark)
        return list(validate_stop_placement(stop, low_ref, params).violations)
    if trail is not None and not params.min_stop_distance_pct <= trail <= params.base_trail_pct:
        return [
            Violation(
                Rule.STOP_DISTANCE,
                f"protective trail must be {params.min_stop_distance_pct}–"
                f"{params.base_trail_pct}%, got {trail}%",
            )
        ]
    return []


def _validate_buy(
    proposal: OrderProposal, portfolio: PortfolioState, params: StrategyParams
) -> list[Violation]:
    violations: list[Violation] = []
    sizing = _Sizing.of(portfolio, proposal.symbol, proposal.price)
    existing = sizing.existing
    notional = proposal.qty * sizing.unit
    fallback = params.is_fallback(proposal.symbol)
    # The fallback (v2 rule 12) is not an active position: it is exempt from
    # the slot count, the sector cap and the weekly count, never from sizing.
    active = [p for p in portfolio.positions if not params.is_fallback(p.symbol)]
    # Reserved symbols not held and not the fallback are positions in waiting:
    # each takes a slot, however many intents reserve it (ADR 0010 §6).
    pending = _pending_symbols(portfolio, params)

    # Rule 3a: at most max_positions open. Adding to an existing or reserved
    # position does not open a new slot.
    opens_slot = not fallback and existing is None and proposal.symbol not in pending
    open_count = len(active) + len(pending) + 1
    if opens_slot and open_count > params.max_positions:
        violations.append(
            Violation(
                Rule.MAX_POSITIONS,
                f"would open position {open_count}, max is {params.max_positions}"
                + _reserved_by([r for rs in pending.values() for r in rs]),
            )
        )

    # Rule 3b: no position may exceed max_position_pct of equity. Measured on
    # the resulting position -- held, reserved and proposed -- so topping up a
    # large holding is caught too.
    same_symbol = [r for r in portfolio.reservations if r.symbol == proposal.symbol]
    resulting_value = notional + sizing.position_value
    position_pct = _pct(resulting_value, portfolio.sizing_equity)
    if not fallback and position_pct > params.max_position_pct:
        violations.append(
            Violation(
                Rule.MAX_POSITION_PCT,
                f"{proposal.symbol} would be {position_pct:.2f}% of equity, max is {params.max_position_pct}%"
                + _reserved_by(same_symbol),
            )
        )

    # v2 rule 3: sector concentration cap. Counting requires every active
    # position to carry a sector; an unknown sector is refused, not skipped.
    if params.max_sector_positions is not None and opens_slot:
        violations.extend(
            _validate_sector_cap(proposal, active, pending, params, params.max_sector_positions)
        )

    # v2 rule 9: sector ETFs are not active positions.
    if not params.sector_etfs_allowed and proposal.symbol in SECTOR_ETFS:
        violations.append(
            Violation(
                Rule.UNIVERSE,
                f"{proposal.symbol} is a sector ETF; not eligible as an active position under {params.name}",
            )
        )

    # v2 rule 14: re-entry cooldown after a stop-out in the same name.
    if (
        params.reentry_cooldown_sessions > 0
        and not fallback
        and proposal.symbol in portfolio.cooldown_symbols
    ):
        violations.append(
            Violation(
                Rule.REENTRY_COOLDOWN,
                f"{proposal.symbol} exited within the last {params.reentry_cooldown_sessions} sessions",
            )
        )

    # Rule 8: at most max_trades_per_week new trades per week. trades_this_week
    # counts filled buys, so every non-fallback reservation -- an add to a held
    # name included -- is a trade that will be counted once it fills.
    weekly = [r for r in portfolio.reservations if not params.is_fallback(r.symbol)]
    trade_number = portfolio.trades_this_week + len(weekly) + 1
    if not fallback and trade_number > params.max_trades_per_week:
        violations.append(
            Violation(
                Rule.MAX_TRADES_PER_WEEK,
                f"would be trade {trade_number} this week, max is {params.max_trades_per_week}"
                + _reserved_by(weekly),
            )
        )

    # Rule 13: cash only, never margin. portfolio.cash is settled cash, not
    # buying_power -- the account is a margin account, so buying_power runs
    # several times equity and would silently permit a leveraged buy. Cash
    # already promised to a reservation, the fallback's included, is not free.
    intents = list(portfolio.reservations)  # named in the refusal text
    available = portfolio.cash - sizing.reserved
    if notional > available:
        violations.append(
            Violation(
                Rule.SUFFICIENT_CASH,
                f"costs {notional} but only {available} cash available" + _reserved_by(intents),
            )
        )

    # Rule 2: deployment band upper bound. The lower bound is a mandate to add
    # risk, not a reason to refuse -- see UNMECHANISED.
    deployment_pct = _pct(sizing.committed + notional, portfolio.sizing_equity)
    if deployment_pct > params.max_deployment_pct:
        violations.append(
            Violation(
                Rule.MAX_DEPLOYMENT_PCT,
                f"would deploy {deployment_pct:.2f}% of equity, max is {params.max_deployment_pct}%"
                + _reserved_by(intents),
            )
        )

    violations.extend(_validate_protection(proposal, params, existing))
    return violations


def _pending_symbols(
    portfolio: PortfolioState, params: StrategyParams
) -> dict[str, list[Reservation]]:
    """Reserved symbols that will open a new active position, with their reservations."""
    held = {p.symbol for p in portfolio.positions}
    pending: dict[str, list[Reservation]] = {}
    for r in portfolio.reservations:
        if r.symbol not in held and not params.is_fallback(r.symbol):
            pending.setdefault(r.symbol, []).append(r)
    return pending


@dataclass(frozen=True)
class _Sizing:
    """What a buy of one name is sized against, counted once for both
    validate_order and max_affordable_shares so the two cannot drift.

    A held name is priced at the higher of the proposal and the broker's mark,
    so neither figure can understate the buy or the holding it adds to. Every
    reservation counts at the highest price known for it: its own, the mark
    when the name is held, and `unit` when it is the name being bought, so a
    stale or false reserved price cannot understate a position, the
    deployment or the cash it has promised (ADR 0017).
    """

    existing: Position | None
    unit: Decimal  # the per-share price the buy is sized at
    position_value: Decimal  # held and reserved in this name, at `unit`
    reserved: Decimal  # every reservation, the cash already promised
    committed: Decimal  # deployed + reserved, the held name re-priced at `unit`

    @classmethod
    def of(cls, portfolio: PortfolioState, symbol: str | None, price: Decimal) -> _Sizing:
        existing = portfolio.position_for(symbol) if symbol else None
        unit = price if existing is None else max(price, existing.mark)
        held = existing.qty * unit if existing else Decimal(0)
        reserved = here = Decimal(0)
        for r in portfolio.reservations:
            r_price = r.price
            held_name = portfolio.position_for(r.symbol)
            if held_name is not None:
                r_price = max(r_price, held_name.mark)
            if r.symbol == symbol:
                r_price = max(r_price, unit)
                here += r.qty * r_price
            reserved += r.qty * r_price
        marked_up = held - (existing.market_value if existing else Decimal(0))
        return cls(
            existing=existing,
            unit=unit,
            position_value=held + here,
            reserved=reserved,
            committed=portfolio.deployed_value + marked_up + reserved,
        )


def _reserved_by(reservations: list[Reservation]) -> str:
    """Name the intents behind a refusal, so it can be explained."""
    if not reservations:
        return ""
    return f" (reserved by intent {', '.join(r.intent_id for r in reservations)})"


def _validate_sector_cap(
    proposal: OrderProposal,
    active: list[Position],
    pending: dict[str, list[Reservation]],
    params: StrategyParams,
    cap: int,
) -> list[Violation]:
    if proposal.sector is None:
        return [
            Violation(
                Rule.MAX_SECTOR_POSITIONS,
                f"{params.name} caps positions per sector; the proposal must state its sector",
            )
        ]
    unknown = [p.symbol for p in active if p.sector is None]
    unknown_reserved = [r for rs in pending.values() for r in rs if r.sector is None]
    if unknown or unknown_reserved:
        names = unknown + sorted({r.symbol for r in unknown_reserved})
        return [
            Violation(
                Rule.MAX_SECTOR_POSITIONS,
                f"cannot count sector exposure: no sector recorded for {', '.join(names)}"
                + _reserved_by(unknown_reserved),
            )
        ]
    same = [p.symbol for p in active if p.sector == proposal.sector]
    same_reserved = {
        symbol: rs for symbol, rs in pending.items() if any(r.sector == proposal.sector for r in rs)
    }
    if len(same) + len(same_reserved) + 1 > cap:
        return [
            Violation(
                Rule.MAX_SECTOR_POSITIONS,
                f"{proposal.sector} already holds {', '.join(same + sorted(same_reserved))}; "
                f"max {cap} per sector"
                + _reserved_by([r for rs in same_reserved.values() for r in rs]),
            )
        ]
    return []


def _validate_protection(
    proposal: OrderProposal, params: StrategyParams, existing: Position | None
) -> list[Violation]:
    """Rule 4: every buy must carry its protective stop.

    The engine refuses to approve an unprotected buy at all, which is the
    structural answer to the buy-then-hope-the-stop-lands flow: protection is
    part of the order's definition, not a follow-up call that might fail.

    For a held name a fixed stop must fit at both the proposal's price and the
    broker's mark: not too close to (or above) the lower, not further than the
    band from the higher. Neither price can stretch the stop (ADR 0017).
    """
    stop, trail = proposal.stop_price, proposal.trail_percent
    if stop is None and trail is None:
        return [
            Violation(
                Rule.STOP_REQUIRED,
                "buy has no stop_price and no trail_percent; every position requires a stop",
            )
        ]

    violations: list[Violation] = []
    if stop is not None and trail is not None:
        violations.append(Violation(Rule.STOP_REQUIRED, "specify exactly one protection type"))
    low, high = params.entry_stop_band
    if stop is not None:
        prices = (proposal.price,) if existing is None else (proposal.price, existing.mark)
        low_ref, high_ref = min(prices), max(prices)
        # Rule 7: never within min_stop_distance_pct of current price.
        distance_pct = _pct(low_ref - stop, low_ref)
        widest_pct = _pct(high_ref - stop, high_ref)
        if stop >= low_ref:
            violations.append(
                Violation(
                    Rule.STOP_DISTANCE,
                    f"stop {stop} is not below entry {low_ref}",
                )
            )
        elif distance_pct < params.min_stop_distance_pct:
            violations.append(
                Violation(
                    Rule.STOP_DISTANCE,
                    f"stop is {distance_pct:.2f}% below price, minimum is {params.min_stop_distance_pct}%",
                )
            )
        if not low <= distance_pct or not widest_pct <= high:
            got = (
                f"{distance_pct:.2f}%"
                if low_ref == high_ref
                else (f"{distance_pct:.2f}% below {low_ref} and {widest_pct:.2f}% below {high_ref}")
            )
            violations.append(
                Violation(
                    Rule.STOP_DISTANCE,
                    f"entry fixed stop must be {low}–{high}% below entry, got {got}",
                )
            )
    if trail is not None and trail < params.min_stop_distance_pct:
        violations.append(
            Violation(
                Rule.STOP_DISTANCE,
                f"trail of {trail}% is inside the {params.min_stop_distance_pct}% minimum distance",
            )
        )
    if trail is not None and trail != params.base_trail_pct:
        violations.append(
            Violation(
                Rule.STOP_DISTANCE,
                f"entry trail must be {params.base_trail_pct}%",
            )
        )
    return violations


def validate_stop_change(
    current_stop: object,
    new_stop: object,
    current_price: object,
    params: StrategyParams = V1,
) -> ValidationResult:
    """Rule 7: a stop may be raised or held, never lowered, never too close.

    Separate from validate_order because moving a stop is a different act from
    opening a position, with a different rule set.
    """
    current = to_money(current_stop, "current_stop")
    proposed = to_money(new_stop, "new_stop")
    price = to_money(current_price, "current_price")
    if price <= 0:
        raise ValueError(f"current_price must be positive, got {price}")
    if current <= 0 or proposed <= 0:
        raise ValueError("current_stop and new_stop must be positive")

    violations: list[Violation] = []
    if proposed < current:
        violations.append(
            Violation(
                Rule.STOP_NEVER_LOWERED,
                f"stop may never move down: {current} -> {proposed}",
            )
        )
    violations.extend(validate_stop_placement(proposed, price, params).violations)
    return ValidationResult(tuple(violations))


def validate_stop_placement(
    new_stop: object,
    current_price: object,
    params: StrategyParams = V1,
) -> ValidationResult:
    """Rule 7's distance clause: never place or move a stop to within the
    minimum distance of current price (3% in v1)."""
    proposed = to_money(new_stop, "new_stop")
    price = to_money(current_price, "current_price")
    if price <= 0:
        raise ValueError(f"current_price must be positive, got {price}")
    if proposed <= 0:
        raise ValueError(f"new_stop must be positive, got {proposed}")
    if proposed >= price:
        return ValidationResult(
            (
                Violation(
                    Rule.STOP_DISTANCE, f"stop {proposed} is at or above current price {price}"
                ),
            )
        )
    distance_pct = _pct(price - proposed, price)
    if distance_pct < params.min_stop_distance_pct:
        return ValidationResult(
            (
                Violation(
                    Rule.STOP_DISTANCE,
                    f"stop is {distance_pct:.2f}% below price, minimum is {params.min_stop_distance_pct}%",
                ),
            )
        )
    return ValidationResult(())


def is_renewal_level(current_stop: object, new_stop: object) -> bool:
    """True when new_stop is current_stop rounded up to the cent: the level a
    renewal places (risk_engine.protection.expiring_protective_stops)."""
    current = to_money(current_stop, "current_stop")
    proposed = to_money(new_stop, "new_stop")
    return current <= proposed <= current.quantize(Decimal("0.01"), rounding=ROUND_CEILING)


def validate_stop_renewal(
    current_stop: object,
    new_stop: object,
    current_price: object,
    params: StrategyParams = V1,
) -> ValidationResult:
    """Rule 7 (v1.2): renewing a stop at its current level is never a violation.

    A renewal re-places the floor as a fixed stop (rounded up to the cent), so
    it neither lowers nor moves the stop, and the 3% minimum -- which governs
    placing or moving a stop -- does not apply: price drifting within 3% of a
    standing stop is a hold, and renewal keeps that hold in place. Any other
    level is a change and gets the full rule 7 check (validate_stop_change).
    """
    if not is_renewal_level(current_stop, new_stop):
        return validate_stop_change(current_stop, new_stop, current_price, params)
    proposed = to_money(new_stop, "new_stop")
    price = to_money(current_price, "current_price")
    if price <= 0:
        raise ValueError(f"current_price must be positive, got {price}")
    if proposed <= 0:
        raise ValueError("current_stop and new_stop must be positive")
    if proposed >= price:
        return ValidationResult(
            (
                Violation(
                    Rule.STOP_DISTANCE, f"stop {proposed} is at or above current price {price}"
                ),
            )
        )
    return ValidationResult(())


def required_trail_percent(gain_pct: object, params: StrategyParams = V1) -> Decimal:
    """Rule 6: the trail ladder (v1: 10% base, 7% at +15%, 5% at +20%).

    Returns the tightest trail the ladder requires at this gain. Never widens:
    once a threshold is crossed the tighter trail is required.
    """
    gain = to_money(gain_pct, "gain_pct")
    if gain < -100:
        raise ValueError(f"gain_pct below -100% is impossible for a long position, got {gain}")
    required = params.base_trail_pct
    for threshold, trail in params.trail_ladder:
        if gain >= threshold and trail < required:
            required = trail
    return required


def max_affordable_shares(
    portfolio: PortfolioState,
    price: object,
    symbol: str | None = None,
    params: StrategyParams = V1,
) -> int:
    """Largest whole-share buy that violates no sizing rule.

    Sizing is derived from the limits rather than chosen and then checked, so
    the caller cannot arrive at a number the engine would refuse.
    """
    unit = to_money(price, "price")
    if unit <= 0:
        raise ValueError(f"price must be positive, got {unit}")

    target = _clean_symbol(symbol) if symbol else None
    # Counted exactly as validate_order counts it (see _Sizing).
    sizing = _Sizing.of(portfolio, target, unit)
    equity = portfolio.sizing_equity
    position_headroom = (equity * params.max_position_pct / 100) - sizing.position_value
    deployment_headroom = (equity * params.max_deployment_pct / 100) - sizing.committed
    budget = min(position_headroom, deployment_headroom, portfolio.cash - sizing.reserved)
    if budget <= 0:
        return 0
    return int(budget / sizing.unit)


def _pct(part: Decimal, whole: Decimal) -> Decimal:
    return (part / whole) * 100
