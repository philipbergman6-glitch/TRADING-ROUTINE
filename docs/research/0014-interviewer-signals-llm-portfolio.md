# 0014: What applied-AI / FDE interviewers look for in an LLM-system portfolio repo

Date: 2026-12-06. Ticket #237, map #236. Web research; nothing in the repo
was changed.

## Bottom line

No frontier lab or FDE employer publishes a rubric for grading a candidate's
portfolio repo. What they do publish says three things:

- how they want LLM systems built: deterministic rules around the model,
  evals built from real failures, simple designs;
- what they hire for: owning work end to end, clear communication, and
  proof that the work actually works;
- one Anthropic hiring manager's portfolio criteria (October 2026):
  "little prototypes that exhibit taste, empathy, and principled thinking."

The signals below are those statements turned into things a repo can show.
That step is my inference and is marked as such. The pitch "the LLM
proposes, deterministic Python disposes" is close to word for word the
pattern that Sierra, OpenAI, and Hamel Husain's evals FAQ describe for
high-stakes actions (signal 1). The repo's biggest risk is not missing
features. It is **overclaiming and stale numbers** (red flag 3). Graders
and interviewers check these, and they undercut every other signal.

## Method and source tiers

- **T1, primary.** Company engineering blogs, official job postings and
  candidate policies, and hiring managers' own posts.
- **T2, first-hand practitioners.** Named engineers writing about their own
  practice: Hamel Husain, Simon Willison, the O'Reilly "Year of Building with
  LLMs" authors, and The Pragmatic Engineer's interviews with Ramp and OpenAI
  FDE leads.
- **T3, secondary.** Interview-prep and recruiting sites. Many are SEO or
  AI-written. I used them **only to back up** a T1 or T2 claim, or to record
  a consensus, and say so wherever one appears.

A claim backed by a single source is marked **[single]**. A source is dated
when its date is known. Several T1 sources are from 2024–2025 but are still
cited by 2026 job postings and guides.

## Ranked signals (strongest evidence and relevance first)

### 1. Hard rules are enforced in code outside the model, and the gate is strongest on irreversible or financial actions

- Sierra (2024-06-03), describing its Agent Development Life Cycle: you
  declare goals alongside rules the agent cannot break, for example "orders
  can only be returned within 30 days of purchase". For high-stakes actions,
  "deterministic safeguards enforce business logic strictly" so that the
  LLM's flexibility cannot override them. [S1]
- OpenAI, *A practical guide to building agents* (PDF created 2025-04-07),
  p.26: "Assess the risk of each tool … low, medium, or high — based on
  factors like read-only vs. write access, reversibility, required account
  permissions, and **financial impact**." It also lists "Rules-based
  protections: simple deterministic measures". High-risk actions, with
  "making payments" as an example, should "trigger human oversight until
  confidence in the agent's reliability grows." [S2]
- Hamel Husain, evals FAQ (2026-09-18): guardrails are "inline safety checks
  that sit directly in the request/response path", fast and deterministic.
  "Apply guardrails for immediate protection against objective failures
  requiring intervention." [S3]
- O'Reilly, *What We Learned from a Year of Building with LLMs* (2024),
  Part I: "LLMs will return output even when they shouldn't." The authors
  favour agents that produce deterministic plans which are then executed in
  a reproducible way, because that is "easier to test and debug". [S4]
- Anthropic, *Building effective agents* (2024-12-19): use workflows ("LLMs
  and tools … orchestrated through predefined code paths") when you need
  predictability, and test "in sandboxed environments, along with the
  appropriate guardrails." [S5]

Five independent T1/T2 sources agree. **Why it ranks first:** it is exactly
what this repo claims. An interviewer will test whether the boundary is
real. Can any path reach an order without passing the engine? (Inference.)

### 2. Evals and tests built from observed failures, binary, code assertions first, and run as a regression suite in CI

- Anthropic, *Demystifying evals for AI agents* (2026-01-09). Regression
  evals ask "Does the agent still handle familiar tasks?" and should pass
  close to 100%. Code-based graders come first, then model-based, then
  human. The **outcome is the final state of the environment, not what the
  agent says it did.** Start with 20–50 realistic cases. [S6] (Read via
  mirrors and summaries that all agree; I did not fetch the original page.)
- Hamel Husain (2026-09): "Write evaluators for errors you discover, not
  errors you imagine." "First check whether you can test the condition with
  code assertions." "Binary evaluations force clearer thinking." "Generic
  evaluations waste time and create false confidence." For CI: "Favor
  assertions or other deterministic checks over LLM-as-judge." [S3]
- OpenAI's FDE lead (Colin Jarvis, via The Pragmatic Engineer, 2025-08-12):
  "We usually consider a project delivered when the application is in
  production and **maintaining performance on our evals**." [S7]
- Sierra: "Regression tests for conversations." Annotated conversations are
  replayed against mock APIs "so that your AI agent never makes the same
  mistake twice." [S1]
- Job postings: Anthropic's Applied AI Engineer roles (Greenhouse, October
  2026) list building "pilots, prototypes, and evaluation suites" [S8].
  OpenAI's FDE posting mentions "eval-driven feedback" [S9].
