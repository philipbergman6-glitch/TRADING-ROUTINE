---
type: routine
tags:
  - routine
---

# Routine midday

Up: [[Routines]] · [[Home]]

Source: `routines/midday.md`.

## Steps (quoted, first clause)

- STEP 0 — SYNC TO LATEST MAIN
- STEP 0b — RUN RECORD START
- STEP 0c — STRATEGY VERSION
- STEP 1 — Read memory so you know what's open and why
- STEP 2 — Pull current state
- STEP 2b — On-entry ADR 0002 convergence
- STEP 2c — Renew expiring protective stops
- STEP 3 — Cut losers immediately
- STEP 4 — Tighten trailing stops on winners
- STEP 5 — Thesis check
- STEP 6 — Optional intraday research via Perplexity if something is moving
- STEP 7 — Notification
- STEP 8 — COMMIT, PUSH, VERIFY

Decisions it cites: [[adr/0002-buy-protection-uses-oto-with-a-fixed-leg-converted-to-trailing|ADR 0002]], [[adr/0004-durable-intent-lives-in-a-committed-state-file|ADR 0004]], [[adr/0005-intent-attempt-and-position-lifecycle-identity|ADR 0005]], [[adr/0007-protection-check-service-level|ADR 0007]], [[adr/0010-account-wide-lease-reservations-and-intent-recovery|ADR 0010]], [[adr/0011-mutations-bind-to-the-approved-strategy-version|ADR 0011]], [[adr/0012-run-records-live-in-the-state-store|ADR 0012]].

## Linked notes

### Runs

- [[runs/midday-20261019T171051Z-67d107|midday-20261019T171051Z-67d107]]
- [[runs/midday-20261020T170554Z-389684|midday-20261020T170554Z-389684]]
- [[runs/midday-20261021T170538Z-182703|midday-20261021T170538Z-182703]]
- [[runs/midday-20261022T170445Z-f666d3|midday-20261022T170445Z-f666d3]]
- [[runs/midday-20261023T170437Z-fa4072|midday-20261023T170437Z-fa4072]]
- [[runs/midday-20261026T170551Z-7c4527|midday-20261026T170551Z-7c4527]]
- [[runs/midday-20261027T170622Z-946f23|midday-20261027T170622Z-946f23]]
- [[runs/midday-20261028T170456Z-581b74|midday-20261028T170456Z-581b74]]
- [[runs/midday-20261029T170510Z-98a9e6|midday-20261029T170510Z-98a9e6]]
- [[runs/midday-20261030T170550Z-c615df|midday-20261030T170550Z-c615df]]
- [[runs/midday-20261102T170748Z-fe36b9|midday-20261102T170748Z-fe36b9]]
- [[runs/midday-20261103T170432Z-2d3d0a|midday-20261103T170432Z-2d3d0a]]
- [[runs/midday-20261104T170448Z-27d896|midday-20261104T170448Z-27d896]]
- [[runs/midday-20261105T170448Z-328886|midday-20261105T170448Z-328886]]
- [[runs/midday-20261106T170536Z-0cca10|midday-20261106T170536Z-0cca10]]
- [[runs/midday-20261109T170444Z-8ce8d3|midday-20261109T170444Z-8ce8d3]]
- [[runs/midday-20261110T170446Z-507b28|midday-20261110T170446Z-507b28]]
- [[runs/midday-20261111T170442Z-692605|midday-20261111T170442Z-692605]]
- [[runs/midday-20261112T170442Z-08eabe|midday-20261112T170442Z-08eabe]]
- [[runs/midday-20261113T170453Z-ac249d|midday-20261113T170453Z-ac249d]]
- [[runs/midday-20261116T170441Z-2a3647|midday-20261116T170441Z-2a3647]]
- [[runs/midday-20261117T170435Z-79acbc|midday-20261117T170435Z-79acbc]]
- [[runs/midday-20261118T170438Z-4de08e|midday-20261118T170438Z-4de08e]]
- [[runs/midday-20261119T170425Z-f8e055|midday-20261119T170425Z-f8e055]]
- [[runs/midday-20261120T170431Z-6e8a77|midday-20261120T170431Z-6e8a77]]
- [[runs/midday-20261123T170456Z-772a44|midday-20261123T170456Z-772a44]]
- [[runs/midday-20261124T170438Z-ca48ed|midday-20261124T170438Z-ca48ed]]
- [[runs/midday-20261125T170448Z-0250cd|midday-20261125T170448Z-0250cd]]
- [[runs/midday-20261126T170502Z-c2d445|midday-20261126T170502Z-c2d445]]
- [[runs/midday-20261127T170449Z-a33261|midday-20261127T170449Z-a33261]]
- [[runs/midday-20261130T170442Z-503308|midday-20261130T170442Z-503308]]
- [[runs/midday-20261201T170436Z-5c7b65|midday-20261201T170436Z-5c7b65]]
- [[runs/midday-20261202T170440Z-2ea160|midday-20261202T170440Z-2ea160]]
- [[runs/midday-20261203T170509Z-74ddd8|midday-20261203T170509Z-74ddd8]]
- [[runs/midday-20261204T170359Z-16b28a|midday-20261204T170359Z-16b28a]]
- [[runs/midday-20261207T170404Z-5f5495|midday-20261207T170404Z-5f5495]]
- [[runs/midday-20261208T170348Z-ebcca2|midday-20261208T170348Z-ebcca2]]
- [[runs/midday-20261209T170357Z-597db3|midday-20261209T170357Z-597db3]]
- [[runs/midday-20261210T170401Z-7b9ff8|midday-20261210T170401Z-7b9ff8]]
- [[runs/midday-20261211T170355Z-63a838|midday-20261211T170355Z-63a838]]
- [[runs/midday-20261214T170353Z-cef392|midday-20261214T170353Z-cef392]]
- [[runs/midday-20261215T170359Z-b0d4d5|midday-20261215T170359Z-b0d4d5]]
- [[runs/midday-20261216T170421Z-5bfac0|midday-20261216T170421Z-5bfac0]]
- [[runs/midday-20261217T170403Z-47a545|midday-20261217T170403Z-47a545]]
- [[runs/midday-20261218T170353Z-37ad00|midday-20261218T170353Z-37ad00]]
- [[runs/midday-20261221T170359Z-22bed1|midday-20261221T170359Z-22bed1]]
- [[runs/midday-20261222T170354Z-842417|midday-20261222T170354Z-842417]]
- [[runs/midday-20261223T170402Z-c2abc6|midday-20261223T170402Z-c2abc6]]
- [[runs/midday-20261224T170402Z-395997|midday-20261224T170402Z-395997]]
- [[runs/midday-20261225T170403Z-20bd16|midday-20261225T170403Z-20bd16]]
- [[runs/midday-20261228T170350Z-99a966|midday-20261228T170350Z-99a966]]
- [[runs/midday-20261229T170353Z-5a9df1|midday-20261229T170353Z-5a9df1]]
- [[runs/midday-20261230T170355Z-0ae810|midday-20261230T170355Z-0ae810]]
- [[runs/midday-20261231T170358Z-538c55|midday-20261231T170358Z-538c55]]
