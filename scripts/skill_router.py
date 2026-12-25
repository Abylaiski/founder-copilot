#!/usr/bin/env python3
"""2-Stage Context-Budgeted Skill & Tool Orchestrator (BM25 + Collision Guard).

Prevents context-window bloat by indexing installed skills (`SKILL.md`) and local
tool scripts (`scripts/*.py`) into a compact JSON index, then routing each user
request to at most Top-K non-overlapping skills and tools within a strict token budget.

Zero external dependencies (Python 3 stdlib only).

Commands:
  skill_router.py index --skills-dir ~/.agents/skills [--scripts-dir scripts] [--out .agent/BRAIN/skills_index.json]
  skill_router.py route --q "pricing unit economics" [--top 2] [--max-tokens 4000] [--json]
  skill_router.py dispatch --q "postgres migration cloud cost" [--graph references/routing_graph.json] [--max-leaves 2] [--json]
  skill_router.py audit [--index .agent/BRAIN/skills_index.json] [--json]
"""
import argparse
import json
import math
import os
import re
import sys
from collections import Counter

DEFAULT_INDEX = os.path.join(".agent", "BRAIN", "skills_index.json")


def expand_path(p):
    return os.path.abspath(os.path.expanduser(os.path.expandvars(p)))


def tokenize(text):
    raw = re.findall(r"[a-z0-9а-яё]+", (text or "").lower())
    out = []
    for t in raw:
        if len(t) < 2:
            continue
        out.append(t)
        if len(t) >= 6:
            out.append(t[:5])
    return out


def parse_frontmatter(text):
    m = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.S)
    if not m:
        return "", ""
    block = m.group(1)
    name = ""
    desc = ""
    nm = re.search(r"^name:\s*(.+)$", block, re.M)
    if nm:
        name = nm.group(1).strip().strip("\"'")
    dm = re.search(r"^description:\s*[>|]-?\r?\n((?:[ \t]+.*\r?\n?)+)", block, re.M)
    if dm:
        desc = " ".join(line.strip() for line in dm.group(1).splitlines() if line.strip())
    else:
        dm2 = re.search(r"^description:\s*(.+)$", block, re.M)
        if dm2:
            desc = dm2.group(1).strip().strip("\"'")
    return name, desc


def extract_script_summary(path):
    try:
        with open(path, encoding="utf-8") as fh:
            src = fh.read(2048)
    except OSError:
        return ""
    m = re.search(r'"""(.*?)"""', src, re.S)
    if not m:
        m = re.search(r"'''(.*?)'''", src, re.S)
    if not m:
        return ""
    first_line = next((ln.strip() for ln in m.group(1).splitlines() if ln.strip()), "")
    return first_line[:220]


