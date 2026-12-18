# PLAYBOOK: INVESTOR POWER, LARGE-ORG CONTROL & PUBLIC NARRATIVE

Consult this playbook (loaded lazily, never read upfront) for **Investor Due Diligence (VC/PE/Family Office)**, **Large-Organization Control & People Power (100+ headcount)**, and **Public Narrative / Crisis PR / GR**. All tactics operate strictly within lawful and ethical boundaries (`AGENTS.md` Section 5).

---

## 1. Investor Power: Red-Flag Due Diligence & Portfolio Math

Never evaluate a deal on founder storytelling or blended averages. Run `scripts/investor_dd.py` alongside `scripts/cohort_analysis.py` and `scripts/term_sheet_analyzer.py`:

### 1.1. Seven Red-Flag Due Diligence Traps (Catch Them Before Wiring Cash)
1. **GMV / Services Disguised as ARR:** Audit revenue recognition line-by-line. One-off setup fees, hardware pass-through, or custom consulting booked as "recurring ARR" inflate valuation multiples by 3-5x.
2. **Blended Averages Hiding Cohort Rot:** Demand raw transaction CSVs (`scripts/cohort_analysis.py`). A fast-growing top-of-funnel masks a 40% annual churn rate in blended numbers.
3. **Potemkin Tech ("Mechanical Turk" AI):** Physically inspect the live production pipeline (Gemba Walk + `E320`). Verify that claimed automation/AI is not secretly powered by manual operators or brittle scripts.
4. **Customer Concentration Cliff:** Any single customer >25% of revenue (or top-3 >50%) is not a SaaS company-it is a fragile consulting contract with binary churn risk.
5. **Fake Unit Economics (Hidden COGS & Burn Multiple):** Recalculate gross margin including cloud/inference, onboarding labor, and support. Flag Net Burn Multiple `> 2.0x` as capital incineration.
6. **Cap Table & Governance Rot:** Check for >15% dead equity (departed co-founders without reverse vesting), toxic liquidation preferences (>1x participating), or unresolved IP assignment from contractors.
7. **Backchannel Reference Checks (Never Only Founder-Supplied Refs):** Speak directly to 2 churned customers and 1 former employee (via lawful network intros) to surface execution reality.

### 1.2. Portfolio & Return Discipline
- **Cash Over Paper:** Track **DPI** (actual cash returned to LPs) separately from **TVPI** (paper markups). Paper MOIC does not pay bills.
- **Power-Law Reserve Sizing:** Reserve 40-50% of fund capital for follow-on pro-rata into breakout winners (top 10% of portfolio drives >80% of returns); never throw good money after flat/zombie companies out of sunk-cost bias.
- **Asymmetric Downside Floor:** In PE/Family Office deals, structure downside protection (asset backing, cash covenants, milestone tranches) before modeling bull-case IRR.

---

## 2. Large-Org Control & People Power (100+ Headcount / Holdings)

At 100+ people, the founder's #1 enemy is **information distortion across 3 layers of management**.

### 2.1. Anti-Watermelon Reporting ("Green Outside, Red Inside")
Middle managers naturally sanitize bad news before it reaches the CEO/Board. Defeat this structurally:
- **Skip-Level Gemba Audits:** Randomly inspect raw, unaggregated ground truth every 2 weeks-the last 10 escalated support tickets, last 5 lost enterprise deals, actual production incident logs, and raw customer churn reasons.
- **Independent Audit Channel:** Never let the same executive who owns revenue targets also own the BI/Finance numbers that report them (`Author != Reviewer`).
- **Subsidiary / Holding Principal-Agent Guard:** In multi-entity holdings, tie subsidiary CEO bonuses to **audited free cash flow and ROIC**, never top-line revenue (which incentivizes unprofitable discounting and empire-building).

### 2.2. People Power: Hiring A-Players & Clean Exits
- **Hire on Work Samples, Not Charm:** Replace unstructured interviews with paid real-world stress cases and structured backchannel checks. One A-player outperforms five average hires and requires zero micromanagement.
- **Fast Diagnosis of Toxic / Passive-Aggressive Performers:** High-competence, low-integrity actors ("brilliant jerks" or silent saboteurs) destroy 3x more team throughput than they produce. Never tolerate open sabotage to protect short-term delivery.
- **Clean Exit Protocol (Zero Legal Mines):** Document objective KPI/SLA misses -> execute a short, binary 30-day PIP *or* immediate mutual separation with clean severance and mutual release -> revoke system/data access *simultaneously* with notification -> communicate calmly to the team within 2 hours so rumors do not fill the vacuum.

### 2.3. Post-M&A Integration (First 90 Days)
- **Day 1:** Lock treasury/bank signatories, legal authority limits, and admin access.
- **Days 1-30:** Lock key revenue/engineering talent with milestone retention; audit real customer contracts and hidden liabilities.
- **Days 30-90:** Eliminate duplicate back-office overhead and unify financial reporting into one ledger.

---

## 3. Public Narrative, GR & Crisis PR Warfare

In public markets, B2G, and politics, **perception creates facts on the ground**. Control the frame lawfully and decisively:

- **Frame Ownership (Never Repeat the Attacker's Frame):** In the first 2 hours of a dispute or media attack, whoever sets the core frame wins. Never lead with *"We are NOT guilty of X"* (which reinforces X)-pivot immediately to verified numbers, public-interest impact, and concrete actions.
- **Golden Hour Crisis Triage:** Classify incoming heat before speaking: *(a)* **Real Operational Failure** (own it fast, publish containment steps and timeline), *(b)* **Coordinated Smear / Competitor FUD** (publish 1 concise fact sheet backed by primary records; never get dragged into emotional comment wars), or *(c)* **Regulatory Inquiry** (engage counsel, align on statutory wording, keep communications formal and documented).
- **Budget & Legislative Timing (GR):** Map formal fiscal, procurement, and legislative calendars 6-12 months ahead. Anchor every proposal to an *existing* public mandate, measurable state KPI, or cost-saving metric-never rely on personal favors that vanish after the next leadership rotation.
