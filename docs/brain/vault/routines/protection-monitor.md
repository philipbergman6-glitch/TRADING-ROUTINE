---
type: routine
tags:
  - routine
---

# Routine protection-monitor

Up: [[Routines]] · [[Home]]

Source: `scripts/protection_monitor.py`.

## What it does (quoted)

> Independent protection monitor: runs without Claude and without the ledger.

Decisions it cites: [[adr/0007-protection-check-service-level|ADR 0007]], [[adr/0010-account-wide-lease-reservations-and-intent-recovery|ADR 0010]], [[adr/0011-mutations-bind-to-the-approved-strategy-version|ADR 0011]].

## Linked notes

### Runs

- [[runs/protection-monitor-20261012T213829Z-783273|protection-monitor-20261012T213829Z-783273]]
- [[runs/protection-monitor-20261013T194724Z-242c44|protection-monitor-20261013T194724Z-242c44]]
- [[runs/protection-monitor-20261013T233947Z-2ed2f8|protection-monitor-20261013T233947Z-2ed2f8]]
- [[runs/protection-monitor-20261014T175117Z-eb445b|protection-monitor-20261014T175117Z-eb445b]]
- [[runs/protection-monitor-20261014T212424Z-01d3da|protection-monitor-20261014T212424Z-01d3da]]
- [[runs/protection-monitor-20261015T174030Z-2eae56|protection-monitor-20261015T174030Z-2eae56]]
- [[runs/protection-monitor-20261015T210619Z-70bdad|protection-monitor-20261015T210619Z-70bdad]]
- [[runs/protection-monitor-20261016T171356Z-504d2d|protection-monitor-20261016T171356Z-504d2d]]
- [[runs/protection-monitor-20261016T200117Z-82920f|protection-monitor-20261016T200117Z-82920f]]
- [[runs/protection-monitor-20261016T225753Z-14c86a|protection-monitor-20261016T225753Z-14c86a]]
- [[runs/protection-monitor-20261019T190918Z-a75fb8|protection-monitor-20261019T190918Z-a75fb8]]
- [[runs/protection-monitor-20261019T230049Z-9bf29d|protection-monitor-20261019T230049Z-9bf29d]]
- [[runs/protection-monitor-20261020T175008Z-409e43|protection-monitor-20261020T175008Z-409e43]]
- [[runs/protection-monitor-20261020T212413Z-fd4d5f|protection-monitor-20261020T212413Z-fd4d5f]]
- [[runs/protection-monitor-20261021T175647Z-31e9c3|protection-monitor-20261021T175647Z-31e9c3]]
- [[runs/protection-monitor-20261021T213155Z-3e9312|protection-monitor-20261021T213155Z-3e9312]]
- [[runs/protection-monitor-20261022T175323Z-a31e9d|protection-monitor-20261022T175323Z-a31e9d]]
- [[runs/protection-monitor-20261022T212018Z-5417c0|protection-monitor-20261022T212018Z-5417c0]]
- [[runs/protection-monitor-20261023T174705Z-435086|protection-monitor-20261023T174705Z-435086]]
- [[runs/protection-monitor-20261023T211037Z-81b55a|protection-monitor-20261023T211037Z-81b55a]]
- [[runs/protection-monitor-20261026T190450Z-0b6daf|protection-monitor-20261026T190450Z-0b6daf]]
- [[runs/protection-monitor-20261026T231542Z-2f6b6a|protection-monitor-20261026T231542Z-2f6b6a]]
- [[runs/protection-monitor-20261027T183603Z-917e46|protection-monitor-20261027T183603Z-917e46]]
- [[runs/protection-monitor-20261027T225256Z-9779eb|protection-monitor-20261027T225256Z-9779eb]]
- [[runs/protection-monitor-20261028T184214Z-a11db8|protection-monitor-20261028T184214Z-a11db8]]
- [[runs/protection-monitor-20261028T225952Z-3388f3|protection-monitor-20261028T225952Z-3388f3]]
- [[runs/protection-monitor-20261029T185036Z-e11f0a|protection-monitor-20261029T185036Z-e11f0a]]
- [[runs/protection-monitor-20261029T230818Z-57a2fb|protection-monitor-20261029T230818Z-57a2fb]]
- [[runs/protection-monitor-20261030T182802Z-d27636|protection-monitor-20261030T182802Z-d27636]]
- [[runs/protection-monitor-20261030T223600Z-bd2963|protection-monitor-20261030T223600Z-bd2963]]
- [[runs/protection-monitor-20261102T221316Z-1e63fd|protection-monitor-20261102T221316Z-1e63fd]]
- [[runs/protection-monitor-20261103T195934Z-8eb32c|protection-monitor-20261103T195934Z-8eb32c]]
- [[runs/protection-monitor-20261104T003339Z-4ad96f|protection-monitor-20261104T003339Z-4ad96f]]
- [[runs/protection-monitor-20261104T201954Z-1e84e0|protection-monitor-20261104T201954Z-1e84e0]]
- [[runs/protection-monitor-20261105T005909Z-3bade1|protection-monitor-20261105T005909Z-3bade1]]
- [[runs/protection-monitor-20261105T203014Z-437192|protection-monitor-20261105T203014Z-437192]]
- [[runs/protection-monitor-20261106T195319Z-e48552|protection-monitor-20261106T195319Z-e48552]]
- [[runs/protection-monitor-20261106T235945Z-c1e07e|protection-monitor-20261106T235945Z-c1e07e]]
- [[runs/protection-monitor-20261109T225441Z-e408b2|protection-monitor-20261109T225441Z-e408b2]]
- [[runs/protection-monitor-20261110T202040Z-a77ae3|protection-monitor-20261110T202040Z-a77ae3]]
- [[runs/protection-monitor-20261111T004803Z-4d4969|protection-monitor-20261111T004803Z-4d4969]]
- [[runs/protection-monitor-20261111T200350Z-c6982d|protection-monitor-20261111T200350Z-c6982d]]
- [[runs/protection-monitor-20261112T015815Z-0ac71d|protection-monitor-20261112T015815Z-0ac71d]]
- [[runs/protection-monitor-20261112T204125Z-1cf705|protection-monitor-20261112T204125Z-1cf705]]
- [[runs/protection-monitor-20261113T202336Z-3df56e|protection-monitor-20261113T202336Z-3df56e]]
- [[runs/protection-monitor-20261114T005817Z-e81d32|protection-monitor-20261114T005817Z-e81d32]]
- [[runs/protection-monitor-20261116T224719Z-42b831|protection-monitor-20261116T224719Z-42b831]]
- [[runs/protection-monitor-20261117T213535Z-f73f01|protection-monitor-20261117T213535Z-f73f01]]
- [[runs/protection-monitor-20261118T211122Z-2cfa22|protection-monitor-20261118T211122Z-2cfa22]]
- [[runs/protection-monitor-20261119T211455Z-b464e4|protection-monitor-20261119T211455Z-b464e4]]
- [[runs/protection-monitor-20261120T205745Z-18a6ff|protection-monitor-20261120T205745Z-18a6ff]]
- [[runs/protection-monitor-20261124T003845Z-963fc4|protection-monitor-20261124T003845Z-963fc4]]
- [[runs/protection-monitor-20261124T225637Z-9248b1|protection-monitor-20261124T225637Z-9248b1]]
- [[runs/protection-monitor-20261125T221315Z-5b92fe|protection-monitor-20261125T221315Z-5b92fe]]
- [[runs/protection-monitor-20261126T221038Z-7288fe|protection-monitor-20261126T221038Z-7288fe]]
- [[runs/protection-monitor-20261127T215057Z-81ccec|protection-monitor-20261127T215057Z-81ccec]]
- [[runs/protection-monitor-20261201T033918Z-44eedd|protection-monitor-20261201T033918Z-44eedd]]
- [[runs/protection-monitor-20261202T113931Z-437dfb|protection-monitor-20261202T113931Z-437dfb]]
- [[runs/protection-monitor-20261203T154240Z-b58f82|protection-monitor-20261203T154240Z-b58f82]]
- [[runs/protection-monitor-20261204T085406Z-47bb08|protection-monitor-20261204T085406Z-47bb08]]
- [[runs/protection-monitor-20261204T212440Z-0d5554|protection-monitor-20261204T212440Z-0d5554]]
- [[runs/protection-monitor-20261208T025041Z-71653d|protection-monitor-20261208T025041Z-71653d]]
- [[runs/protection-monitor-20261208T235744Z-96674a|protection-monitor-20261208T235744Z-96674a]]
- [[runs/protection-monitor-20261210T035848Z-1e7737|protection-monitor-20261210T035848Z-1e7737]]
- [[runs/protection-monitor-20261211T062732Z-903686|protection-monitor-20261211T062732Z-903686]]
- [[runs/protection-monitor-20261212T062454Z-0ac160|protection-monitor-20261212T062454Z-0ac160]]
- [[runs/protection-monitor-20261215T103929Z-603dec|protection-monitor-20261215T103929Z-603dec]]
- [[runs/protection-monitor-20261216T062318Z-ac7b9c|protection-monitor-20261216T062318Z-ac7b9c]]
- [[runs/protection-monitor-20261216T213434Z-19d3ca|protection-monitor-20261216T213434Z-19d3ca]]
- [[runs/protection-monitor-20261217T181445Z-3c421a|protection-monitor-20261217T181445Z-3c421a]]
- [[runs/protection-monitor-20261217T222317Z-940d53|protection-monitor-20261217T222317Z-940d53]]
- [[runs/protection-monitor-20261218T180010Z-d2722f|protection-monitor-20261218T180010Z-d2722f]]
- [[runs/protection-monitor-20261218T215154Z-b80801|protection-monitor-20261218T215154Z-b80801]]
- [[runs/protection-monitor-20261221T213206Z-604580|protection-monitor-20261221T213206Z-604580]]
- [[runs/protection-monitor-20261222T195052Z-cf1337|protection-monitor-20261222T195052Z-cf1337]]
- [[runs/protection-monitor-20261223T001359Z-6963aa|protection-monitor-20261223T001359Z-6963aa]]
- [[runs/protection-monitor-20261223T192944Z-2db083|protection-monitor-20261223T192944Z-2db083]]
- [[runs/protection-monitor-20261223T235018Z-2994b2|protection-monitor-20261223T235018Z-2994b2]]
- [[runs/protection-monitor-20261224T192633Z-21911f|protection-monitor-20261224T192633Z-21911f]]
- [[runs/protection-monitor-20261224T234218Z-1a3669|protection-monitor-20261224T234218Z-1a3669]]
- [[runs/protection-monitor-20261225T191421Z-64bbea|protection-monitor-20261225T191421Z-64bbea]]
- [[runs/protection-monitor-20261225T233028Z-3d76b7|protection-monitor-20261225T233028Z-3d76b7]]
- [[runs/protection-monitor-20261228T231454Z-9a170a|protection-monitor-20261228T231454Z-9a170a]]
- [[runs/protection-monitor-20261229T203957Z-d0426a|protection-monitor-20261229T203957Z-d0426a]]
- [[runs/protection-monitor-20261230T200641Z-22b193|protection-monitor-20261230T200641Z-22b193]]
- [[runs/protection-monitor-20261231T011444Z-fd2da2|protection-monitor-20261231T011444Z-fd2da2]]
- [[runs/protection-monitor-20261231T202658Z-d1f9d6|protection-monitor-20261231T202658Z-d1f9d6]]