def estimate_tokens(text):
    return max(1, len(text) // 4)


def detect_collisions(skills, threshold=0.35):
    toks = {s["name"]: set(tokenize(f"{s['name']} {s['description']}")) for s in skills}
    names = sorted(toks.keys())
    pairs = []
    for i in range(len(names)):
        a = names[i]
        ta = toks[a]
        if not ta:
            continue
        for j in range(i + 1, len(names)):
            b = names[j]
            tb = toks[b]
            if not tb:
                continue
            sim = len(ta & tb) / len(ta | tb)
            if sim >= threshold:
                pairs.append({"a": a, "b": b, "similarity": round(sim, 3)})
    pairs.sort(key=lambda x: (-x["similarity"], x["a"], x["b"]))
    return pairs


def build_index(skills_dirs, scripts_dir=None):
    skills_by_name = {}
    for raw_dir in skills_dirs:
        root = expand_path(raw_dir)
        if not os.path.isdir(root):
            continue
        for cur, dirs, files in os.walk(root):
            dirs[:] = [d for d in sorted(dirs) if not d.startswith(".") and d not in ("node_modules", "__pycache__")]
            if "SKILL.md" in files:
                spath = os.path.join(cur, "SKILL.md")
                try:
                    with open(spath, encoding="utf-8") as fh:
                        content = fh.read()
                except OSError:
                    continue
                name, desc = parse_frontmatter(content)
                if not name:
                    name = os.path.basename(cur)
                if name not in skills_by_name:
                    skills_by_name[name] = {
                        "name": name,
                        "description": desc,
                        "path": spath,
                        "catalog_tokens": estimate_tokens(f"{name}: {desc}"),
                        "full_tokens": estimate_tokens(content),
                    }

    tools = []
    if scripts_dir:
        sroot = expand_path(scripts_dir)
        if os.path.isdir(sroot):
            for fn in sorted(os.listdir(sroot)):
                if fn.endswith(".py") and not fn.startswith("_"):
                    tpath = os.path.join(sroot, fn)
                    summary = extract_script_summary(tpath)
                    tools.append({
                        "name": fn,
                        "description": summary,
                        "path": tpath,
                    })

    skills = sorted(skills_by_name.values(), key=lambda x: x["name"])
    collisions = detect_collisions(skills)
    return {
        "version": 1,
        "skills": skills,
        "tools": tools,
        "collisions": collisions,
        "total_catalog_tokens": sum(s["catalog_tokens"] for s in skills),
    }


def save_index(path, data):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def load_index(path):
    if not os.path.isfile(path):
        raise SystemExit(f"Error: index not found at {path!r}. Run `skill_router.py index --skills-dir <dir>` first.")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def bm25_rank(items, query_text, k1=1.5, b=0.75):
    q_tokens = set(tokenize(query_text))
    if not items or not q_tokens:
        return []
    docs = []
    df = Counter()
    total_len = 0
    for it in items:
        toks = tokenize(f"{it['name']} {it['name']} {it.get('description', '')}")
        tf = Counter(toks)
        docs.append((it, tf, len(toks) or 1))
        total_len += len(toks) or 1
        for t in tf:
            df[t] += 1
    N = len(items)
    avgdl = total_len / N
    scored = []
    for it, tf, dl in docs:
        s = 0.0
        for qt in q_tokens:
            f = tf.get(qt, 0)
            if f == 0:
                continue
            idf = math.log(1.0 + (N - df[qt] + 0.5) / (df[qt] + 0.5))
            s += idf * (f * (k1 + 1.0)) / (f + k1 * (1.0 - b + b * dl / avgdl))
        if s > 0:
            scored.append((round(s, 4), it))
    scored.sort(key=lambda x: (-x[0], x[1]["name"]))
    return scored


def route_query(index_data, query_text, top=2, max_tokens=4000):
    collision_map = {}
    for c in index_data.get("collisions", []):
        collision_map.setdefault(c["a"], set()).add(c["b"])
        collision_map.setdefault(c["b"], set()).add(c["a"])

    ranked_skills = bm25_rank(index_data.get("skills", []), query_text)
    selected_skills = []
    suppressed = []
    used_tokens = 0
    selected_names = set()

    for score, sk in ranked_skills:
        if len(selected_skills) >= top:
            break
        # Suppress competing skills that collide with an already selected higher-ranked skill
        colliding_with = sorted(collision_map.get(sk["name"], set()) & selected_names)
        if colliding_with:
            suppressed.append({"name": sk["name"], "reason": f"collides with {colliding_with[0]}"})
            continue
        cost = sk.get("full_tokens", 0)
        if selected_skills and (used_tokens + cost) > max_tokens:
            suppressed.append({"name": sk["name"], "reason": f"exceeds token budget ({used_tokens + cost} > {max_tokens})"})
            continue
        entry = dict(sk)
        entry["score"] = score
        selected_skills.append(entry)
        selected_names.add(sk["name"])
        used_tokens += cost

    ranked_tools = bm25_rank(index_data.get("tools", []), query_text)[:top]
    selected_tools = [dict(t, score=sc) for sc, t in ranked_tools]

    return {
        "query": query_text,
        "selected_skills": selected_skills,
        "selected_tools": selected_tools,
        "suppressed_skills": suppressed,
        "estimated_load_tokens": used_tokens,
        "max_tokens": max_tokens,
    }


DEFAULT_ROUTING_GRAPH = os.path.join("references", "routing_graph.json")


def load_routing_graph(path=None):
    target = path or DEFAULT_ROUTING_GRAPH
    if not os.path.isfile(target):
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        alt = os.path.join(base, "references", "routing_graph.json")
        if os.path.isfile(alt):
            target = alt
        else:
            raise FileNotFoundError(f"Routing graph not found: {target}")
    with open(target, encoding="utf-8") as fh:
        return json.load(fh), target


def validate_routing_graph(graph, repo_root):
    errors = []
    domains = graph.get("domains", {})
    leaves = graph.get("leaves", [])
    seen = set()
    for leaf in leaves:
        lid = leaf.get("id", "")
        if not lid:
            errors.append("leaf missing id")
            continue
        if lid in seen:
            errors.append(f"duplicate leaf id: {lid}")
        seen.add(lid)
        if leaf.get("domain") not in domains:
            errors.append(f"{lid}: unknown domain '{leaf.get('domain')}'")
        pb = (leaf.get("playbook") or "").split("#", 1)[0]
        if pb and not os.path.isfile(os.path.join(repo_root, pb)):
            errors.append(f"{lid}: missing playbook '{pb}'")
        for sc in leaf.get("scripts", []):
            if not os.path.isfile(os.path.join(repo_root, sc)):
                errors.append(f"{lid}: missing script '{sc}'")
    for leaf in leaves:
        for edge in leaf.get("cross_edges", []):
            if edge not in seen:
                errors.append(f"{leaf.get('id')}: broken cross_edge '{edge}'")
    return errors


def dispatch_query(graph, query_text, max_leaves=2, include_cross_edge=True):
    """Shallow Hierarchical DAG dispatch: score leaves by trigger + BM25, expand 1-hop cross-edge."""
    leaves = graph.get("leaves", [])
    by_id = {lf["id"]: lf for lf in leaves}
    q_low = (query_text or "").lower()
    q_toks = set(tokenize(query_text))

    docs = []
    for lf in leaves:
        blob = " ".join([
            lf["id"].replace(".", " ").replace("_", " "),
            lf.get("domain", ""),
            " ".join(lf.get("triggers", [])),
            " ".join(lf.get("scripts", [])),
        ])
        docs.append({"item": lf, "toks": tokenize(blob)})

    N = len(docs) or 1
    df = Counter()
    for d in docs:
        for t in set(d["toks"]):
            df[t] += 1
    avgdl = sum(len(d["toks"]) for d in docs) / N or 1.0

    scored = []
    for d in docs:
        lf = d["item"]
        tf = Counter(d["toks"])
        dl = len(d["toks"]) or 1
        bm25 = 0.0
        for qt in q_toks:
            if qt not in tf:
                continue
            idf = math.log(1.0 + (N - df[qt] + 0.5) / (df[qt] + 0.5))
            num = tf[qt] * 2.5
            den = tf[qt] + 1.5 * (0.25 + 0.75 * (dl / avgdl))
            bm25 += idf * (num / den)

        # Direct phrase/stem trigger boost for high precision
        trig_bonus = 0.0
        matched_triggers = []
        for tr in lf.get("triggers", []):
            tl = tr.lower()
            if tl in q_low:
                trig_bonus += 2.5 if " " in tl else 1.5
                matched_triggers.append(tr)

        total = round(bm25 + trig_bonus, 3)
        if total > 0:
            scored.append((total, lf, matched_triggers))

    scored.sort(key=lambda x: (-x[0], x[1]["id"]))
    selected = []
    selected_ids = set()
    for score, lf, trs in scored:
        if len(selected) >= max_leaves:
            break
        selected.append({
            "id": lf["id"],
            "domain": lf["domain"],
            "score": score,
            "role": "primary" if not selected else "secondary",
            "playbook": lf.get("playbook"),
            "scripts": lf.get("scripts", []),
            "matched_triggers": trs[:5],
        })
        selected_ids.add(lf["id"])

    # Fill 2nd slot with top 1-hop cross_edge from primary if only 1 strong hit
    cross_hint = None
    if include_cross_edge and selected:
        primary = by_id[selected[0]["id"]]
        for edge in primary.get("cross_edges", []):
            if edge in by_id and edge not in selected_ids:
                tgt = by_id[edge]
                cross_hint = {
                    "id": tgt["id"],
                    "domain": tgt["domain"],
                    "playbook": tgt.get("playbook"),
                    "scripts": tgt.get("scripts", []),
                }
                break

    domains_active = []
    for s in selected:
        if s["domain"] not in domains_active:
            domains_active.append(s["domain"])

    return {
        "query": query_text,
        "domains": domains_active,
        "selected_leaves": selected,
        "cross_edge_hint": cross_hint,
        "max_leaves": max_leaves,
        "spawn_subagent": False,
        "note": "Load only listed playbook #section(s) and scripts; spawn subagent only for >3 file reads or heavy I/O.",
    }


def cmd_dispatch(a):
    graph, gpath = load_routing_graph(a.graph)
    if a.validate:
        root = os.path.dirname(os.path.dirname(os.path.abspath(gpath)))
        errs = validate_routing_graph(graph, root)
        if errs:
            for e in errs:
                print(f"ERROR: {e}")
            raise SystemExit(1)
        print(f"OK: {len(graph.get('domains', {}))} domains, {len(graph.get('leaves', []))} leaves valid ({gpath})")
        return
    if not a.q:
        print("error: --q is required unless --validate is used", file=sys.stderr)
        raise SystemExit(2)
    res = dispatch_query(graph, a.q, max_leaves=max(1, a.max_leaves))
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return
    if not res["selected_leaves"]:
        print("dispatch: Tier 0 (no leaf matched; answer directly without loading extra playbooks)")
        return
    print(f"dispatch: domains={','.join(res['domains'])} | q={res['query']}")
    for s in res["selected_leaves"]:
        scr = ", ".join(s["scripts"]) if s["scripts"] else "-"
        print(f"  [{s['role']}] {s['id']} (score={s['score']}) -> {s['playbook']} | scripts: {scr}")
    if res["cross_edge_hint"]:
        ch = res["cross_edge_hint"]
        print(f"  [cross-edge] {ch['id']} ({ch['domain']}) -> {ch['playbook']} | scripts: {', '.join(ch['scripts'])}")


def cmd_index(a):
    data = build_index(a.skills_dir, scripts_dir=a.scripts_dir)
    save_index(a.out, data)
    print(
        f"Indexed {len(data['skills'])} skills, {len(data['tools'])} tools, "
        f"{len(data['collisions'])} collision pairs (catalog={data['total_catalog_tokens']} est. tokens) -> {a.out}"
    )


def cmd_route(a):
    idx = load_index(a.index)
    res = route_query(idx, a.q, top=a.top, max_tokens=a.max_tokens)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return
    print(f"# Skill & Tool Route: `{res['query']}` (budget: {res['estimated_load_tokens']}/{res['max_tokens']} est. tokens)")
    print("## Selected Skills")
    if not res["selected_skills"]:
        print("- _None (handle directly in Tier 0/1 without loading extra skills)_")
    for s in res["selected_skills"]:
        print(f"- **{s['name']}** (score={s['score']}, ~{s['full_tokens']} tok) → `{s['path']}`")
    if res["selected_tools"]:
        print("## Selected Local Scripts")
        for t in res["selected_tools"]:
            print(f"- **`{t['name']}`** (score={t['score']}): {t['description']}")
    if res["suppressed_skills"]:
        print("## Suppressed (Anti-Bloat / Collision Guard)")
        for sup in res["suppressed_skills"]:
            print(f"- `{sup['name']}` — {sup['reason']}")


def cmd_audit(a):
    idx = load_index(a.index)
    skills = idx.get("skills", [])
    heaviest = sorted(skills, key=lambda s: -s.get("full_tokens", 0))[:5]
    bloated_descriptions = []
    for s in skills:
        words = len((s.get("description") or "").split())
        if words > a.max_desc_words:
            bloated_descriptions.append({
                "name": s["name"],
                "description_words": words,
                "catalog_tokens": s.get("catalog_tokens", 0),
            })
    bloated_descriptions.sort(key=lambda x: -x["description_words"])
    report = {
        "total_skills": len(skills),
        "total_tools": len(idx.get("tools", [])),
        "per_turn_catalog_tokens": idx.get("total_catalog_tokens", 0),
        "collision_pairs": idx.get("collisions", []),
        "bloated_descriptions": bloated_descriptions,
        "heaviest_skills": [{"name": s["name"], "full_tokens": s["full_tokens"]} for s in heaviest],
    }
    if a.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(
            f"Skill Catalog Audit: {report['total_skills']} skills, "
            f"~{report['per_turn_catalog_tokens']} tokens/turn catalog overhead, "
            f"{len(report['collision_pairs'])} overlapping pairs, "
            f"{len(bloated_descriptions)} bloated descriptions (>{a.max_desc_words}w)"
        )
        for c in report["collision_pairs"][:10]:
            print(f"  [COLLISION {c['similarity']}] {c['a']} <-> {c['b']}")
        for b in bloated_descriptions[:10]:
            print(f"  [DESC_BLOAT] {b['name']}: {b['description_words']} words (~{b['catalog_tokens']} always-on tok/turn)")
        for h in report["heaviest_skills"]:
            print(f"  [HEAVY] {h['name']}: ~{h['full_tokens']} tokens")


def main(argv=None):
    p = argparse.ArgumentParser(description="2-Stage Context-Budgeted Skill & Tool Orchestrator")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_idx = sub.add_parser("index", help="Index installed skills and local scripts")
    p_idx.add_argument("--skills-dir", action="append", required=True, help="Skill root directory (repeatable)")
    p_idx.add_argument("--scripts-dir", default="scripts", help="Optional local scripts directory")
    p_idx.add_argument("--out", default=DEFAULT_INDEX)
    p_idx.set_defaults(fn=cmd_index)

    p_rt = sub.add_parser("route", help="Route a user task to Top-K non-overlapping skills & tools")
    p_rt.add_argument("--q", required=True, help="Task description or keywords")
    p_rt.add_argument("--top", type=int, default=2, help="Max skills and tools to select (default 2)")
    p_rt.add_argument("--max-tokens", type=int, default=4000, help="Token budget for loaded SKILL.md files")
    p_rt.add_argument("--index", default=DEFAULT_INDEX)
    p_rt.add_argument("--json", action="store_true")
    p_rt.set_defaults(fn=cmd_route)

    p_dsp = sub.add_parser("dispatch", help="Shallow DAG dispatch: map query to domain + Top-K leaves + cross-edge")
    p_dsp.add_argument("--q", default="", help="Task description or RU/EN keywords")
    p_dsp.add_argument("--graph", default=None, help="Path to routing_graph.json")
    p_dsp.add_argument("--max-leaves", type=int, default=2, help="Max leaves to load (default 2)")
    p_dsp.add_argument("--validate", action="store_true", help="Validate all graph paths and cross_edges")
    p_dsp.add_argument("--json", action="store_true")
    p_dsp.set_defaults(fn=cmd_dispatch)

    p_aud = sub.add_parser("audit", help="Audit skill catalog overhead, bloated descriptions, and overlapping collisions")
    p_aud.add_argument("--index", default=DEFAULT_INDEX)
    p_aud.add_argument("--max-desc-words", type=int, default=60, help="Warn if SKILL.md description exceeds N words (default 60)")
    p_aud.add_argument("--json", action="store_true")
    p_aud.set_defaults(fn=cmd_audit)

    args = p.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