- T3 consensus: TechInterview, HireAgentic, Codazz, and AI Tech Connect each
  name "no evals" or "we eyeballed it" as a red flag. [S20]

**What a repo can show (inference):** recorded LLM trade proposals become a
golden set. A replay checks binary outcomes such as which rule refused the
proposal and whether an order was placed. It runs in CI, and every bug
found in production adds a new case. The proposed `make demo` is already
most of this.

### 3. Proof that it works, not just a claim

- Simon Willison, *Your job is to deliver code you have proven to work*
  (2025-12-18): "We need to deliver *code that works* — and we need to include
  *proof* that it works as well." "That test should fail if you revert the
  implementation." "A computer can never be held accountable. That's your job
  as the human in the loop." [S10]
- Willison, *Vibe engineering* (2025-10-07). The practices that LLM-assisted
  work rewards are automated testing, comprehensive documentation, CI,
  formatting and linting automation, code review, and manual QA. [S11]
- Ramp, writing on FDE hiring: it validates "coding, debugging, data
  structures, system design" as "a bar to pass". [S12]

### 4. Owning it end to end in production: failure handling, reproducible releases, rollback

- OpenAI FDE posting: "Own technical delivery across multiple deployments
  from first prototype to stable production"; "Spot risks early." [S9]
- Palantir (quoted by The Pragmatic Engineer): FDEs "own end-to-end execution
  of high-stakes projects." [S7]
- Sierra: each release is an "immutable agent snapshot" of code, prompts,
  model version, and knowledge base, so it can be rolled back. [S1]
- Anthropic Applied AI postings: "from discovery through deployment." [S8]

In repo terms (inference): the live bot ran for months, incidents and their
fixes are written down (for example the Thanksgiving pricing bug and PR
#233), runs are idempotent, and failures are loud.

### 5. A simple design that goes deep on one seam instead of spreading wide

- Anthropic: start "with the simplest solution" and add complexity only
  when it is needed. [S5]
- OpenAI: begin with a single agent and add tools step by step. "Start
  small, validate with real users." [S2]
- Felix Rieseberg (Anthropic engineering manager, 2026-10-27) warns against
  "cramming multiple ideas into a single prototype." [S13] **[single,
  first-hand]**
- Ramp: "#1: Always Be Scoping." [S7]

### 6. Clear, problem-first communication

- Ramp's four hiring criteria include "Great communication": candidates
  who "can clearly communicate their thoughts in a compelling way." [S12]
- OpenAI FDE: "Communicate clearly with engineers, product teams, and
  customer stakeholders." [S9]
- Rieseberg: "communicate an idea so well that leadership quickly
  understands" it. [S13]
- Jason Liu: "your engineering team should not be allowed to use
  adjectives." Claims should come with numbers. [S14] **[single]**

### 7. Observability: what happened can be reconstructed from the record

- O'Reilly Part II: log inputs and outputs and look at samples every day.
  When a new issue shows up, write an assertion for it. [S4]
- Anthropic: "Prioritize transparency by explicitly showing the agent's
  planning steps" [S5]. Judge the outcome by the environment's state, not
  by what the agent reports [S6].
- Hamel: error analysis on traces is "the most important activity in
  evals." [S3]

In this repo (inference): the broker is the system of record, routine
run-start and run-finish state commits exist, and every refusal by the
engine is logged with its reason.

### 8. Taste, empathy, principled thinking: built for a real goal

- Rieseberg: "I'm scanning resumes and portfolios for little prototypes that
  exhibit taste, empathy, and principled thinking." [S13] **[single
  first-hand; widely reported, e.g. TechRadar 2026-10-31 [S15]]**
