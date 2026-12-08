# 0017. The engine refuses input that contradicts itself

Date: 2026-12-08. Status: accepted.
Wayfinder ticket #306 (map #236).

## Context

The risk engine already refused input of the wrong *type*: a float or bool
as money, a string where a collection belongs, an order row without a side
(#261, #292). It did not refuse input of the right type whose *values*
contradicted each other. The 2026-12-08 grading found one: a 180-share long
position reported with a market value of −$18,000. `Position` accepted it,
rule 3b added the negative value to the top-up, and an order the engine
refused at 21% of equity was approved. `scripts/validate_order.py` passed the
broker's `market_value` straight through, so the production gate could reach
that path.

One such input that approves is enough to break "fail closed". The fix is a
rule for the whole class, not this one field.

## Decision

The engine's value types (`risk_engine/models.py`) refuse, by raising, any
value whose sign or range is implied by what it means, and any snapshot whose
numbers disagree with each other. Raising is never an approval: a broker
snapshot the engine refuses makes `scripts/validate_order.py` exit 4 ("could
not establish broker state"), which stops `scripts/alpaca.sh` before any POST,
and any other exception inside the mutation gate becomes a `CheckFailed`
refusal.

- **A position is a long holding.** `qty > 0` and `market_value > 0`. The
  book is long only and cash only (rule 13), so a short (negative qty), an
  empty row, or a value whose sign contradicts the shares is refused, not
  netted: each would subtract from exposure. A zero quantity is refused
  outright rather than allowed with a zero value: the broker drops a closed
  position, so an empty row is not a state it reports. Broker rows are read
  through `Position.from_broker`, which also requires `side` to be `long`: a
  short reported with a positive quantity and value would otherwise pass.
  When the broker's `current_price` is given, the value must be the shares at
  that price, within half a cent (rounding, no more): the mutation gate prices
  a protective sell at `market_value / qty`, and the monitor sets a trail from
  `current_price`, so a row where the two disagree could place a stop on the
  wrong side of rule 7. The gate and the monitor always pass it; only replay
  cases rebuilt from logs (`scripts/replay.py`) may leave it out.
- **A held symbol is a ticker.** A position, a reservation and a cooldown
  entry must match the equity-symbol pattern (ASCII, no option contract).
  `"AAPL\u200b"` or a Cyrillic `А` would hide the holding from the lookup that
  sizes a buy of `AAPL`. A share class is written as the broker writes it,
  `BRK.B`: a held `BRK-B` is refused, and a proposed one gets a rule 1
  refusal, so the two spellings can never be sized or stop-checked as two
  names. (A proposal's own symbol is judged by rule 1, as before.)
- **A sector is one of the eleven GICS names**, spelt exactly. The v2 sector
  cap counts by name, so `information technology` would be counted apart from
  `Information Technology`.
- **Cash is never negative.** A negative figure is a margin debit, which rule
  13 forbids. Buying power is not an engine input at all: rule 13 is judged on
  cash, because a margin account's buying power runs several times equity.
- **Equity is cash plus positions**, within `EQUITY_IDENTITY_TOLERANCE_PCT`
  (1%). The broker reports the identity exactly when account and positions
  are read together (checked 2026-12-08, GET only: gap 0, and every
  `market_value` = `qty × current_price`); the slack covers a price tick
  between the two reads and the golden replay's inputs rebuilt from logs
  (worst 0.92%). Inside the tolerance, percentage limits are measured on the
  lower of the two figures (`PortfolioState.sizing_equity`), so the slack can
  only tighten a limit.
- **The account's totals agree with its rows.** Every mutation refuses an
  account that reports any `short_market_value`. A buy also reads the account
  before and after the positions and requires the rows to sum to
  `long_market_value` within a cent a row, the band widened only by what the
  account itself moved between the two reads: a row missing from the read,
  however small, would otherwise free a slot or shrink a top-up. Sells,
  closes, cancels and stop changes skip that reconciliation (they keep every
  other check): prices tick between the reads in market hours, and a false
  refusal there would block protection exactly when it matters.
- **A buy of a held name is priced at the higher of the proposal's price and
  the broker's mark** (`market_value / qty`), for the order and the holding.
  Every reservation counts at the highest price known for it: its own, the
  mark of a held name, and the sizing price of the name being bought. A mark,
  a price or a reserved price that understates the others cannot make room
  under rules 2, 3b or 13.
- **Protection must fit the order.** A stop price is positive; a trail is in
  (0, 100). A buy's stop at or above its price refuses (rule 7, as before). A
  sell that carries protection is placed by rule 7: a stop below the price and
  at least the minimum distance away, a trail between the minimum and the base
  trail, one protection type. For a held name a fixed stop must fit at both
  the proposal's price and the mark: not too close to the lower, not further
  than the band from the higher. A quote above the mark cannot lift a stop
  above the market.
- **A broker order row agrees with itself.** `check_order_row`
  (`risk_engine/protection.py`) refuses a row whose symbol is not a ticker as
  the broker spells it, whose side, type or status is outside the broker's
  vocabulary (exact case, present), whose quantity or levels are not
  positive, or a trailing stop whose `stop_price` is not its high-water mark
  less the trail (a buy: plus), within one cent for the broker's rounding.
  A sell trailing stop's level is never read below the trail from the
  current price (`trailing_level`): its `hwm` is at least that price, so an
  `hwm` stated below the market cannot lower the floor. One not yet
  activated may come without an `hwm`; it is accepted on that bound, and
  renewal refuses it. A fixed stop may echo the
  trail the broker dropped (the OTO downgrade, docs/research 0001); it stands
  at its `stop_price`. The mutation gate's stop floor, the protection planner
  and stop renewal all read rows through it, so a row cannot drop out of
  their exact-match filters or set a floor below the real stop. Before
  merging, every row both paper accounts hold (122 orders, 44 of them
  trailing stops, 6 positions, 2 accounts; GET only, 2026-12-08) passed the
  new contracts with no refusal.
- Elsewhere: a gain below −100% (impossible for a long) raises in
  `required_trail_percent`, and the protection monitor refuses a position
  with a non-positive quantity or a `market_value` that is not its shares at
  `current_price`.

`tests/test_risk_engine_consistency.py` holds a refusal test for each, the
graders' exact command, and a sweep that changes one field of a refused book
at a time to a value that contradicts it and checks none approves. Before
merging, a separate agent attacked the engine the graders' way, three times
(*corrected 2026-12-08* from "twice"). The
first pass found four more holes (a zero-width character in a held symbol, a
misspelt sector, a `market_value` that disagreed with `current_price`, a
same-name reservation priced below the mark), the second two more (`BRK-B`
read as `BRK.B` by the engine but not by the gate's stop-floor lookup, and a
reservation of another held name priced below its mark) and a loose
tolerance on cheap shares, and the third six (a trailing stop's level off its
mark and trail, order rows spelt or shaped so the floor filters skipped them,
a short whose quantity said long, a position row missing inside the equity
slack, and a stop judged only at a quote above the mark). Each is closed
above and has a test. The sweep runs from two refused books, one refused by
rule 3b and one by rule 2.

## Consequences

- **The boundary.** The engine refuses input that contradicts itself. It
  cannot refuse a *consistent* falsehood: a broker that reported a position,
  cash and equity that agree with each other but not with the market would be
  believed. Facts come from the broker; the engine checks they hang together.
  The same holds for the price of a name not yet held: at the real gate
  (`scripts/validate_mutation.py`) it is the broker's ask, not the model's
  number.
- **Rule 13 never binds alone.** With equity equal to cash plus positions and
  a deployment ceiling of at most 100%, any buy that exceeds cash also
  exceeds rule 2's ceiling. `SUFFICIENT_CASH` stays as the backstop that names
  the margin. The tests that isolated it with an impossible book ($100,000
  equity, $10,000 cash, nothing held) now use a consistent one.
- **A short or a margin debit stops every mutation, sells included,** until a
  human resolves the account. That is the fail-closed choice: such an account
  is outside what the rules were written for. The live account has neither.
- **A malformed order row stops the gate and the monitor**, not just the
  order it concerns: an exact-match filter cannot tell which order a
  misspelt row was. The monitor exits 4 (`unreadable_broker_state`), as for
  any other broker state it cannot read.
- **A price that whipsaws between two reads can refuse a buy**, rarely: the
  rows must sit between the two account reads. `validate_order.py` then exits 4 and
  nothing is bought until a later read agrees. Nothing that reduces risk is
  reconciled this way. A sell trail's floor follows the price read with the
  position; when that price is a new high, the real stop has already moved
  up with it, so the floor never exceeds the real stop.
- **A missing `cash` figure is now `validate_order.py` exit 4.** It used to fall back to 0, which
  refused buys but approved sells against a book that was not read.

## Amendment 2026-12-08: a buy's order row agrees with its fill

The fourth grading pass (RE6 at b1e5d47) found a row the contract above let
through: a closed buy marked `filled` with `filled_qty` 0 and no `filled_at`.
`risk_engine/weekly.py` never read `status`, so it skipped the row, the
weekly count fell from 3 to 2, and a fourth buy that rule 8 refuses was
approved and POSTed (ticket #322).

`check_order_row(row, adds_risk=True)` also refuses a row whose status
disagrees with its fill. `FILL_STATES` (`risk_engine/protection.py`) gives
each status, from Alpaca's order lifecycle
(docs.alpaca.markets/us/docs/orders-at-alpaca), how much may have filled,
whether the order still rests, and the end time it must carry:

- `filled_qty` is present, not negative, and no more than `qty`. Anything
  filled has a positive `filled_avg_price`; a `filled_at` means something
  filled.
- `filled` has every share filled, a `filled_at` and no other end time;
  `partially_filled` has filled some, not all. Nothing has filled at `new`,
  `accepted`, `pending_new`, `accepted_for_bidding`, `held` or `rejected`.
  The statuses that end or pause an order otherwise (`canceled`, `expired`,
  `replaced`, ...) may have filled part, never all: a full fill is `filled`.
  `calculated` (filled or done for the day) may be either.
- A resting row has no `canceled_at`, `expired_at`, `failed_at` or
  `replaced_at`, and a `canceled` row has its `canceled_at`.
- The row has a `submitted_at`, and no end time precedes it: a buy submitted
  this week cannot be windowed out by a fill time in last week.

The weekly count reads every row this way, and windows a buy by its
`filled_at`, else its `canceled_at` or `expired_at`, never `updated_at`:
that is no end time, nothing checks it against the submission, and the
spec review of #322 used a stale one to drop a fill with no fill time from
the week. A buy with no time at all is counted. A row the count refuses
makes `scripts/validate_order.py` exit 4, before any POST.

**Only the risk-adding reader asks for it.** The gate's stop floor, the
protection planner, stop renewal and the coverage reconciliation keep the
contract above unchanged, so a row that turns contradictory mid-session can
never stop a close, a stop renewal or a protection repair (the lesson of
#311). Refusing there could only block an action that reduces risk; in the
weekly count, a contradiction can only approve a buy. For the same reason
`scripts/validate_order.py` reads the count for a buy only: rule 8 judges
buys, so a sell, a stop or a cancel never reads the closed history, and its
portfolio carries a count of 0, not read and not judged. (Before, any
history the count refused, a sideless row included, made every order exit
4, sells and stops too.)

`tests/test_risk_engine_fail_closed.py` holds the graders' row, a check
that every broker status has a fill state, a consistent row per status, a
refusal test per contradiction, the spec review's `updated_at` rows, a test
that the de-risking readers accept a contradictory stop the count refuses,
and a sweep that changes any one or two fill fields of a filled buy (status,
quantities, price, and every time the count could read) and checks the
count is unchanged or refused. Dropping a filled buy takes three changes (a
status other than filled, `filled_qty` 0, no `filled_at`), and that row is a
consistent unfilled buy: the boundary above, a consistent falsehood, still
holds. `tests/test_broker_boundary.py` runs the graders' row through
`scripts/alpaca.sh` and `validate_order.py`: exit 4, nothing posted.

Before merging, every order on both paper accounts (110 rows, GET only,
2026-12-08) passed `adds_risk`, and the weekly count over their closed
history was unchanged at all 882 times sampled (three a day per account,
from its first order to 2026-12-14). One canceled, partly filled buy on the
production account carries a `filled_at`; the old docstring said such a buy
never does. The count windows it by that fill time, as before.
