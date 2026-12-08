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
  netted: each would subtract from exposure.
- **Cash is never negative.** A negative figure is a margin debit, which rule
  13 forbids.
- **Equity is cash plus positions**, within `EQUITY_IDENTITY_TOLERANCE_PCT`
  (1%). The broker reports the identity exactly when account and positions
  are read together (checked 2026-12-08, GET only: gap 0, and every
  `market_value` = `qty × current_price`); the slack covers a price tick
  between the two reads and the golden replay's inputs rebuilt from logs
  (worst 0.92%). Inside the tolerance, percentage limits are measured on the
  lower of the two figures (`PortfolioState.sizing_equity`), so the slack can
  only tighten a limit.
- **A buy of a held name is priced at the higher of the proposal's price and
  the broker's mark** (`market_value / qty`), for the order and the holding
  alike. A mark or a price that understates the other cannot make room under
  rules 2 and 3b.
- **Protection must fit the order.** A stop price is positive; a trail is in
  (0, 100). A buy's stop at or above its price refuses (rule 7, as before). A
  sell that carries protection is placed by rule 7: a stop below the price and
  at least the minimum distance away, a trail between the minimum and the base
  trail, one protection type.
- Elsewhere: a gain below −100% (impossible for a long) raises in
  `required_trail_percent`, and the protection monitor refuses a position
  with a non-positive quantity.

`tests/test_risk_engine_consistency.py` holds a refusal test for each, the
graders' exact command, and a sweep that changes one field of a refused book
at a time to a value that contradicts it and checks none approves.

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
- **A missing `cash` figure is now exit 4.** It used to fall back to 0, which
  refused buys but approved sells against a book that was not read.