- Sierra's craftsmanship value: "We get the details right, from the words on
  the page to the system architecture. We have good taste." [S16]
- Ramp hires for "customer empathy". [S12]

### 9. Security and least privilege are designed in

- OpenAI: guardrails should be paired with "robust authentication and
  authorization protocols, strict access controls, and standard software
  security measures." [S2]
- Simon Willison's "lethal trifecta" (June 2025): private data plus
  untrusted content plus a way to send data out means "an attacker can
  easily trick it". [S17]
- T3: Bitontree flags having no answer on prompt injection or permissions.
  [S20]

### 10. Honest about AI use and about your own contribution

- Anthropic candidate policy (updated 2025-07-10): "Use AI to refine your
  ideas, not replace them". Inventing experience is prohibited. Live
  interviews are "all you". [S18]
- Rieseberg's whole framing assumes the prototype was built with AI. The
  test is judgment, not hand-typing. [S13]
- T3 consensus: saying "we did" when you mean "I did", and being unable to
  explain code you submitted, are both screened for. [S20]

Implication (inference): say plainly that the code is agent-written and
human-directed. The candidate should be able to defend every engine rule
and boundary live.

## Ranked red flags

1. **Demo-ware: only the happy path, failure modes never shown.** T3
   consensus (Trantor, KDCI, HireAgentic, TechInterview) [S20]. Backed by
   Willison's "untested AI slop" [S10] and Hamel's "errors you imagine"
   [S3].
2. **No evals, generic metrics, or "it feels sharp".** Hamel: generic
   evals "create false confidence" [S3]. T3 sources, plus Codazz's
   "evals means 'we eyeballed it'" [S20].
