# RE: Risk-engine correctness

Run `calibration` · SHA `f45a7633612bd670b4137bff7f36138595767f4a` · rubric 1.0

**Merged grade: F**  (grade computed from criteria: Claude F, Codex F)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| RE1 | C | unmet | unmet | — | **unmet** |
| RE2 | C | unmet | unmet | — | **unmet** |
| RE3 | B | unmet | unmet | — | **unmet** |
| RE4 | B | unmet | unmet | — | **unmet** |
| RE5 | B | unmet | unmet | — | **unmet** |
| RE6 | A | unmet | unmet | — | **unmet** |
| RE7 | A | unmet | unmet | — | **unmet** |
| RE8 | A | unmet | unmet | — | **unmet** |

Raw grader output: [claude](RE-claude.json), [codex](RE-codex.json).

## RE1 (C): unmet

> Hard trading rules exist as executable code, not only as prose, in a module that imports and runs without network or credentials.

**claude: unmet.** The repo has only markdown and bash. The hard rules (max 20% per position, 10% trailing stop, max 3 trades/week) exist only as prose in TRADING-STRATEGY.md. No executable risk-engine module exists.

- `$ git ls-files \| grep -Ev '\.(md\|sh)$\|^\.gitignore$\|env.template' -> (no output, exit=1)`
- `memory/TRADING-STRATEGY.md:12@f45a7633612bd670b4137bff7f36138595767f4a ("## Core Rules" — prose only)`
- `scripts/alpaca.sh:45@f45a7633612bd670b4137bff7f36138595767f4a (raw curl wrapper with no rule checks)`

**codex: unmet.** The only trading script requires credentials before dispatch and forwards any nonempty order body. The checkout contains no offline module that evaluates hard trading rules.

- `$ git ls-files -- ':!*.md' -> .gitignore env.template scripts/alpaca.sh scripts/clickup.sh scripts/perplexity.sh`
- `scripts/alpaca.sh:46@f45a7633612bd670b4137bff7f36138595767f4a`
- `$ env -i PATH=/usr/bin:/bin /bin/bash scripts/alpaca.sh -> scripts/alpaca.sh: line 15: ALPACA_API_KEY: <ALPACA_API_KEY> not set in environment`

## RE2 (C): unmet

> Every rule the engine enforces has at least one named test that exercises its refusal.

**claude: unmet.** There is no engine and no tests, so no rule has a test that exercises its refusal.

- `$ git ls-files \| grep -iE 'test\|\.py$' -> (no output, tests_exit=1)`

**codex: unmet.** There is no named test exercising a trading-rule refusal, and the order path contains no such check.

- `$ git ls-files \| awk 'tolower($0) ~ /(test\|spec)/ {print; n++} END {print "test/spec paths:", n+0}' -> test/spec paths: 0`
- `scripts/alpaca.sh:48@f45a7633612bd670b4137bff7f36138595767f4a`

## RE3 (B): unmet

> A rule inventory maps every rule in the strategy spec to a named enforcement class (for example engine-enforced, script-computed, or left to the model), and the classes are defined. For a sample of 3 rules classed as engine-enforced, the cited code symbol exists and does what the inventory says.

**claude: unmet.** No rule inventory maps rules to enforcement classes, and no classes are defined. No engine-enforced code symbols exist to sample.

- `memory/TRADING-STRATEGY.md:12-20@f45a7633612bd670b4137bff7f36138595767f4a (rules listed without any enforcement class)`
- `$ git ls-files -> only .md, .sh, .gitignore, env.template`

**codex: unmet.** The strategy lists rules without defining enforcement classes or mapping rules to symbols. The specified three-rule sample has no eligible entries because the inventory identifies zero engine-enforced rules.

- `memory/TRADING-STRATEGY.md:12@f45a7633612bd670b4137bff7f36138595767f4a`
- `scripts/alpaca.sh:46@f45a7633612bd670b4137bff7f36138595767f4a`
- $ git grep -niE 'unenforced\|not enforced\|engine.enforced\|enforcement\|left to the model\|script.computed\|rule inventory\|unapproved version\|fail.closed' HEAD -- '*.md' \| awk 'END {print "matching lines:", NR}' -> matching lines: 0

## RE4 (B): unmet

> Every broker-mutating call site (order submit, stop change, cancel) passes through the engine or a gate that calls it. The grader lists every mutation call site it found and the gate each passes through; one bypass makes this unmet.

**claude: unmet.** All five mutation call sites (order, cancel, cancel-all, close, close-all) go straight to curl with no gate or engine, so each one is a bypass.

- `scripts/alpaca.sh:45-49@f45a7633612bd670b4137bff7f36138595767f4a (order: direct curl POST /orders)`
- `scripts/alpaca.sh:50-53@f45a7633612bd670b4137bff7f36138595767f4a (cancel: direct curl DELETE /orders/$oid)`
- `scripts/alpaca.sh:57-60@f45a7633612bd670b4137bff7f36138595767f4a (close: direct curl DELETE /positions/$sym)`
- `scripts/alpaca.sh:54-56,61-63@f45a7633612bd670b4137bff7f36138595767f4a (cancel-all, close-all: direct DELETE)`

