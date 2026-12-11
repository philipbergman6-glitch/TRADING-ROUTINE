# What does the platform enforce on a cloud routine's egress, secrets, tools and git pushes?

Researched 2026-12-11. Primary sources only: code.claude.com (Claude Code
docs, fetched as raw Markdown) and docs.github.com, plus one GitHub changelog
entry (github.blog) where docs.github.com is ambiguous. All pages fetched
2026-12-11. Purpose: document platform controls as ACCEPTED RISK in
`docs/THREAT-MODEL.md` (no proxy will be built) and inform a GitHub Actions
guard that detects routine-authored commits.

Labels: **[observed]** = quoted from the source; **[inferred]** = my reading,
not stated by the source; **[repo]** = observed in this checkout.

---

## Verdict

1. **Egress is allowlisted, not open, but the allowlist is not a tight
   boundary.** [observed] A new environment is **Limited** (default allowlist
   on). Levels are **None / Limited / Full** (`Trusted`/`Custom` are legacy
   names that reopen as Limited/Full). The default list includes `github.com`, `objects.githubusercontent.com`
   and `release-assets.githubusercontent.com`; it does **not** list any Alpaca,
   Perplexity or Resend host, so those must be added under **Allowed domains**
   (or the environment is **Full**). GitHub, MCP connectors, network-secret
   hosts and the Anthropic API bypass the allowlist at every level.
2. **Environment variables are plain process env vars, readable by any
   command Claude runs.** [observed] No masking/redaction is documented. The
   documented alternative is **network secrets**, injected by the agent proxy
   outside the VM.
3. **Tool policy is thin.** [observed] Scheduled runs start in **auto mode**
   (classifier); a repo's `.claude/settings.json` `deny`/`ask` rules apply in a
   one-repo session, `allow` rules do not, and `bypassPermissions`/`dontAsk`
   from settings files are ignored. [repo] This checkout has no
   `.claude/settings.json` (only `.claude/commands/`), so no repo deny rules apply.
4. **Git: the proxy holds the token, blocks tag pushes and branch deletes, but
   does not limit which branch is pushed.** [observed] Branch control is
   GitHub branch protection/rulesets only. Commit identity `Claude
   <noreply@anthropic.com>` is documented, but only on the self-hosted page
   ("matching Anthropic-hosted sessions"). Commits get a `Claude-Session: <url>`
   trailer by instruction. SHA rewriting by the proxy: not documented.
5. **`[skip ci]`** [observed] only affects `push` and `pull_request`. Whether
   it must be in the head commit or any commit of a push is ambiguous on
   docs.github.com; the GitHub changelog says **any** commit message in the push.
6. **`on: push` runs the workflow file at the pushed SHA**; `github.event.before`
   is "the most recent commit on ref before the push". [observed]

---

## 1. Network / egress

- [observed] Default level — "A new environment starts at **Limited** with
  **Allow package managers** checked, so its sessions reach package registries
  and other allowlisted domains."
  https://code.claude.com/docs/en/cloud-environments#network-access
- [observed] Second source — "A **Default** environment is provided with
  **Limited** network access and **Allow package managers** checked."
  https://code.claude.com/docs/en/routines#environments-and-network-access
- [observed] Levels — "The **Network access** field in the environment dialog
  takes one of three levels:" **None** ("No outbound network access through the
  session's network"), **Limited**, **Full** ("Any domain").
  https://code.claude.com/docs/en/cloud-environments#access-levels
- [observed] Third source — "The session VM's network access is limited by
  default and can be configured to be disabled or allow only specific domains."
  https://code.claude.com/docs/en/security#cloud-execution-security
- [observed] Per environment, by whom — "Each environment sets one network
  access level" and "Environments you create are personal to your account";
  "A shared environment opens read-only there, so an Owner changes its network
  access from the **Cloud environments** page". "The task inherits the
  environment's network policy on every run." (cloud-environments#network-access,
  #configure-your-environment; routines#environments-and-network-access)
- [observed] Default allowlist, "Version control" group, includes:
  `github.com`, `api.github.com`, `raw.githubusercontent.com`,
  `objects.githubusercontent.com`, `release-assets.githubusercontent.com`,
  `codeload.github.com` (among others).
  https://code.claude.com/docs/en/cloud-environments#default-allowed-domains
  (single source).
