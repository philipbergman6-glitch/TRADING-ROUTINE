---
type: routine
tags:
  - routine
---

# Routine pre-market

Up: [[Routines]] · [[Home]]

Source: `routines/pre-market.md`.

## Steps (quoted, first clause)

- STEP 0 — SYNC TO LATEST MAIN
- STEP 0b — RUN RECORD START
- STEP 1 — Read memory for context
- STEP 2 — Pull live account state
- STEP 2b — Unfinished intents
- STEP 2c — Deployment backstop
- STEP 3 — Research market context via Perplexity
- STEP 4 — Write a dated entry to memory/RESEARCH-LOG
- STEP 5 — Notification
- STEP 6 — COMMIT, PUSH, VERIFY

Decisions it cites: [[adr/0010-account-wide-lease-reservations-and-intent-recovery|ADR 0010]], [[adr/0012-run-records-live-in-the-state-store|ADR 0012]].

## Linked notes

### Runs

- [[runs/pre-market-20261013T113314Z-54bdd3|pre-market-20261013T113314Z-54bdd3]]
- [[runs/pre-market-20261014T113250Z-b97851|pre-market-20261014T113250Z-b97851]]
- [[runs/pre-market-20261015T113310Z-f307d0|pre-market-20261015T113310Z-f307d0]]
- [[runs/pre-market-20261016T113253Z-cfea06|pre-market-20261016T113253Z-cfea06]]
- [[runs/pre-market-20261018T072401Z-c78172|pre-market-20261018T072401Z-c78172]]
- [[runs/pre-market-20261019T113313Z-26117d|pre-market-20261019T113313Z-26117d]]
- [[runs/pre-market-20261020T113322Z-4533a9|pre-market-20261020T113322Z-4533a9]]
- [[runs/pre-market-20261021T113259Z-399cc3|pre-market-20261021T113259Z-399cc3]]
- [[runs/pre-market-20261022T113305Z-a9d875|pre-market-20261022T113305Z-a9d875]]
- [[runs/pre-market-20261023T113321Z-809b59|pre-market-20261023T113321Z-809b59]]
- [[runs/pre-market-20261026T113316Z-1390b0|pre-market-20261026T113316Z-1390b0]]
- [[runs/pre-market-20261027T113314Z-82eb46|pre-market-20261027T113314Z-82eb46]]
- [[runs/pre-market-20261028T113527Z-ef814a|pre-market-20261028T113527Z-ef814a]]
- [[runs/pre-market-20261029T113451Z-02030d|pre-market-20261029T113451Z-02030d]]
- [[runs/pre-market-20261030T113339Z-047892|pre-market-20261030T113339Z-047892]]
- [[runs/pre-market-20261102T113341Z-8ca1d2|pre-market-20261102T113341Z-8ca1d2]]
- [[runs/pre-market-20261103T113257Z-780f77|pre-market-20261103T113257Z-780f77]]
- [[runs/pre-market-20261104T113253Z-ce6c17|pre-market-20261104T113253Z-ce6c17]]
- [[runs/pre-market-20261105T113319Z-05a989|pre-market-20261105T113319Z-05a989]]
- [[runs/pre-market-20261106T113253Z-feb4e8|pre-market-20261106T113253Z-feb4e8]]
- [[runs/pre-market-20261109T113321Z-5f1310|pre-market-20261109T113321Z-5f1310]]
- [[runs/pre-market-20261110T113256Z-c2ddc7|pre-market-20261110T113256Z-c2ddc7]]
- [[runs/pre-market-20261111T113257Z-0cf503|pre-market-20261111T113257Z-0cf503]]
- [[runs/pre-market-20261112T113258Z-d8bce5|pre-market-20261112T113258Z-d8bce5]]
- [[runs/pre-market-20261113T113305Z-adfd59|pre-market-20261113T113305Z-adfd59]]
- [[runs/pre-market-20261116T113250Z-2a09e0|pre-market-20261116T113250Z-2a09e0]]
- [[runs/pre-market-20261117T113242Z-b0dd3b|pre-market-20261117T113242Z-b0dd3b]]
- [[runs/pre-market-20261118T113302Z-2fb453|pre-market-20261118T113302Z-2fb453]]
- [[runs/pre-market-20261119T113306Z-cd5502|pre-market-20261119T113306Z-cd5502]]
- [[runs/pre-market-20261120T113312Z-ebd10c|pre-market-20261120T113312Z-ebd10c]]
- [[runs/pre-market-20261123T113318Z-c58dcb|pre-market-20261123T113318Z-c58dcb]]
- [[runs/pre-market-20261124T113325Z-08309d|pre-market-20261124T113325Z-08309d]]
- [[runs/pre-market-20261125T113327Z-b54f92|pre-market-20261125T113327Z-b54f92]]
- [[runs/pre-market-20261126T113301Z-49f784|pre-market-20261126T113301Z-49f784]]
- [[runs/pre-market-20261127T113319Z-064304|pre-market-20261127T113319Z-064304]]
- [[runs/pre-market-20261130T113335Z-0cb856|pre-market-20261130T113335Z-0cb856]]
- [[runs/pre-market-20261201T113304Z-eca45f|pre-market-20261201T113304Z-eca45f]]
- [[runs/pre-market-20261202T113256Z-1df94a|pre-market-20261202T113256Z-1df94a]]
- [[runs/pre-market-20261203T113313Z-a99dbf|pre-market-20261203T113313Z-a99dbf]]
- [[runs/pre-market-20261204T113248Z-e3a9d3|pre-market-20261204T113248Z-e3a9d3]]
- [[runs/pre-market-20261207T113236Z-ee345a|pre-market-20261207T113236Z-ee345a]]
- [[runs/pre-market-20261208T113231Z-b0ea66|pre-market-20261208T113231Z-b0ea66]]
- [[runs/pre-market-20261209T113229Z-9acc39|pre-market-20261209T113229Z-9acc39]]
- [[runs/pre-market-20261210T113235Z-cc6c45|pre-market-20261210T113235Z-cc6c45]]
- [[runs/pre-market-20261211T113244Z-ab0045|pre-market-20261211T113244Z-ab0045]]
- [[runs/pre-market-20261214T113230Z-3a4cdf|pre-market-20261214T113230Z-3a4cdf]]
- [[runs/pre-market-20261215T113235Z-db58b4|pre-market-20261215T113235Z-db58b4]]
- [[runs/pre-market-20261216T113231Z-ac0a9b|pre-market-20261216T113231Z-ac0a9b]]
- [[runs/pre-market-20261217T113227Z-20b425|pre-market-20261217T113227Z-20b425]]
- [[runs/pre-market-20261218T113247Z-4e4e68|pre-market-20261218T113247Z-4e4e68]]
- [[runs/pre-market-20261221T113231Z-78ba94|pre-market-20261221T113231Z-78ba94]]
- [[runs/pre-market-20261222T113235Z-9f185d|pre-market-20261222T113235Z-9f185d]]
- [[runs/pre-market-20261223T113239Z-0a4231|pre-market-20261223T113239Z-0a4231]]
- [[runs/pre-market-20261224T113233Z-0c1f2c|pre-market-20261224T113233Z-0c1f2c]]
- [[runs/pre-market-20261225T113236Z-a44d4d|pre-market-20261225T113236Z-a44d4d]]
- [[runs/pre-market-20261228T113234Z-3006ed|pre-market-20261228T113234Z-3006ed]]
- [[runs/pre-market-20261229T113228Z-d0dac3|pre-market-20261229T113228Z-d0dac3]]
- [[runs/pre-market-20261230T113238Z-5cd1cc|pre-market-20261230T113238Z-5cd1cc]]
- [[runs/pre-market-20261231T113230Z-7da7a7|pre-market-20261231T113230Z-7da7a7]]
