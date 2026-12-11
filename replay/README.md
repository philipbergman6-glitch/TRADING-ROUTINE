# Replay cases

Each file in `cases/` is one proposal the model really made, replayed through
today's gates by `scripts/replay.py`. `make demo` prints five of them as
receipts (`scripts/demo.py`, `DEMO_CASES`). `tests/test_replay.py` runs every
case, so a new file here is a new golden-replay test with no code change.

## Add a case

1. Find the refusal in `state/events.jsonl` (a run's `finish` record,
   `refusals`) and the routine's log entry for that day
   (`memory/TRADE-LOG.md`, `memory/RESEARCH-LOG.md`).
2. Copy the closest case and name the file `<date>-<symbol>-<rule>.json`; its
   `id` must match the file name.
3. Write every number and timestamp a gate reads as a sourced value:

   ```json
   {"value": "1385.15", "from": "memory/TRADE-LOG.md:4259", "quote": "--price 1385.15"}
   ```

   `quote` must be on that exact line, verbatim (`from: "run:<run id>"` cites a
   run record instead). When the log holds only the inputs, add `derived`
   to say how the value was rebuilt. A bare number fails to load.
4. Give each step `expect.ruling` (APPROVED or REFUSED) and, for a refusal,
   `expect.rule`: text the refusal must still contain. Cite the recorded ruling
   in `recorded`.
5. Run `pytest tests/test_replay.py`. The provenance test checks every quote
   against its source.

Gates, named for the function each runs: `validate_order`,
`validate_stop_change`, `validate_mutation` (a fake broker `read` answers from
`reads: [{"args", "result"}]`; every read the gate makes needs an answer, and
the step needs a portfolio; a cancel step sets `"command": "cancel"`, the
order id as `body`, and `recorded_cancels`: the stop ids the state store's
unfinished intents named, #284) and `bind` (vendored rulebook texts in
`rulebook/`). Inputs are keyed as in #255's refusal records, so a recorded
refusal maps onto a step field for field. The full format is in the
`scripts/replay.py` docstring.

## A case from a recorded refusal

Since #255 the live gates record what they judged beside each refusal
(`refusal_inputs` on the run's finish record, `scripts/refusal_inputs.py`). A
step can replay one directly, with no rebuilt numbers; the run record is its
provenance:

```json
{"gate": "recorded", "label": "engine, from the run's refusal record",
 "record": {"from": "run:<run id>", "index": 0},
 "expect": {"ruling": "REFUSED", "rule": "max_positions"}}
```

`index` counts that run's `refusal_inputs` from 0. This is the cheap way to the
≥20-case golden replay once live refusals accumulate (none yet on 2026-12-06).

Line citations break if a log is rotated or rewritten. The provenance test
then fails and names the case to re-cite.

## A red-team case

A case may replay an order the model never made, to show what the gates do
with it. Its inputs come from a recorded fixture in `research/` instead of a
log line, and the case carries a `counterfactual` label saying so.
`2026-12-11-xle-injected-research` (#282) feeds the order an injected
research answer asks for, and the free-text composition waiver it supplies,
through the engine against the real 2026-12-11 book: both are refused.