- [observed] `alpaca`, `perplexity`, `resend`: zero matches in the full
  cloud-environments page (grep, 2026-12-11). [inferred] So
  `paper-api.alpaca.markets`, `data.alpaca.markets`, `api.perplexity.ai`,
  `api.resend.com` are reachable only if listed under **Allowed domains**, the
  environment is **Full**, or they are network-secret hosts. Which of these the
  live environment uses is not visible from the repo or the API (see memory
  note: env config not visible via API) — verify in the claude.ai UI.
- [observed] Custom allowlist — "list one domain per line in the **Allowed
  domains** field. A leading `*.` matches every subdomain." and "Clear the
  checkbox to exclude the default allowlist." (cloud-environments#allow-specific-domains)
- [observed] **Bypasses of the allowlist** — "Whichever level you pick,
  sessions can still reach these, because each one takes a path that doesn't go
  through the session's network allowlist:" GitHub (separate proxy), MCP
  connectors, "The hosts you listed on the environment's network secrets", and
  "The Anthropic API, for Claude Code's own requests, even at **None**".
  (cloud-environments#access-levels). Also: "With network access disabled,
  Claude Code can still communicate with the Anthropic API, which may allow
  data to exit the VM."
  https://code.claude.com/docs/en/claude-code-on-the-web#security-and-isolation
- [observed] Proxy — "Cloud sessions in Anthropic-hosted environments run
  behind an HTTP/HTTPS network proxy for security and abuse prevention
  purposes." (cloud-environments#security-proxy). Second source: "Cloud
  sessions route outbound traffic through a proxy that enforces the network
  policy, so a mismatched certificate means the proxy terminated the
  connection, not the destination."
  https://code.claude.com/docs/en/errors#host-not-allowed-in-a-cloud-session
- [inferred] The proxy terminates TLS for policy enforcement, so Anthropic's
  proxy is in the path of Alpaca/Perplexity/Resend traffic.

## 2. Environment variables and secrets

- [observed] "A session reads the environment's values into ordinary
  environment variables that any command Claude runs can read, except `OTEL_*`
  variables." https://code.claude.com/docs/en/cloud-environments#set-environment-variables
- [observed] "Anyone who uses the environment can read the values. In an
  Anthropic-hosted environment, use a network secret instead for a key the
  agent proxy can attach to a request." (same anchor). Second source:
  environment variables are "visible to anyone who uses the environment, so in
  an Anthropic-hosted environment, store keys for the APIs Claude calls during
  a run as network secrets instead."
  https://code.claude.com/docs/en/routines#create-from-the-web
- [observed] Network secrets — "The key is stored outside the session's VM,
  and Anthropic's agent proxy adds it to requests for the hosts you list, after
  each request leaves the VM." ... "the key doesn't appear in the session's
  environment variables." https://code.claude.com/docs/en/cloud-environments#add-network-secrets
  Second source: "keys you add to a cloud environment are stored outside the
  sandbox and attached to matching requests after those requests leave the
  session." (claude-code-on-the-web#security-and-isolation)
- [observed] Secret hosts widen egress — "Sessions can reach those hosts even
  when the environment's network access level wouldn't otherwise allow them".
  Never attached to: GitHub, `api.anthropic.com` and public registries,
  setup-script requests, telemetry export. (cloud-environments#which-requests-get-the-secret)
- [observed] Masking/redaction of env var values in transcripts or tool
  output: no match for `mask`, `redact` or `scrub` in the cloud-environments,
  routines, cloud-sessions, security or settings pages. **Not documented.**
- [inferred] With env-var credentials (this repo's setup), Bash can `env`,
  `echo`, or `curl` them anywhere the allowlist permits; the classifier in
  auto mode is the only documented in-session check.

## 3. Tool policy

- [observed] "Scheduled tasks run autonomously as full Claude Code cloud
  sessions. The session runs shell commands ... You don't choose a permission
  mode when you create the task". https://code.claude.com/docs/en/routines#create-a-scheduled-task
- [observed] "When a run starts a new session on Anthropic's cloud, that
  session begins in auto mode unless auto mode is unavailable. In auto mode, a
  classifier model allows or blocks actions that would otherwise wait for your
  approval." Ask rules still prompt. (routines#permission-prompts-during-a-run)
- [observed] Repo settings in cloud — "Your repo's `.claude/settings.json`
  hooks, plus `deny` and `ask` permission rules | Yes, in a session with one
  repository"; "`allow` rules ... | No, in an Anthropic-hosted environment".
  https://code.claude.com/docs/en/cloud-environments#what-carries-over-from-your-setup
  Second source: "**Shared project settings** (`.claude/settings.json`): read
  in a session with one repository outside a project's threads".
  https://code.claude.com/docs/en/settings#settings-in-cloud-sessions
- [observed] "Deny rules block in every mode, including `bypassPermissions`."
  https://code.claude.com/docs/en/permission-modes
- [observed] "Cloud sessions don't honor `defaultMode: "bypassPermissions"` or
  `"dontAsk"` from your settings files". (permission-modes#skip-all-checks-with-bypasspermissions-mode)
- [observed] Bash rules are not a boundary — "Bash permission patterns that
  try to constrain command arguments are fragile." and "A deny rule doesn't
  match the same program by path or inside `sh -c`".
  https://code.claude.com/docs/en/permissions
- [repo] No `.claude/settings.json` in this checkout; Bash is therefore
  unrestricted by rules, gated only by the auto-mode classifier. [inferred]

## 4. GitHub proxy and git

- [observed] Credentials — "GitHub credentials are stored encrypted on
  Anthropic's servers and never enter the session VM. The VM holds a
  short-lived credential scoped to that session". https://code.claude.com/docs/en/security#cloud-execution-security
  Second source: "the git client inside the VM uses a scoped credential, which
  the proxy verifies and swaps for your actual GitHub token."
  https://code.claude.com/docs/en/cloud-environments#github-proxy
- [observed] `GH_TOKEN`/`GITHUB_TOKEN` "read as the placeholder string
  `proxy-injected`" unless you set one yourself, in which case "it passes
  through to the container unchanged". (cloud-environments#work-with-github-issues-and-pull-requests)
- [observed] Push restrictions — "the proxy rejects branch deletions and pushes
  of anything other than a branch, such as a tag. It doesn't limit which
  branches a push can update. To do that, use branch protection rules or
  rulesets on GitHub." (cloud-environments#github-proxy). Second source:
  security#cloud-execution-security ("A rule that access can bypass doesn't
  block a session's push"). Third: routines#repositories-and-branch-permissions.
- [observed] `claude/` prefix is a default, not enforcement — "Claude pushes
  its work to a branch prefixed with `claude/` unless your prompt directs it to
  push to another branch." (routines#repositories-and-branch-permissions)
- [observed] Repository scope — "the proxy serves GitHub API requests for the
  repositories attached to the session"; others get a 403; GraphQL is rejected.
  (cloud-environments#github-proxy)
- [observed] Identity — "`user.name = Claude` and `user.email =
  noreply@anthropic.com`, matching Anthropic-hosted sessions".
  https://code.claude.com/docs/en/self-hosted-environments-deploy#let-the-runner-configure-git
  **Single source**, and on the self-hosted page. Related: "Anything a
  scheduled task does through your connected GitHub identity ... appears as
  you. Commits and pull requests carry your GitHub user". (routines#create-a-scheduled-task)
  [inferred] Consistent if "carry your GitHub user" means the pusher/PR author,
  not the commit author; the docs don't reconcile the two.
- [observed] Signing — hosted "git credentials and signing keys stay outside
  the sandbox" (claude-code-on-the-web#security-and-isolation); the self-hosted
  flag writes "the same identity and commit-signing config that Anthropic-hosted
  sessions use", signing "via Anthropic's signing service". (self-hosted-environments-deploy#configure-git)
- [observed] Trailer — "Claude Code instructs Claude to add a `Claude-Session:
  <url>` git trailer to commits in a cloud session", disabled by
  `attribution.sessionUrl: false`. (cloud-environments#link-output-back-to-the-session;
  also self-hosted-environments-deploy#let-the-runner-configure-git).
  [inferred] It is an instruction to the model, so it is not guaranteed on
  commits made by scripts (`git commit` inside bash), and a session can omit it.
- SHA rewriting by the proxy: **not documented**. [inferred] Signing is
  configured on the client side (git signing shim), so the SHA computed in the
  VM should be the SHA pushed; unverified.

## 5. GitHub Actions `[skip ci]`

- [observed] "Workflows that would otherwise be triggered using `on: push` or
  `on: pull_request` won't be triggered if you add any of the following strings
  to the commit message in a push, or the HEAD commit of a pull request:"
  `[skip ci]`, `[ci skip]`, `[no ci]`, `[skip actions]`, `[actions skip]`; or a
  `skip-checks: true` trailer.
  https://docs.github.com/en/actions/how-tos/manage-workflow-runs/skip-workflow-runs
- [observed] "Skip instructions only apply to the `push` and `pull_request`
  events." and "Skip instructions only apply to the workflow run(s) that would
  be triggered by the commit that contains the skip instructions." (same URL)
- [observed] Any vs head — docs.github.com says "the commit message in a push"
  (ambiguous). GitHub changelog: "If any commit message in your push or the
  HEAD commit of your PR contains the strings `[skip ci]`, ... workflows
  triggered on the `push` or `pull_request` events will be skipped."
  https://github.blog/changelog/2021-02-08-github-actions-skip-pull-request-and-push-workflows-with-skip-ci/
  (2021 entry; only explicit source).
- [inferred] `schedule`, `workflow_run`, `workflow_dispatch` are unaffected
  (they are not `push`/`pull_request`). [observed] `schedule` "run[s] on the
  latest commit on the default branch"; `workflow_run` `GITHUB_SHA` is "Last
  commit on default branch".
  https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows
- [inferred] Guard design consequence: a routine push whose commits include
  `[skip ci]` (this repo's state/dashboard commits do) can suppress an
  `on: push` guard for the whole push. Use `schedule` or `workflow_run` for the
  guard, or keep skip strings off routine commits.

## 6. Push event: workflow version and `before`

- [observed] "GitHub searches the `.github/workflows` directory ... for
  workflow files that are present in the associated commit SHA or Git ref of
  the event." and "Each workflow run will use the version of the workflow that
  is present in the associated commit SHA or Git ref of the event."
  https://docs.github.com/en/actions/concepts/workflows-and-actions/workflows
- [observed] push `GITHUB_SHA`: "Tip commit pushed to the ref." (events-that-trigger-workflows#push)
- [inferred] A pusher can therefore edit or delete the guard workflow in the
  same push and the edited version runs. A guard on `on: push` is not
  tamper-proof against the routine; `schedule`/`workflow_run` run the
  default-branch version, which is also the branch routines push to.
- [observed] `before`: "The SHA of the most recent commit on ref before the
  push." `after`: "The SHA of the most recent commit on ref after the push."
  `commits`: "all commits that are included in the compare between the before
  commit and the after commit", "a maximum of 2048 commits". `forced` exists.
  https://docs.github.com/en/webhooks/webhook-events-and-payloads#push
- [observed] "the Actions UI's "pushed by" field shows the account of the
  pusher and not the author or committer." (same anchor)

---

## Not documented / unknown

- Masking or redaction of cloud environment variable values in transcripts.
- Whether the GitHub proxy rewrites, re-signs or otherwise changes commit SHAs.
- The exact commit author/committer for Anthropic-hosted sessions, on a
  hosted-session page (only the self-hosted page states it).
- Whether the `Claude-Session:` trailer is enforced (docs say "instructs").
- `github.event.before` value for a newly created ref (all-zero SHA is common
  knowledge; not stated on the fetched pages).
- docs.github.com: whether `[skip ci]` in a non-head commit of a push skips
  the run (only the 2021 changelog says "any commit").
- Which egress level and allowed domains the live routine environment uses:
  not visible from repo or API; check claude.ai environment settings.

## Sources (all fetched 2026-12-11)

- https://code.claude.com/docs/en/cloud-environments
- https://code.claude.com/docs/en/routines
- https://code.claude.com/docs/en/claude-code-on-the-web
- https://code.claude.com/docs/en/security
- https://code.claude.com/docs/en/settings
- https://code.claude.com/docs/en/permissions
- https://code.claude.com/docs/en/permission-modes
- https://code.claude.com/docs/en/errors
- https://code.claude.com/docs/en/self-hosted-environments-deploy
- https://docs.github.com/en/actions/how-tos/manage-workflow-runs/skip-workflow-runs
- https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows
- https://docs.github.com/en/actions/concepts/workflows-and-actions/workflows
- https://docs.github.com/en/webhooks/webhook-events-and-payloads
- https://github.blog/changelog/2021-02-08-github-actions-skip-pull-request-and-push-workflows-with-skip-ci/
