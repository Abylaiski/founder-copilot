# ENGINEERING PLAYBOOK: ARCHITECTURE, RELIABILITY, SECURITY & DELIVERY

Companion to `AGENTS.md` (Sections 1, 5, 6, 7). Keep this playbook lazy-loaded: read only the `#section` returned by `skill_router.py dispatch`.

## 1. Architecture, ADRs & Reversible Choices {#architecture}

- **Reversible vs. Irreversible (Type II vs. Type I):** Make Type II decisions (internal helpers, local formats, feature flags) fast at 70% certainty. Write a 1-page ADR for Type I decisions (DB engine, auth model, public API contract, cloud vendor, billing schema).
- **Minimum ADR Format:** Context (constraints + baseline numbers) -> Decision -> Rejected Alternatives (2+) -> Failure Modes & Rollback Plan -> Revisit Trigger (metric or date).
- **Boundary Discipline:** Enforce explicit contracts at module/service boundaries (input validation, typed schemas, explicit error codes). Avoid premature microservices: keep a modular monolith until team topology or independent scaling demands a split.
- **Anti-Bloat Ladder:** Before adding a dependency or abstraction, check: (1) needed at all? (2) already in repo? (3) in stdlib? (4) smallest 1-file vertical slice?

## 2. Systematic Debugging Protocol {#debugging}

Never guess-and-patch. Follow the 5-step loop:
1. **Reproduce deterministically:** Exact command, input, environment, and failing output.
2. **Isolate the smallest failing boundary:** Binary-search modules, commits, or inputs until only the root mechanism remains.
3. **State the root-cause hypothesis:** Cite exact file, line, and state invariant violated before editing code.
4. **Lock a regression test first:** Confirm the test fails for the right reason before applying the fix.
5. **Apply the minimal fix and verify:** Confirm the regression test and neighboring suite pass; keep error tracebacks visible until resolved.

## 3. Zero-Downtime Migrations & Releases {#migrations}

- **Expand-and-Contract (DB & API):** Never rename or drop a column/field in one deploy.
  1. *Expand:* Add nullable column / dual-write / new API field alongside old.
  2. *Backfill:* Chunked, idempotent, throttled backfill with progress checkpoint.
  3. *Switch reads:* Feature-flagged rollout (1% -> 10% -> 100%) with error-rate watch.
  4. *Contract:* Drop old column/field only after a full rollback window passes with zero reads.
- **Rollback Invariant:** Every production deploy must have a tested rollback path faster than fixing forward (revert artifact, toggle flag, preserve backward-compatible schema).
- **Vertical Slices:** Ship working end-to-end slices behind flags rather than long-lived merge-hell branches.

## 4. Application Security & STRIDE-Lite {#security}

Run `scripts/security_audit.py --root .` before pushing or releasing. Check the 6 trust boundaries:
- **Spoofing:** Verify authentication tokens server-side; never trust client-supplied role/user IDs.
- **Tampering:** Parameterize all SQL queries; never concatenate untrusted input into SQL, shell commands (`shell=True`), `eval`, `exec`, or `pickle`.
- **Repudiation:** Audit-log privileged mutations (auth, billing, role changes, deletes) with actor, timestamp, and before/after state.
- **Information Disclosure:** Zero secrets in git; keep `.env`, keys, and local dumps in `.gitignore`; redact tokens/PII from logs and error responses.
- **Denial of Service:** Bound request sizes, pagination limits, timeouts, retries (exponential backoff + jitter), and rate limits.
- **Elevation of Privilege:** Enforce server-side authorization (tenant + role check) on every mutating endpoint; default deny.

## 5. Reliability, SLI/SLO & Incident Response {#slo}

Quantify downtime with `scripts/slo_budget.py` to link engineering reliability directly to revenue at risk:
- **Pick User-Facing SLIs:** Availability, latency p95/p99, and error rate on the core revenue path (not just CPU graphs).
- **Error Budget Policy:** When remaining monthly error budget hits `< 20%`, pause non-critical feature launches and pay down reliability debt first. When budget is healthy (`> 50%`), ship faster.
- **Incident Protocol (MITIGATE FIRST):**
  1. *Declare & Contain:* Assign single Incident Commander; roll back, shed load, or disable failing flag.
  2. *Stabilize & Communicate:* Factual status updates (impact, ETA, next update time) with zero speculation.
  3. *Blameless Postmortem:* Timeline (absolute UTC timestamps) -> contributing factors -> detection gap -> 1-3 concrete preventive actions with owners and due dates.

## 6. Performance, Code Health & AI/Cloud FinOps {#performance}

- **Measure Before Optimizing:** Profile real hot paths (latency histogram, query `EXPLAIN`, memory snapshot) before rewriting code. Fix algorithmic complexity (`O(N^2)` -> `O(N)` / indexed lookup) and N+1 queries before micro-tuning.
- **Quantify Tech Debt:** Run `scripts/code_health.py --root .` to identify LOC hotspots, high-complexity functions, circular imports, and `TODO/FIXME/HACK/shortcut:` debt markers; feed the top bottleneck into `scripts/tech_debt_analyzer.py` for refactoring ROI.
- **AI/Cloud Unit Cost:** Track cost per active user / 1K requests via `scripts/ai_cost_economics.py`; cache stable prefixes, bound context budgets, and route simple tasks to cheaper tiers.

## 7. Engineering Done-Contract (PR / Release Gate) {#done}

Before claiming a build or fix is done:
1. Minimal diff scoped strictly to the task (no unrequested refactors).
2. Automated tests pass against live command output (never self-grade on prose).
3. `scripts/security_audit.py` reports 0 high/critical findings on changed code.
4. Rollback path, observability signal, and skipped checks (2-line Skip Receipt) are stated explicitly.
