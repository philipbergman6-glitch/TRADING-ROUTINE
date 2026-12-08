# 0008. Daily equity reconciles to SIP closes, with recorded exceptions

Date: 2026-10-12. Status: accepted.

## Context

Research 0006 reconciled the paper account by hand once. To make that a daily
check (`scripts/reconcile_equity.py`, pure logic in `risk_engine/accounting.py`)
three choices had to be made, each verified against the full account history
(122 sessions, 2026-04-17 to 2026-10-09).

## Decision

1. **Cash and holdings reconcile to the cent, with no tolerance.** Every
   cash-moving activity (FILL, FEE, JNLC, and the dividend/interest/transfer
   types Alpaca documents) is summed and must equal `/account` cash; signed fill
   quantities must equal `/positions`. No price is involved, so any difference
   is a missing or unknown activity. Activity types this module does not know,
   and quantity-moving ones (JNLS, splits, reorganisations), are rejected rather
   than ignored.
2. **Past sessions are priced at the SIP daily close, tolerance $1.** Broker
   portfolio-history equity equals cash plus held lots at the consolidated
   (SIP) close on 119 of 122 sessions to the cent; IEX closes miss by $6 median
   and up to $100, so IEX is not used even though it is the live quote feed.
   Alpaca serves SIP bars only for data older than 15 minutes, so today's
   session is checked through cash and holdings only and the close check
   follows a session later. $1 absorbs fractional-cent price rounding and
   nothing else.
3. **Explained differences live in `memory/RECONCILIATION-EXCEPTIONS.json`,
   keyed by session, with the observed diff and a reason.** The three
   historical misses (2026-05-04, 2026-06-02, 2026-07-29) are broker 1D
   snapshot artefacts: the neighbouring sessions reconcile to the cent and one
   repeats the prior day's equity verbatim. A session is explained only while
   the live diff still matches the recorded one, so an exception cannot mask a
   new problem. Anything else beyond tolerance is UNEXPLAINED and the script
   (`scripts/reconcile_equity.py`) exits 4, which stops `daily-summary` before it writes the EOD snapshot.

## Consequences

- A missing, unknown or quantity-moving activity fails the check; nothing is
  silently skipped.
- Today's session is proved by cash and holdings alone; its close-price check
  runs one session later.
- An unexplained difference halts `daily-summary` (`reconcile_equity.py` exit 4) before it writes
  the EOD snapshot: a reconciliation failure leaves a gap in the trade log,
  not a wrong figure.
- Each new explained difference needs an entry in
  `memory/RECONCILIATION-EXCEPTIONS.json`, and an entry stops covering its
  session once the live diff changes.

## Considered and rejected

Widening the tolerance to cover the three misses
(hides real $800 gaps); reconciling only the latest session (loses the proof
that cash flows explain the whole history); committing the daily output
(the check is reproducible from broker data, so the verdict in the EOD email
and the trade-log notes is enough).

## Amendment 2026-12-06: a history point's session is its Eastern date

Alpaca stamps each 1D portfolio-history point at the end of extended hours,
Eastern time, on the session it describes: 20:00 ET (01:00Z or 00:00Z next
day) on a regular session, 17:00 ET (22:00Z same day) on an early close. The
rule "shift every point back one UTC day" held for every regular session but
dated the 2026-11-27 early close to 2026-11-26 (Thanksgiving), which SIP cannot
price; `daily-summary` stopped from 2026-11-30 to 2026-12-06. `session_equity`
now takes the Eastern date of the stamp and hard-fails on a point that lands on
a closed day or on a second point for one session. A missing SIP close is
always an error; no other day's close is borrowed. Verified live on 2026-12-06:
161 sessions, 158 to the cent, the three recorded exceptions unchanged.

Considered and rejected: pricing a closed-day point at the prior close (PR #233
as first written; it treated a mis-dated point as a holiday and would still
have failed by $416.87 against the real Black Friday equity), and an exception
entry for 2026-11-26 (records a parser bug as a broker artefact).

A session with no EOD snapshot is not an exception. The daily-summary runs of
2026-11-30..12-03 stopped before writing one, but those sessions rebuild from
broker history to the cent, so there is no equity diff to record; the gap stays
in TRADE-LOG unfilled (a backfill would invent stop and hwm values nobody
observed), explained in the next snapshot's notes, as the 04-28/29, 05-11 and
06-15/16 gaps were (ticket #241).
