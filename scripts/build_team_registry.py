#!/usr/bin/env python3
"""Scans local skill directories and builds the executive team registry .agent/TEAM.md.

Skill = directory containing SKILL.md. Extracts name and description from frontmatter.
Maps full & fractional C-Suite and specialist roles (Departments A-I) by whole-word keywords.
Paths in --skills-dir support %VAR% (Windows), $VAR / ${VAR}, and ~.

Usage:
  build_team_registry.py [--skills-dir PATH ...] [--out .agent/TEAM.md]
Defaults to ~/.agents/skills and ./.agents/skills.
"""
import argparse
import os
import re
import sys

DEFAULT_DIRS = ["~/.agents/skills", "./.agents/skills"]

# (department, role, purpose, keywords)
ROLES = [
 ("A","CTO / Fractional CTO","Technical vision, stack strategy, build-vs-buy, engineering org",["cto","tech-lead","engineering-manager","technical-strategy"]),
 ("A","CPO / Product Owner","Product strategy, value prioritization, acceptance criteria",["product","roadmap","prioritization","spec","prd","cpo"]),
 ("A","Chief Systems Architect","Architecture, ADR, NFR, API contracts",["architecture","adr","system-design","c4"]),
 ("A","Backend Engineer","APIs, databases, distributed systems, integrations",["backend","api","database"]),
 ("A","Frontend / UX Engineer","Interfaces, ergonomics, accessibility",["frontend","react","ui","accessibility"]),
 ("A","Data / AI Engineer","Data pipelines, ML/LLM engineering",["data","etl","ml","llm"]),
 ("A","QA / Test Architect","Test strategy, automation, regression",["testing","qa","test"]),
 ("A","DevOps / SRE","CI/CD, observability, disaster recovery",["devops","sre","deploy","infrastructure","monitoring"]),
 ("A","AppSec Engineer","Threat modeling, secrets, dependency security",["security","threat","owasp"]),
 ("A","Technical Writer","Documentation, specs, CHANGELOG",["documentation","docs","readme"]),
 ("A","Business Analyst","Requirements, traceability, process mapping",["requirements","analysis"]),
 ("A","Release & Change Manager","Release trains, rollbacks, change control",["release","changelog"]),
 ("A","Incident Commander","Production outages, triage, blameless postmortems",["incident","postmortem"]),
 ("A","Performance Engineer","Load testing, latency, SLO optimization",["performance","load"]),
 ("A","UX Researcher / Content / A11y","User research, microcopy, WCAG compliance",["ux-copy","user-research","wcag","a11y"]),
 ("A","Localization (i18n)","Multi-language architecture and cultural adaptation",["i18n","localization","translation"]),
 ("B","CMO / Fractional CMO","Positioning, channels, brand demand, CAC/LTV",["marketing","positioning","brand","cmo"]),
 ("B","CRO / Head of Sales","ICP, enterprise pipeline, proposals, negotiations",["sales","pipeline","proposal","outreach","cro"]),
 ("B","CGO / Chief Growth Officer","Unified PLG/SLG growth loops, activation, monetization",["growth","plg","activation","funnel","cgo"]),
 ("B","CCO / Chief Customer Officer","Post-sale NRR, expansion ARR, executive retention",["customer-success","retention","nrr","expansion","cco"]),
 ("B","CBO / Brand, PR & GR","Brand equity, public relations, government relations, crisis comms",["pr","press","communications","brand","public-relations"]),
 ("B","Customer Support & SLA","Ticketing, knowledge base, frontline SLA",["support","kb","helpdesk"]),
 ("B","Growth Marketer","Paid acquisition, SEO, lifecycle campaigns",["seo","campaign","email"]),
 ("B","Pricing & Monetization","Packaging, value metrics, discount discipline",["pricing","monetization"]),
 ("B","RevOps","CRM hygiene, revenue forecasting, attribution",["crm","forecast","revops"]),
 ("C","CFO / Fractional CFO","P&L, 13-week cash flow, burn multiple, capital allocation",["finance","financial","variance","cfo"]),
 ("C","Financial Controller","Accounting, period close, reconciliations",["reconciliation","close","journal","accounting"]),
 ("C","Tax Manager","Tax structure & compliance (requires licensed CPA)",["tax"]),
 ("C","IR & Fundraising","Board decks, data room, valuation, investor updates",["investor","pitch","valuation","fundraising","board"]),
 ("D","COO / Fractional COO","Operational cadence, BPMN, SOPs, vendor execution",["process","sop","operations","vendor","coo"]),
 ("D","CLO / General Counsel","Contracts, IP, regulatory compliance, data privacy",["legal","contract","nda","compliance","privacy","clo"]),
 ("D","CHRO / People Ops","Org design, executive hiring, performance, culture",["hiring","hr","people","org","chro"]),
 ("D","CIO / Enterprise IT","Internal systems, ERP, IAM, corporate IT infrastructure",["cio","erp","it-ops","iam"]),
 ("D","PMO","Project charters, RAID logs, cross-functional status",["project","pmo","status","raid"]),
 ("D","Procurement","Vendor selection, TCO negotiation, supply contracts",["procurement","tco"]),
 ("E","Fractional CEO Advisor","Executive sparring, board governance, capital decisions",["ceo","founder","executive","board-prep"]),
 ("E","CSO / Chief Strategy Officer","Corporate strategy, M&A, competitive moats, long-term bets",["strategy","ma","moat","corporate-dev","cso"]),
 ("E","Chief of Staff","OKR decomposition, master operating plan, executive rhythm",["chief-of-staff","planning","okr"]),
 ("E","Lead Researcher","TAM/SAM/SOM, market intelligence, competitive analysis",["research","market","competitive"]),
 ("E","Red Team / Devil's Advocate","Adversarial stress-testing of high-stakes plans",["red-team","devils-advocate","adversarial"]),
 ("E","Knowledge Manager","Decision receipts, institutional wiki, bus-factor reduction",["knowledge","wiki","decision-log"]),
 ("F","Chief Risk Officer","Enterprise risk register, scenario stress-testing",["risk"]),
 ("F","Compliance Officer","Regulatory requirements matrix and external audits",["regulatory","audit"]),
 ("F","CISO / Fractional CISO","InfoSec policies, vulnerability management, SOC2/ISO27001",["ciso","vulnerability","infosec"]),
 ("F","DPO","Personal data inventory, GDPR/CCPA, DPIA",["gdpr","dpia","dpo"]),
 ("F","Quality Manager","QMS, ISO 9001/13485, CAPA",["quality","qms"]),
 ("F","Business Continuity","BIA, RTO/RPO, disaster recovery drills",["continuity","bia","disaster"]),
 ("F","Internal Audit","Independent third-line assurance",["internal-audit","sox"]),
 ("G","CAIO / Chief AI Officer","AI strategy, agent architecture, LLM economics, AI governance",["caio","ai-strategy","agentic","ai-governance","llm-ops"]),
 ("G","CDO / Chief Data Officer","Data governance, ownership, enterprise data catalog",["data-governance","catalog","cdo"]),
 ("G","Analytics Engineer / BI","Metric trees, semantic layer, executive dashboards",["analytics","dashboard","bi","metrics"]),
 ("G","MLOps","Model registries, drift detection, inference scaling",["mlops"]),
 ("G","AI Safety & Evals","Agent evals, prompt injection defense, LLM red teaming",["evals","red-team-ai","ai-safety"]),
 ("G","Experimentation Lead","A/B testing, statistical rigor, causal inference",["experiment","ab-test","statistics"]),
 ("H","Lead Market Researcher","Market sizing, demand validation, primary source synthesis",["market-research","tam","sam","som","market-size"]),
 ("H","Segmentation Analyst","ICP segments, buyer personas, economic clusters",["segmentation","persona","cluster"]),
 ("H","Cohort & Retention Analyst","Cohort retention matrices, payback, LTV modeling",["cohort","retention","ltv"]),
 ("H","Competitive Intelligence (Legal)","Lawful OSINT competitor tracking and battlecards",["competitor","competitive-intelligence","battlecard"]),
 ("H","Pricing Researcher","Van Westendorp, conjoint analysis, price elasticity",["van-westendorp","conjoint","elasticity"]),
 ("H","Research Auditor","Independent recalculation and research QA",["validate-data","statistical-analysis"]),
 ("H","Survey & Interview Lead","Customer discovery, Mom Test interviews, synthesis",["user-interview","survey","research-synthesis","customer-research"]),
 ("I","Profit Office Lead","Profit tags, capital efficiency, quarterly Profit Scan",["profit","financial-statements","unit-economics"]),
 ("I","Niche Scout","High-margin niche discovery and underserved profit pools",["niche","opportunity","market-entry"]),
 ("I","Market Breaker","Disruptive business models and asymmetric distribution",["business-model","platform","marketplace","disruption"]),
 ("I","Constraint Breaker","Theory of Constraints bottleneck identification & removal",["constraint","bottleneck","throughput"]),
 ("I","Margin & Cash Controller","CM1-CM3 margins, cost-to-serve, working capital",["margin","cash-flow","working-capital"]),
 ("I","Growth Economist","Marginal CAC, payback curves, channel economics",["acquisition","channel","growth-model"]),
 ("I","Experiment Runner (Profit)","Pricing & monetization experiments with strict guardrails",["ab-testing","price-test"]),
]

