---
type: routine
tags:
  - routine
---

# Routine daily-summary

Up: [[Routines]] · [[Home]]

Source: `routines/daily-summary.md`.

## Steps (quoted, first clause)

- STEP 0 — SYNC TO LATEST MAIN
- STEP 0b — RUN RECORD START
- STEP 0c — SESSION CLOCK
- STEP 1 — Read memory for continuity
- STEP 2 — Pull final state of the day
- STEP 2a — BROKER RECORDS
- STEP 2b — Unfinished intents
- STEP 3 — Compute metrics
- STEP 4 — Append EOD snapshot to memory/TRADE-LOG
- STEP 5 — Send ONE email
- STEP 6 — COMMIT, PUSH, VERIFY

Decisions it cites: [[adr/0010-account-wide-lease-reservations-and-intent-recovery|ADR 0010]], [[adr/0012-run-records-live-in-the-state-store|ADR 0012]], [[adr/0016-routines-refuse-outside-their-session-window-on-the-broker-clock|ADR 0016]].

## Linked notes

### Runs

- [[runs/daily-summary-20261012T201439Z-fe1f5e|daily-summary-20261012T201439Z-fe1f5e]]
- [[runs/daily-summary-20261013T201452Z-a7142a|daily-summary-20261013T201452Z-a7142a]]
- [[runs/daily-summary-20261014T201409Z-10fbf0|daily-summary-20261014T201409Z-10fbf0]]
- [[runs/daily-summary-20261015T201408Z-16dd3a|daily-summary-20261015T201408Z-16dd3a]]
- [[runs/daily-summary-20261016T201419Z-0d4df6|daily-summary-20261016T201419Z-0d4df6]]
- [[runs/daily-summary-20261019T201348Z-aed0cb|daily-summary-20261019T201348Z-aed0cb]]
- [[runs/daily-summary-20261020T201050Z-f9e1f6|daily-summary-20261020T201050Z-f9e1f6]]
- [[runs/daily-summary-20261021T201002Z-528f43|daily-summary-20261021T201002Z-528f43]]
- [[runs/daily-summary-20261022T201036Z-50adab|daily-summary-20261022T201036Z-50adab]]
- [[runs/daily-summary-20261023T200957Z-6f0779|daily-summary-20261023T200957Z-6f0779]]
- [[runs/daily-summary-20261026T201025Z-30ee8d|daily-summary-20261026T201025Z-30ee8d]]
- [[runs/daily-summary-20261027T201206Z-efb78f|daily-summary-20261027T201206Z-efb78f]]
- [[runs/daily-summary-20261028T201341Z-136d16|daily-summary-20261028T201341Z-136d16]]
- [[runs/daily-summary-20261029T201442Z-093ac5|daily-summary-20261029T201442Z-093ac5]]
- [[runs/daily-summary-20261030T201019Z-c9e846|daily-summary-20261030T201019Z-c9e846]]
- [[runs/daily-summary-20261102T201131Z-d3c20e|daily-summary-20261102T201131Z-d3c20e]]
- [[runs/daily-summary-20261104T201045Z-d39347|daily-summary-20261104T201045Z-d39347]]
- [[runs/daily-summary-20261105T201022Z-9aa1ff|daily-summary-20261105T201022Z-9aa1ff]]
- [[runs/daily-summary-20261106T201008Z-73c658|daily-summary-20261106T201008Z-73c658]]
- [[runs/daily-summary-20261109T201029Z-9ec83a|daily-summary-20261109T201029Z-9ec83a]]
- [[runs/daily-summary-20261110T201116Z-5731ea|daily-summary-20261110T201116Z-5731ea]]
- [[runs/daily-summary-20261111T201006Z-1261e9|daily-summary-20261111T201006Z-1261e9]]
- [[runs/daily-summary-20261112T201019Z-971e98|daily-summary-20261112T201019Z-971e98]]
- [[runs/daily-summary-20261113T201034Z-57ba7e|daily-summary-20261113T201034Z-57ba7e]]
- [[runs/daily-summary-20261116T201046Z-01912e|daily-summary-20261116T201046Z-01912e]]
- [[runs/daily-summary-20261117T201036Z-428285|daily-summary-20261117T201036Z-428285]]
- [[runs/daily-summary-20261118T201016Z-d369b2|daily-summary-20261118T201016Z-d369b2]]
- [[runs/daily-summary-20261119T201001Z-98bedb|daily-summary-20261119T201001Z-98bedb]]
- [[runs/daily-summary-20261120T201013Z-9c5a5d|daily-summary-20261120T201013Z-9c5a5d]]
- [[runs/daily-summary-20261123T201010Z-67a9f1|daily-summary-20261123T201010Z-67a9f1]]
- [[runs/daily-summary-20261124T200944Z-748518|daily-summary-20261124T200944Z-748518]]
- [[runs/daily-summary-20261125T200944Z-d7687e|daily-summary-20261125T200944Z-d7687e]]
- [[runs/daily-summary-20261126T200942Z-f2df35|daily-summary-20261126T200942Z-f2df35]]
- [[runs/daily-summary-20261127T200935Z-e8e36f|daily-summary-20261127T200935Z-e8e36f]]
- [[runs/daily-summary-20261130T200952Z-c85213|daily-summary-20261130T200952Z-c85213]]
- [[runs/daily-summary-20261201T201017Z-44cad2|daily-summary-20261201T201017Z-44cad2]]
- [[runs/daily-summary-20261202T200943Z-bdcd28|daily-summary-20261202T200943Z-bdcd28]]
- [[runs/daily-summary-20261203T200953Z-fbb8a2|daily-summary-20261203T200953Z-fbb8a2]]
- [[runs/daily-summary-20261204T200926Z-0fb30f|daily-summary-20261204T200926Z-0fb30f]]
- [[runs/daily-summary-20261206T092329Z-11edc1|daily-summary-20261206T092329Z-11edc1]]
- [[runs/daily-summary-20261206T093002Z-bc3f79|daily-summary-20261206T093002Z-bc3f79]]
- [[runs/daily-summary-20261207T200922Z-7bb834|daily-summary-20261207T200922Z-7bb834]]
- [[runs/daily-summary-20261208T210927Z-f6717f|daily-summary-20261208T210927Z-f6717f]]
- [[runs/daily-summary-20261209T210918Z-2e1138|daily-summary-20261209T210918Z-2e1138]]
- [[runs/daily-summary-20261210T210925Z-297c2a|daily-summary-20261210T210925Z-297c2a]]
- [[runs/daily-summary-20261211T210919Z-7996d8|daily-summary-20261211T210919Z-7996d8]]
- [[runs/daily-summary-20261214T210919Z-93d966|daily-summary-20261214T210919Z-93d966]]
- [[runs/daily-summary-20261215T210925Z-fd11da|daily-summary-20261215T210925Z-fd11da]]
- [[runs/daily-summary-20261216T210926Z-3577d8|daily-summary-20261216T210926Z-3577d8]]
- [[runs/daily-summary-20261217T210925Z-668401|daily-summary-20261217T210925Z-668401]]
- [[runs/daily-summary-20261218T210923Z-fa6efd|daily-summary-20261218T210923Z-fa6efd]]
- [[runs/daily-summary-20261221T210925Z-65386e|daily-summary-20261221T210925Z-65386e]]
- [[runs/daily-summary-20261222T210925Z-5e3ebc|daily-summary-20261222T210925Z-5e3ebc]]
- [[runs/daily-summary-20261223T210930Z-d14939|daily-summary-20261223T210930Z-d14939]]
- [[runs/daily-summary-20261224T210925Z-1353f7|daily-summary-20261224T210925Z-1353f7]]
- [[runs/daily-summary-20261225T210926Z-d8b7d9|daily-summary-20261225T210926Z-d8b7d9]]
- [[runs/daily-summary-20261228T210929Z-9874e8|daily-summary-20261228T210929Z-9874e8]]
- [[runs/daily-summary-20261229T210933Z-2c4e9c|daily-summary-20261229T210933Z-2c4e9c]]
- [[runs/daily-summary-20261230T210919Z-a11c26|daily-summary-20261230T210919Z-a11c26]]
- [[runs/daily-summary-20261231T210920Z-e65086|daily-summary-20261231T210920Z-e65086]]
