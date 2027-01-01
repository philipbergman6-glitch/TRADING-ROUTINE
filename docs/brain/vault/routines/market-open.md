---
type: routine
tags:
  - routine
---

# Routine market-open

Up: [[Routines]] · [[Home]]

Source: `routines/market-open.md`.

## Steps (quoted, first clause)

- STEP 0 — SYNC TO LATEST MAIN
- STEP 0b — RUN RECORD START
- STEP 0c — STRATEGY VERSION
- STEP 0d — SESSION CLOCK
- STEP 1 — Read memory for today's plan
- STEP 2 — Re-validate with live data
- STEP 2b — On-entry ADR 0002 convergence
- STEP 2b-ii — Coverage re-verification
- STEP 2c — Deployment backstop
- STEP 3 — Validate EVERY buy through the risk engine BEFORE placing it
- STEP 4 — Execute the buy as one OTO
- STEP 5 — Convert the fixed OTO leg to the trailing stop GTC
- STEP 6 — Append today's Market-Open entry to memory/TRADE-LOG
- STEP 7 — Notification
- STEP 8 — COMMIT, PUSH, VERIFY

Decisions it cites: [[adr/0002-buy-protection-uses-oto-with-a-fixed-leg-converted-to-trailing|ADR 0002]], [[adr/0004-durable-intent-lives-in-a-committed-state-file|ADR 0004]], [[adr/0005-intent-attempt-and-position-lifecycle-identity|ADR 0005]], [[adr/0007-protection-check-service-level|ADR 0007]], [[adr/0010-account-wide-lease-reservations-and-intent-recovery|ADR 0010]], [[adr/0011-mutations-bind-to-the-approved-strategy-version|ADR 0011]], [[adr/0012-run-records-live-in-the-state-store|ADR 0012]], [[adr/0016-routines-refuse-outside-their-session-window-on-the-broker-clock|ADR 0016]].

## Linked notes

### Runs