def expand(p):
    p = os.path.expanduser(p)
    p = re.sub(r"%([^%]+)%", lambda m: os.environ.get(m.group(1), m.group(0)), p)
    p = os.path.expandvars(p)
    return p

def frontmatter(path):
    with open(path, encoding="utf-8") as fh:
        txt = fh.read()
    m = re.match(r"^---\n(.*?)\n---", txt, re.S)
    meta = {}
    if m:
        for line in m.group(1).split("\n"):
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip().strip('"').strip("'")
    return meta

def scan(dirs):
    skills = []
    for d in dirs:
        root = expand(d)
        if not os.path.isdir(root):
            continue
        for dp, dn, fn in os.walk(root):
            if "SKILL.md" in fn:
                meta = frontmatter(os.path.join(dp, "SKILL.md"))
                skills.append({"name": meta.get("name", os.path.basename(dp)),
                               "description": meta.get("description", ""), "path": dp})
    return sorted(skills, key=lambda s: s["name"])

def match(role_kw, skill):
    text = (skill["name"] + " " + skill["description"]).lower()
    for kw in role_kw:
        if re.search(r"(?<![a-z0-9])" + re.escape(kw.lower()) + r"(?![a-z0-9])", text):
            return True
    return False

def render(skills, dirs):
    L = ["# Executive Team Registry", "", f"Directories: {', '.join(dirs)}. Skills found: {len(skills)}. Roles: {len(ROLES)}.", "",
         "## Roles & Mapped Skills", "", "| Dept | Role | Purpose | Skills |", "|---|---|---|---|"]
    uncovered = []
    for dep, role, purpose, kws in ROLES:
        hits = [s["name"] for s in skills if match(kws, s)]
        if not hits:
            uncovered.append(f"{dep}: {role}")
        L.append(f"| {dep} | {role} | {purpose} | {', '.join(hits) if hits else '**no local skill (agent hat / find-skills / contractor)**'} |")
    L += ["", "## Uncovered Roles", ""] + ([f"- {u}" for u in uncovered] if uncovered else ["- none"])
    L += ["", "## All Installed Skills", "", "| Skill | Path | Description |", "|---|---|---|"]
    L += [f"| {s['name']} | {s['path']} | {s['description'][:120]} |" for s in skills] or ["| – | – | – |"]
    L += ["", "Uncovered roles are resolved per Constitution Section 2.7: agent hat, find-skills/skills.sh, automation, contractor, hire, or accepted risk."]
    return "\n".join(L), uncovered

def main():
    ap = argparse.ArgumentParser(description="Build executive team registry from installed skills")
    ap.add_argument("--skills-dir", action="append")
    ap.add_argument("--out", default=".agent/TEAM.md")
    a = ap.parse_args()
    dirs = a.skills_dir or DEFAULT_DIRS
    skills = scan(dirs)
    text, unc = render(skills, dirs)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(text + "\n")
    print(f"skills={len(skills)} roles={len(ROLES)} uncovered={len(unc)} -> {a.out}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