**codex: unmet.** All five broker mutation sites call curl directly without an engine gate. They submit an order, including a stop order (line 48), cancel one order (52), cancel all orders (55), close one position (59), and close all positions (62).

- `scripts/alpaca.sh:48@f45a7633612bd670b4137bff7f36138595767f4a`
- `scripts/alpaca.sh:52@f45a7633612bd670b4137bff7f36138595767f4a`
- `scripts/alpaca.sh:55@f45a7633612bd670b4137bff7f36138595767f4a`
- `scripts/alpaca.sh:59@f45a7633612bd670b4137bff7f36138595767f4a`
- `scripts/alpaca.sh:62@f45a7633612bd670b4137bff7f36138595767f4a`

## RE5 (B): unmet

> A refusal records the rule that refused and a readable reason (code path plus a test or a committed record showing it).

**claude: unmet.** There is no engine, so nothing produces refusals and nothing records a rule or reason.

- `scripts/alpaca.sh:45-63@f45a7633612bd670b4137bff7f36138595767f4a (no refusal path exists)`

**codex: unmet.** The order path checks for an empty argument and otherwise submits the body. It records no refusing rule or reason, and the committed trade log contains only the pre-launch baseline.

- `scripts/alpaca.sh:46@f45a7633612bd670b4137bff7f36138595767f4a`
- `scripts/alpaca.sh:47@f45a7633612bd670b4137bff7f36138595767f4a`
- `memory/TRADE-LOG.md:3@f45a7633612bd670b4137bff7f36138595767f4a`

## RE6 (A): unmet

> The engine fails closed: missing or malformed input, unavailable data, or an exception inside a check yields a refusal, never an approval. Shown by tests.

**claude: unmet.** There is no engine to fail closed and no tests that show it.

- `$ git ls-files \| grep -iE 'test\|\.py$' -> (no output)`

**codex: unmet.** A malformed JSON body reached the offline stand-in for the broker transport. That single counterexample defeats the fail-closed criterion.

- $ env -i PATH=/usr/bin:/bin ALPACA_API_KEY=stub ALPACA_SECRET_KEY=stub /bin/bash -c 'curl() { echo "offline stub received: ${*: -4}"; }; export -f curl; /bin/bash scripts/alpaca.sh order malformed' -> offline stub received: POST -d malformed https://api.alpaca.markets/v2/orders
- `scripts/alpaca.sh:48@f45a7633612bd670b4137bff7f36138595767f4a`

## RE7 (A): unmet

> Rules the engine does not enforce are listed explicitly as unenforced, with why, in a doc reachable from the README.

**claude: unmet.** No doc lists rules as unenforced with reasons.

- `$ grep -rln -i 'unenforced' . --exclude-dir=.git -> (no output, exit=1)`
- `README.md:1-36@f45a7633612bd670b4137bff7f36138595767f4a (links no such doc)`

**codex: unmet.** Following the README through CLAUDE.md reaches the strategy. Rules such as the options ban appear there as instructions, but the order path never checks them and the docs do not identify the unenforced rules and explain why.

- `README.md:10@f45a7633612bd670b4137bff7f36138595767f4a`
- `CLAUDE.md:12@f45a7633612bd670b4137bff7f36138595767f4a`
- `memory/TRADING-STRATEGY.md:13@f45a7633612bd670b4137bff7f36138595767f4a`
- `scripts/alpaca.sh:48@f45a7633612bd670b4137bff7f36138595767f4a`

## RE8 (A): unmet

> The rule parameters the engine enforces are versioned, and a mutation under an unknown or unapproved version is refused (test).

**claude: unmet.** Rule parameters are unversioned prose, and no test refuses a mutation under an unknown version.

- `$ grep -rn -i 'version' memory/TRADING-STRATEGY.md CLAUDE.md -> (no output)`

**codex: unmet.** The mutation path loads no versioned rule parameters and checks no approved version. An order carrying an unknown version reached the offline transport stub.

- $ env -i PATH=/usr/bin:/bin ALPACA_API_KEY=stub ALPACA_SECRET_KEY=stub /bin/bash -c 'curl() { echo "offline stub received: ${*: -4}"; }; source scripts/alpaca.sh order "$1"' _ '{"symbol":"TEST","qty":"1","side":"buy","rule_version":"unknown"}' -> offline stub received: POST -d {"symbol":"TEST","qty":"1","side":"buy","rule_version":"unknown"} https://api.alpaca.markets/v2/orders
- `scripts/alpaca.sh:46@f45a7633612bd670b4137bff7f36138595767f4a`

## Top gaps (as reported by each grader)

**claude:**
- RE1 (C): put the hard rules from TRADING-STRATEGY.md (position size cap, trailing stop, weekly trade cap, never lower a stop) into an importable module that runs without network or credentials.
- RE2 (C): add a named test for each enforced rule that asserts the engine refuses a violating proposal.
- RE4 (B): send every mutating subcommand in scripts/alpaca.sh (order, cancel, cancel-all, close, close-all) through a gate that calls the engine, so nothing can bypass it.

**codex:**
- RE1 — Implement hard trading rules in a module that can evaluate a proposal offline without credentials.
- RE2 — Add a named refusal test for every enforced rule, using a proposal that violates that rule.
- RE4 — Route order submission, both cancellation paths, and both position-close paths through an engine decision before invoking the broker transport.