- [[runs/market-open-20261015T133553Z-a47d04|market-open-20261015T133553Z-a47d04]]
- [[runs/market-open-20261019T133552Z-91d245|market-open-20261019T133552Z-91d245]]
- [[runs/market-open-20261020T133401Z-41cdef|market-open-20261020T133401Z-41cdef]]
- [[runs/market-open-20261021T133357Z-e85cec|market-open-20261021T133357Z-e85cec]]
- [[runs/market-open-20261022T133326Z-b1bba7|market-open-20261022T133326Z-b1bba7]]
- [[runs/market-open-20261023T133401Z-a490d8|market-open-20261023T133401Z-a490d8]]
- [[runs/market-open-20261026T134151Z-64f2b4|market-open-20261026T134151Z-64f2b4]]
- [[runs/market-open-20261027T133513Z-deab41|market-open-20261027T133513Z-deab41]]
- [[runs/market-open-20261028T134412Z-d4ac9e|market-open-20261028T134412Z-d4ac9e]]
- [[runs/market-open-20261029T134351Z-34cfda|market-open-20261029T134351Z-34cfda]]
- [[runs/market-open-20261030T133339Z-1af823|market-open-20261030T133339Z-1af823]]
- [[runs/market-open-20261102T141442Z-7bb22a|market-open-20261102T141442Z-7bb22a]]
- [[runs/market-open-20261103T133327Z-8a849c|market-open-20261103T133327Z-8a849c]]
- [[runs/market-open-20261104T133340Z-b1de12|market-open-20261104T133340Z-b1de12]]
- [[runs/market-open-20261105T133347Z-2a68d3|market-open-20261105T133347Z-2a68d3]]
- [[runs/market-open-20261106T133405Z-b4199f|market-open-20261106T133405Z-b4199f]]
- [[runs/market-open-20261109T133439Z-ecbd52|market-open-20261109T133439Z-ecbd52]]
- [[runs/market-open-20261110T133418Z-8b558e|market-open-20261110T133418Z-8b558e]]
- [[runs/market-open-20261111T133338Z-f4340b|market-open-20261111T133338Z-f4340b]]
- [[runs/market-open-20261112T133336Z-668c3c|market-open-20261112T133336Z-668c3c]]
- [[runs/market-open-20261113T151340Z-629878|market-open-20261113T151340Z-629878]]
- [[runs/market-open-20261116T133405Z-dcab27|market-open-20261116T133405Z-dcab27]]
- [[runs/market-open-20261117T133336Z-6c6ecc|market-open-20261117T133336Z-6c6ecc]]
- [[runs/market-open-20261118T133338Z-3c25a8|market-open-20261118T133338Z-3c25a8]]
- [[runs/market-open-20261119T133324Z-344116|market-open-20261119T133324Z-344116]]
- [[runs/market-open-20261120T133342Z-2b2a09|market-open-20261120T133342Z-2b2a09]]
- [[runs/market-open-20261123T133401Z-9a568c|market-open-20261123T133401Z-9a568c]]
- [[runs/market-open-20261124T133405Z-478454|market-open-20261124T133405Z-478454]]
- [[runs/market-open-20261125T133431Z-f51a56|market-open-20261125T133431Z-f51a56]]
- [[runs/market-open-20261126T133401Z-1547b6|market-open-20261126T133401Z-1547b6]]
- [[runs/market-open-20261127T133338Z-855293|market-open-20261127T133338Z-855293]]
- [[runs/market-open-20261130T133348Z-468e65|market-open-20261130T133348Z-468e65]]
- [[runs/market-open-20261201T133320Z-d6a056|market-open-20261201T133320Z-d6a056]]
- [[runs/market-open-20261202T133401Z-196507|market-open-20261202T133401Z-196507]]
- [[runs/market-open-20261203T133333Z-c6ab78|market-open-20261203T133333Z-c6ab78]]
- [[runs/market-open-20261204T133316Z-6db8ca|market-open-20261204T133316Z-6db8ca]]
- [[runs/market-open-20261207T133319Z-051409|market-open-20261207T133319Z-051409]]
- [[runs/market-open-20261208T143215Z-a9c223|market-open-20261208T143215Z-a9c223]]
- [[runs/market-open-20261209T143314Z-629ae6|market-open-20261209T143314Z-629ae6]]
- [[runs/market-open-20261210T143312Z-24cc43|market-open-20261210T143312Z-24cc43]]
- [[runs/market-open-20261211T143315Z-96edb6|market-open-20261211T143315Z-96edb6]]
- [[runs/market-open-20261214T143311Z-31d5b5|market-open-20261214T143311Z-31d5b5]]
- [[runs/market-open-20261215T143306Z-a57e8b|market-open-20261215T143306Z-a57e8b]]
- [[runs/market-open-20261216T143321Z-4f023a|market-open-20261216T143321Z-4f023a]]
- [[runs/market-open-20261217T143318Z-3ff760|market-open-20261217T143318Z-3ff760]]
- [[runs/market-open-20261218T143314Z-a79893|market-open-20261218T143314Z-a79893]]
- [[runs/market-open-20261221T143308Z-433e88|market-open-20261221T143308Z-433e88]]
- [[runs/market-open-20261222T143315Z-8fc3e4|market-open-20261222T143315Z-8fc3e4]]
- [[runs/market-open-20261223T143319Z-1515e2|market-open-20261223T143319Z-1515e2]]
- [[runs/market-open-20261224T143313Z-e89082|market-open-20261224T143313Z-e89082]]
- [[runs/market-open-20261225T143310Z-1f22fa|market-open-20261225T143310Z-1f22fa]]
- [[runs/market-open-20261228T143322Z-4d569b|market-open-20261228T143322Z-4d569b]]
- [[runs/market-open-20261229T143314Z-4d6ccd|market-open-20261229T143314Z-4d6ccd]]
- [[runs/market-open-20261230T143321Z-584e56|market-open-20261230T143321Z-584e56]]
- [[runs/market-open-20261231T143321Z-165747|market-open-20261231T143321Z-165747]]
