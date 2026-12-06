# Scorecard

Grades for the nine dimensions of [`docs/RUBRIC.md`](RUBRIC.md) (version
1.0). Each grade comes from two blind graders, Claude Opus 5.5 and Codex,
with a third blind Claude grader deciding any criterion they split on. Each
grade links to its merged report, and the reports hold every verdict and its
evidence. How the pass ran, and what went wrong during it:
[`scorecard/2026-12-06-baseline/README.md`](scorecard/2026-12-06-baseline/README.md).
Rubric calibration (dimension RE on the first commit `f45a763`, which had
to come out C or below) graded **F**:
[`scorecard/calibration/RE.md`](scorecard/calibration/RE.md).

| Dimension | Target | Baseline (`8d548a5`, 2026-12-06) | Final (`<SHA>`, date) |
|---|---|---|---|
| RE: Risk-engine correctness | A | [B](scorecard/2026-12-06-baseline/RE.md) | — |
| AR: Architecture and boundaries | A- | [D](scorecard/2026-12-06-baseline/AR.md) | — |
| TE: Testing | A- | [B-](scorecard/2026-12-06-baseline/TE.md) | — |
| CI: CI and code hygiene | A- | [C](scorecard/2026-12-06-baseline/CI.md) | — |
| OP: Operational reliability | A- | [B](scorecard/2026-12-06-baseline/OP.md) | — |
| PL: Prompt and LLM discipline | A | [B](scorecard/2026-12-06-baseline/PL.md) | — |
| SE: Security and secrets | A- | [B-](scorecard/2026-12-06-baseline/SE.md) | — |
| DS: Docs and story | A | [C](scorecard/2026-12-06-baseline/DS.md) | — |
| HO: Honesty of trading results | A- | [F](scorecard/2026-12-06-baseline/HO.md) | — |

Once published, the baseline column is never edited. Interim re-grades live
only in their own run folders under `docs/scorecard/`.

## Gaps to target (baseline)

One line per dimension below target. Each line names the criteria that must
flip to reach the target, and what the graders said would satisfy them.

- **RE (B → A):** RE6, RE7. RE6: tests showing an exception inside a check
  is refused, and that malformed input is refused (a Boolean quantity is
  approved as one share; a `{}` open-order entry passes). RE7: say why the
  Advisory "target ≥ 2:1" and sector checklist items are unenforced, in the
  README-linked rule inventory.
- **AR (D → A-):** AR1, AR5. AR1: move the system prompt hard-coded in
  `scripts/perplexity.sh:28` into a versioned prompt file, or document where
  it lives. AR5: renumber one of the two ADR 0004s, and give ADRs 0001,
  0002, 0006 and 0008 Context/Decision/Consequences sections.
- **TE (B- → A-):** TE5, plus one of TE6/TE8. TE5: lift `risk_engine` branch
  coverage from 83.9% to at least 90%. Then either an offline replay of at
  least 20 recorded LLM proposals, asserting the verdict and the refusing rule
  for each (TE6), or at, just-inside and just-outside tests for every numeric
  threshold (TE8; the suite still passes when the v2 stop floor is widened
  from 6.50% to 6.49%).
- **CI (C → A-):** CI3, CI4, plus two of CI6/CI7/CI8. CI3 and CI4: lint,
  format-check and type-check jobs (at least over `risk_engine`), all
  passing. Then any two of: a coverage floor plus a golden-replay job (CI6);
  CI installing from `uv.lock` instead of unpinned pip ranges (CI7); a
  stated rotation or archive policy for the three tracked files over 500 KB
  (CI8).
- **OP (B → A-):** one of OP6/OP7. OP6: a runbook keyed by failure mode
  (broker down, missed run, unprotected position), each entry naming its
  recovery script. OP7: an incident record explaining the 30-day run gaps
  (the 11-12 market-open has no finish record; protection-monitor has none on
  11-23, 11-30 or the 12-01 window).
- **PL (B → A):** PL6, PL8. PL6: a golden set whose cases cite the dated run
  or incident they came from (this depends on TE6). PL8: every model-driven
  run records model and rulebook version. Close the paths where the recorder
  accepts a run without them, and explain the 10-16 runs that never recorded
  their model.
- **SE (B- → A-):** SE3, plus one of SE6/SE8. SE3: a secret scan in CI or in
  a pre-commit hook. Then either a written LLM threat analysis covering web
  and news input, broker tools and email egress, with a mitigation for each
  (SE6), or a least-privilege `permissions:` block in `tests.yml` (SE8).
- **DS (C → A):** DS4, DS5, DS6, DS7, DS8, DS9. Make every README and
  architecture number true (README says 979 tests; collection gives 1,047).
  Add a limitations section that the code doesn't contradict (the docs say
  one paper account; the configuration pins two). State AI-agent authorship.
  Build the offline one-command demo. Fix the false sampled claims ("bracket"
  vs OTO). Tell the prompt-to-code history with commit and incident links.
- **HO (F → A-):** HO1, HO2, HO3, plus two of HO6/HO7/HO8. Give every
  performance figure a date range, a source and a same-period SPY comparison
  (the "May" +7.5% vs +4.7% figure and the 09-16 vs 09-11 benchmark window
  fail). Make the headline recomputable from committed broker equity records,
  not typed closing prices. Then two of: the number of configurations tried
  beside each counterfactual (HO6); dropping outperformance claims that rest
  on fewer than 30 closed trades, such as "real deployed alpha" (HO7);
  headline figures produced by a committed script (HO8).