3. **Overclaiming: numbers that don't reconcile, every project a success,
   performance quoted without a method.** Codazz: "Every project was a
   success; cannot describe a production incident" [S20]. Jason Liu's "no
   adjectives" [S14]. In trading specifically: Bailey, Borwein, López de
   Prado and Zhu prove that high simulated performance is easy to reach
   after trying only a few configurations [S19]. **Applies to this repo:**
   the README says 979 tests against 702 static `def test_`, and
   `ARCHITECTURE.md` still says "57 tests" (map #236 Notes). This is the
   red flag most likely to be noticed and the cheapest to fix.
4. **Trusting the LLM with irreversible or financial actions without a
   gate.** OpenAI [S2], Sierra [S1].
5. **Complexity nobody needed: framework soup, multi-agent for show.**
   Anthropic [S5], OpenAI [S2]. HireAgentic flags "I use LangChain for
   everything" [S20].
6. **Unable to explain AI-written code or name your own contribution.**
   Anthropic policy [S18], Willison on accountability [S10], T3 [S20].
7. **Breadth over depth: several half-ideas in one repo.** Rieseberg
   [S13] **[single]**. Matches the map's "Breadth: keep, cut or archive".
8. **Clone-and-fail: setup takes more than a few commands, or needs
   credentials to see anything.** LetsDataScience ("if … it fails in three
   commands, the review is over") **[single, T3]**. Fits Willison's "proof"
   [S10].
9. **Careless with secrets or prompt injection.** Willison [S17], OpenAI
   [S2], Bitontree [S20].
10. **Docs that contradict the code** (stale architecture docs, duplicate
    ADR numbers). **Inference.** No source names this directly. It is red
    flag 3 seen by a reader who checks.

## Mapping onto the nine grading dimensions: what an A looks like to an interviewer

| Dimension | A in interviewer eyes | Signals / red flags |
|---|---|---|
| Risk-engine correctness | Every hard rule is enforced in code. No path reaches the broker without the engine and mutation gate, and a test or demo proves it. Tool risk is tiered: an order is a high-risk, financial action. Each refusal records the rule and the reason. | S1, R4 |
| Architecture & boundaries | One clear seam: the LLM proposes, Python decides. Simple design, no framework soup. The boundary appears in a single diagram and matches the code. | S5, S1, R5 |
| Testing | Tests fail when the implementation is reverted. A golden-set replay of real LLM proposals uses binary assertions on outcomes (refused or allowed, which rule). Production bugs become regression cases. | S2, S3, R1, R2 |
| CI & code hygiene | CI runs lint, types, tests, and the replay eval on every PR, and stays green. Numbers in the docs are produced by CI, not typed by hand. | S3, R3 |
| Operational reliability | Ran live for months. Incidents written down with root cause and fix. Failures are loud. Runs are idempotent and reproducible, with config and prompts versioned (snapshot and rollback). | S4, S7 |
| Prompt/LLM discipline | Prompts are versioned and thin. Model output is parsed into a typed proposal and validated. Evals were built from observed failures and use code assertions before any LLM judge. The record answers "what did the model propose and what happened". | S2, S7, R2 |
| Security & secrets | No secrets in the repo or logs, plus a secret-scan hook. Least-privilege paper keys. The lethal-trifecta exposure of the routines (web content in, broker access, outbound email) is analysed in writing. | S9, R9 |
| Docs & story | The README opens with the problem and the key decision, then a "what this does not do" section, the method before any number, and honest limits. Every number reconciles. | S6, S8, R3, R10 |
| Honesty of trading results | Broker-verified, compared with SPY, with exposure and period stated. Framed as a risk system that mostly said no. No backtest numbers without a trial count. | R3, S19 |

## Presentation expectations

**README.**
- Problem and decision first, not installation steps.
- State the eval method before the score, and show failing cases.
- Include a "decisions" section ("chose X over Y because Z") and an
  honest-limitations section.

Sources: TechInterview, ai-tldr, LetsDataScience [S20]. These are **T3
only, but they agree, and they fit T1 statements on communication [S9,
S12]**. ai-tldr's line "Naming your own gaps reads as senior, not weak" is
**[single, T3]**.

**Talk track (10 minutes).** Loops include a project deep dive or
presentation round: Anthropic onsite, Sierra, Palantir decomposition (all
reported by **T3** guides, not official). What interviewers reward there:

- clarifying questions, then breaking the problem down, then explicit
  trade-offs;
- a structured story with a real failure in it;
- "I", not "we".

The opening from Rieseberg: start from a business goal, then show one idea
working [S13]. Ramp's "knowing what to build" beats the building itself
[S7].

**Live demo.** Willison: "If you haven't seen the code do the right thing
yourself, that code doesn't work". For hard-to-demo changes he suggests
attaching a screen recording [S10]. T3 guides push a clickable live URL
[S20]. For a trading bot, an offline `make demo` with no network and no
credentials is defensible and safer, because it shows the engine refusing
real recorded proposals (inference). Add a short recording or GIF to the
README so a reviewer who never clones still sees it run.

## Implications for map #236 (inference, not decisions)

- The "Prompt/LLM evals" question in Not-yet-specified: the evidence
  favours a **small golden-set replay with binary code assertions, run in
  CI** [S3, S6]. It does not favour an LLM-judge harness. Extending
  `make demo` probably covers it.
- Fix red flag 3 (test counts, stale `ARCHITECTURE.md`, duplicate ADR
  0004) before graders run. It is cheap and does the most damage if left.
- Breadth (dashboard, Fund Brain, ledger, dispatcher): the evidence leans
  toward cutting or clearly labelling side quests [S5, S13]. The graders
  still decide.

## Gaps and confidence

- **No primary source grades portfolio repos for FDE roles.** Ranks 1–7
  rest on how these companies say they build and hire, translated into
  repo terms. I am confident in the direction and less confident in the
  exact order.
- Interview loop details (deep-dive round, presentation round) are T3
  only. Official pages do not describe them.
- The Ramp post has no date or author on the page. The Pragmatic Engineer
  quotes it in August 2025, so it was published before then.
- I did not read the Anthropic evals article at its original URL. Several
  mirrors agree on its content.

## Sources

- [S1] Sierra (Bret Taylor, Clay Bavor), "Agent Development Life Cycle", 2024-06-03. https://sierra.ai/blog/agent-development-life-cycle
- [S2] OpenAI, "A practical guide to building agents" (PDF, created 2025-04-07), pp. 25–27 and the closing section. https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf
- [S3] Hamel Husain, "AI Evals: Everything You Need to Know" (FAQ), 2026-09-18, modified 2026-09-21. https://hamel.dev/blog/posts/evals-faq/
- [S4] Yan, Bischof, Frye, Husain, Liu, Shankar, "What We Learned from a Year of Building with LLMs", O'Reilly, 2024. Part I https://www.oreilly.com/radar/what-we-learned-from-a-year-of-building-with-llms-part-i/ and Part II https://www.oreilly.com/radar/what-we-learned-from-a-year-of-building-with-llms-part-ii/
- [S5] Anthropic (Erik Schluntz, Barry Zhang), "Building effective agents", 2024-12-19. https://www.anthropic.com/engineering/building-effective-agents
- [S6] Anthropic (Grace, Hadfield, Olivares, De Jonghe), "Demystifying evals for AI agents", 2026-01-09. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (content read via agreeing mirrors)
- [S7] Gergely Orosz, "What are Forward Deployed Engineers, and why are they so in demand?", The Pragmatic Engineer, 2025-08-12. Quotes Colin Jarvis (OpenAI), Leo Mehr (Ramp), and a Palantir posting. https://newsletter.pragmaticengineer.com/p/forward-deployed-engineers
- [S8] Anthropic, Applied AI Engineer postings (Enterprise Tech, Startups, Physical AI, Beneficial Deployments), Greenhouse, accessed 2026-12-06. https://job-boards.greenhouse.io/anthropic/jobs/5432575008 and https://job-boards.greenhouse.io/anthropic/jobs/5454673008
- [S9] OpenAI, "Forward Deployed Engineer (FDE) - NYC" posting, accessed 2026-12-06. https://openai.com/careers/forward-deployed-engineer-(fde)-nyc-new-york-city/
- [S10] Simon Willison, "Your job is to deliver code you have proven to work", 2025-12-18. https://simonwillison.net/2025/Dec/18/code-proven-to-work/
- [S11] Simon Willison, "Vibe engineering", 2025-10-07. https://simonwillison.net/2025/Oct/7/vibe-engineering/
- [S12] Ramp, "Forward Deployed Engineering", Ramp Builders blog (undated, before 2025-08). https://builders.ramp.com/post/forward-deployed-engineering
- [S13] Felix Rieseberg (Anthropic), "Hunger beats tenure: advice for junior engineers", 2026-10-27. https://felixrieseberg.com/hunger-beats-tenure-advice-for-junior-engineers/
- [S14] Jason Liu, in Humanloop, "The Contrarian's Guide to AI". https://humanloop.com/blog/contrarian-guide-to-ai
- [S15] TechRadar, coverage of Rieseberg, 2026-10-31. https://www.techradar.com/pro/anthropic-hiring-manager-says-he-stopped-giving-coding-interviews-because-claude-is-better-at-them-and-tells-junior-engineers-that-hunger-beats-tenure
- [S16] Sierra, "Software Engineer, Agent" posting (values section), Ashby. https://jobs.ashbyhq.com/sierra/e9f5fdb6-91ee-4c55-9230-41ec8865650e
- [S17] Simon Willison, "The lethal trifecta for AI agents", June 2025. Tag page: https://simonwillison.net/tags/lethal-trifecta/
- [S18] Anthropic, "Guidance on Candidates' AI Usage", updated 2025-07-10. https://www.anthropic.com/candidate-ai-guidance
- [S19] Bailey, Borwein, López de Prado, Zhu, "Pseudo-Mathematics and Financial Charlatanism", Notices of the AMS 61(5), 2014. https://www.ams.org/notices/201405/rnoti-p458.pdf
- [S20] T3, corroboration only: TechInterview "The AI Portfolio" https://www.techinterview.org/post/3233475399/ai-portfolio-built-with-ai-2026-interviews/ · HireAgentic https://hireagentic.dev/blog/hire-ai-engineer-guide · Codazz https://codazz.com/blog/how-to-hire-ai-engineers-2026 · KDCI https://www.kdci.co/outsourcing-blog/post/how-to-vet-an-ai-engineers-portfolio · Trantor https://www.trantorinc.com/insights/how-to-hire-ai-developers · Bitontree https://www.bitontree.com/how-to-hire-ai-engineers · LetsDataScience https://letsdatascience.com/blog/the-ml-portfolio-that-actually-gets-you-hired-in-2026 · ai-tldr https://ai-tldr.dev/learn/building-ai-apps/ai-career-path/build-ai-portfolio/ · FDE loop guides (Aced/Exponent, Sundeep Teki, DataInterview, DesignGurus, Palantir guides at intervue.io and techinterview.org)
