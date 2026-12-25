#!/usr/bin/env python3
"""Agent 2nd Brain (v2): Honeycomb Knowledge Graph with BM25 + Personalized PageRank
and SHA-256 source-file staleness detection.

Zero external dependencies (Python 3 stdlib only). Maintains a lightweight knowledge
graph in `.agent/BRAIN/graph.json` and a compact index in `.agent/BRAIN/MAP.md`.

Commands:
  memory_graph.py add-node --id pricing-v2 --type decision --title "Tiered Pricing" \
                           --summary "3 tiers; enterprise requires custom SLA" \
                           --source docs/pricing.md --tags "pricing,revenue"
  memory_graph.py link     --src pricing-v2 --dst enterprise-sla --rel depends_on
  memory_graph.py query    --q "pricing sla" [--hops 2] [--limit 10] [--json]
  memory_graph.py map      [--out .agent/BRAIN/MAP.md] [--mermaid]
  memory_graph.py helicopter [--json]
  memory_graph.py verify   [--strict] [--json]
  memory_graph.py prune    [--older-than-days 90] [--today YYYY-MM-DD] [--apply]
  memory_graph.py stats
"""
import argparse
import ast
import hashlib
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict, deque
from datetime import date, timedelta

DEFAULT_GRAPH = os.path.join(".agent", "BRAIN", "graph.json")
DEFAULT_MAP = os.path.join(".agent", "BRAIN", "MAP.md")

NODE_TYPES = {
    "goal", "decision", "file", "concept", "entity", "person",
    "risk", "constraint", "insight", "task",
}
RELATIONS = {
    "depends_on", "blocks", "owns", "relates_to",
    "contradicts", "supersedes", "located_in", "informs",
    "interacted_with", "must_interact_with",
}
PROVENANCE_LEVELS = {"verified", "inferred", "ambiguous"}


def slugify(text):
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:64] or "node"


def tokenize(text):
    """Extract lowercase alphanumeric tokens (Latin + Cyrillic) with light prefix stemming."""
    raw = re.findall(r"[a-z0-9а-яё]+", (text or "").lower())
    out = []
    for t in raw:
        if len(t) < 2:
            continue
        out.append(t)
        # Light suffix-trim stem for cross-inflection matching (e.g. pricing/price, тарифы/тариф)
        if len(t) >= 6:
            out.append(t[:5])
    return out


def file_sha256(path):
    if not path or path.startswith(("http://", "https://")):
        return None
    if not os.path.isfile(path):
        return None
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def check_source_freshness(node):
    """Return 'ok', 'stale', 'missing', or 'untracked' for a node's source file."""
    src = node.get("source", "")
    stored_hash = node.get("source_sha256", "")
    if not src or src.startswith(("http://", "https://")):
        return "untracked"
    if not os.path.isfile(src):
        return "missing" if stored_hash else "untracked"
    if not stored_hash:
        return "untracked"
    current = file_sha256(src)
    return "ok" if current == stored_hash else "stale"


def today_iso(override=None):
    if override:
        try:
            date.fromisoformat(override)
        except ValueError:
            raise SystemExit(f"Error: date must be YYYY-MM-DD, got: {override!r}")
        return override
    return date.today().isoformat()


def load_graph(path):
    if not os.path.exists(path):
        return {"version": 2, "nodes": {}, "edges": []}
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    data.setdefault("version", 2)
    data.setdefault("nodes", {})
    data.setdefault("edges", [])
    return data


def save_graph(path, data):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2, sort_keys=True)
    os.replace(tmp, path)


def parse_tags(raw):
    if not raw:
        return []
    seen, out = set(), []
    for part in re.split(r"[,;]+", raw):
        t = part.strip().lower()
        if t and t not in seen:
            seen.add(t)
            out.append(t)
    return out


def node_token_set(node):
    text = " ".join([
        node.get("title", ""),
        node.get("summary", ""),
        " ".join(node.get("tags", [])),
    ])
    return set(tokenize(text))


def find_similar_nodes(data, title, summary, tags=None, exclude_id="", threshold=0.45):
    """Detect potential duplicate nodes via Jaccard similarity over title+summary+tags."""
    target = set(tokenize(" ".join([title or "", summary or "", " ".join(tags or [])])))
    if not target:
        return []
    matches = []
    for nid, n in data["nodes"].items():
        if nid == exclude_id or n.get("status", "active") != "active":
            continue
        other = node_token_set(n)
        if not other:
            continue
        inter = len(target & other)
        union = len(target | other)
        sim = inter / union if union else 0.0
        if sim >= threshold:
            matches.append((round(sim, 3), nid, n.get("title", "")))
    matches.sort(key=lambda x: (-x[0], x[1]))
    return matches


def upsert_node(data, node_id, ntype, title, summary, source="", tags=None, weight=1, today=None):
    if ntype not in NODE_TYPES:
        raise SystemExit(f"Error: --type must be one of {sorted(NODE_TYPES)}, got: {ntype!r}")
    now = today_iso(today)
    nid = slugify(node_id or title)
    nodes = data["nodes"]
    existing = nodes.get(nid)
    merged_tags = list(tags or [])
    src_val = source if source else (existing.get("source", "") if existing else "")
    src_hash = file_sha256(src_val) or (existing.get("source_sha256", "") if existing else "")

    if existing:
        for t in existing.get("tags", []):
            if t not in merged_tags:
                merged_tags.append(t)
        node = {
            "id": nid,
            "type": ntype,
            "title": title or existing["title"],
            "summary": summary or existing["summary"],
            "source": src_val,
            "source_sha256": src_hash,
            "tags": sorted(set(merged_tags)),
            "weight": max(1, int(existing.get("weight", 1)) + max(1, int(weight))),
            "status": "active",
            "created_at": existing.get("created_at", now),
            "updated_at": now,
        }
    else:
        node = {
            "id": nid,
            "type": ntype,
            "title": title,
            "summary": summary,
            "source": src_val,
            "source_sha256": src_hash,
            "tags": sorted(set(merged_tags)),
            "weight": max(1, int(weight)),
            "status": "active",
            "created_at": now,
            "updated_at": now,
        }
    nodes[nid] = node
    return node


def upsert_edge(data, src, dst, rel, note="", provenance="verified", confidence=1.0, today=None):
    if rel not in RELATIONS:
        raise SystemExit(f"Error: --rel must be one of {sorted(RELATIONS)}, got: {rel!r}")
    if provenance not in PROVENANCE_LEVELS:
        raise SystemExit(f"Error: --provenance must be one of {sorted(PROVENANCE_LEVELS)}, got: {provenance!r}")
    conf = round(max(0.0, min(1.0, float(confidence))), 3)
    src_id, dst_id = slugify(src), slugify(dst)
    if src_id not in data["nodes"]:
        raise SystemExit(f"Error: source node not found: {src_id!r}")
    if dst_id not in data["nodes"]:
        raise SystemExit(f"Error: destination node not found: {dst_id!r}")
    if src_id == dst_id:
        raise SystemExit("Error: self-loops are not allowed.")
    now = today_iso(today)
    for e in data["edges"]:
        if e["src"] == src_id and e["dst"] == dst_id and e["rel"] == rel:
            if note:
                e["note"] = note
            e["provenance"] = provenance
            e["confidence"] = conf
            e["updated_at"] = now
            return e
    edge = {
        "src": src_id,
        "dst": dst_id,
        "rel": rel,
        "note": note or "",
        "provenance": provenance,
        "confidence": conf,
        "updated_at": now,
    }
    data["edges"].append(edge)
    return edge


def build_adjacency(data, include_archived=False):
    adj = defaultdict(list)
    active_ids = {
        nid for nid, n in data["nodes"].items()
        if include_archived or n.get("status", "active") == "active"
    }
    for e in data["edges"]:
        if e["src"] in active_ids and e["dst"] in active_ids:
            adj[e["src"]].append((e["dst"], e["rel"], "out", e.get("note", "")))
            adj[e["dst"]].append((e["src"], e["rel"], "in", e.get("note", "")))
    return adj, active_ids


def bm25_scores(data, active_ids, query_tokens, k1=1.5, b=0.75):
    """Compute Okapi BM25 scores over active nodes."""
    if not active_ids or not query_tokens:
        return {nid: 1.0 for nid in active_ids}
    docs = {}
    df = Counter()
    total_len = 0
    for nid in active_ids:
        n = data["nodes"][nid]
        # Repeat id/title/tags for higher field weight
        text = " ".join([
            nid, nid,
            n.get("title", ""), n.get("title", ""),
            n.get("summary", ""),
            n.get("source", ""),
            " ".join(n.get("tags", [])), " ".join(n.get("tags", [])),
            n.get("type", ""),
        ])
        toks = tokenize(text)
        docs[nid] = Counter(toks)
        total_len += len(toks)
        for t in set(toks):
            df[t] += 1

    N = len(active_ids)
    avgdl = (total_len / N) if N else 1.0
    scores = {}
    q_set = set(query_tokens)
    for nid, tf_map in docs.items():
        dl = sum(tf_map.values()) or 1
        s = 0.0
        for qt in q_set:
            tf = tf_map.get(qt, 0)
            if tf == 0:
                continue
            idf = math.log(1.0 + (N - df[qt] + 0.5) / (df[qt] + 0.5))
            denom = tf + k1 * (1.0 - b + b * dl / avgdl)
            s += idf * (tf * (k1 + 1.0)) / denom
        if s > 0:
            scores[nid] = s
    return scores


def personalized_pagerank(adj, active_ids, seed_weights, alpha=0.85, iterations=15):
    """Personalized PageRank seeded by BM25 hit scores (HippoRAG-style structural boost)."""
    if not active_ids:
        return {}
    total_seed = sum(seed_weights.values())
    if total_seed <= 0:
        return {nid: 0.0 for nid in active_ids}
    p = {nid: seed_weights.get(nid, 0.0) / total_seed for nid in active_ids}
    r = dict(p)
    for _ in range(iterations):
        nxt = {nid: (1.0 - alpha) * p[nid] for nid in active_ids}
        for nid in active_ids:
            neighbors = [nb for nb, _, _, _ in adj.get(nid, [])]
            if not neighbors:
                # Dangling node redistributes back to personalization vector
                for sid, sw in p.items():
                    if sw > 0:
                        nxt[sid] += alpha * r[nid] * sw
            else:
                share = alpha * r[nid] / len(neighbors)
                for nb in neighbors:
                    nxt[nb] += share
        r = nxt
    return r


def query_subgraph(data, query_text, hops=1, limit=10):
    q_tokens = tokenize(query_text)
    adj, active_ids = build_adjacency(data)
    bm25 = bm25_scores(data, active_ids, q_tokens)
    if not bm25:
        return {"query": query_text, "nodes": [], "edges": [], "sources": [], "stale_nodes": []}

    ppr = personalized_pagerank(adj, active_ids, bm25)
    combined = []
    for nid, b_score in bm25.items():
        n = data["nodes"][nid]
        score = b_score * (1.0 + 3.0 * ppr.get(nid, 0.0)) + 0.05 * min(n.get("weight", 1), 20)
        combined.append((score, nid))
    combined.sort(key=lambda x: (-x[0], x[1]))
    seed_ids = [nid for _, nid in combined[:limit]]

    visited = {nid: 0 for nid in seed_ids}
    q = deque((nid, 0) for nid in seed_ids)
    while q:
        cur, d = q.popleft()
        if d >= hops:
            continue
        for nxt, _, _, _ in adj.get(cur, []):
            if nxt not in visited:
                visited[nxt] = d + 1
                q.append((nxt, d + 1))

    result_nodes = []
    stale_nodes = []
    for nid, dist in sorted(visited.items(), key=lambda x: (x[1], -ppr.get(x[0], 0.0), x[0])):
        n = dict(data["nodes"][nid])
        n["hop"] = dist
        n["rank_score"] = round(ppr.get(nid, 0.0), 4)
        fresh = check_source_freshness(n)
        n["freshness"] = fresh
        if fresh in ("stale", "missing"):
            stale_nodes.append(nid)
        result_nodes.append(n)

    sub_set = set(visited.keys())
    result_edges = [
        e for e in data["edges"]
        if e["src"] in sub_set and e["dst"] in sub_set
    ]
    sources = sorted({n["source"] for n in result_nodes if n.get("source")})
    return {
        "query": query_text,
        "nodes": result_nodes,
        "edges": result_edges,
        "sources": sources,
        "stale_nodes": sorted(stale_nodes),
    }


def verify_graph(data, dup_threshold=0.55):
    """Audit graph for stale/missing source files, duplicates, and orphan nodes."""
    adj, active_ids = build_adjacency(data)
    stale, missing, orphans = [], [], []
    for nid in sorted(active_ids):
        n = data["nodes"][nid]
        fresh = check_source_freshness(n)
        if fresh == "stale":
            stale.append({"id": nid, "source": n.get("source", "")})
        elif fresh == "missing":
            missing.append({"id": nid, "source": n.get("source", "")})
        if len(adj.get(nid, [])) == 0:
            orphans.append(nid)

    dup_pairs = []
    id_list = sorted(active_ids)
    tok_cache = {nid: node_token_set(data["nodes"][nid]) for nid in id_list}
    for i in range(len(id_list)):
        a = id_list[i]
        ta = tok_cache[a]
        if not ta:
            continue
        for j in range(i + 1, len(id_list)):
            b = id_list[j]
            tb = tok_cache[b]
            if not tb:
                continue
            sim = len(ta & tb) / len(ta | tb)
            if sim >= dup_threshold:
                dup_pairs.append({"a": a, "b": b, "similarity": round(sim, 3)})

    return {
        "active_nodes": len(active_ids),
        "stale": stale,
        "missing": missing,
        "duplicates": dup_pairs,
        "orphans": orphans,
    }


def build_helicopter_view(data, overlap_threshold=0.25):
    """Build a compact <=25-line top-down snapshot to counter Lost-in-the-Middle & tunnel vision.

    Surfaces: top hubs/goals, semantically overlapping tasks to merge/align, active blockers/risks,
    and stale/missing source files.
    """
    adj, active_ids = build_adjacency(data)
    active_nodes = [data["nodes"][nid] for nid in active_ids]
    uniform = {nid: 1.0 for nid in active_ids}
    ppr = personalized_pagerank(adj, active_ids, uniform)

    def centrality(n):
        return ppr.get(n["id"], 0.0) * 100.0 + len(adj.get(n["id"], [])) * 2 + n.get("weight", 1)

    goals = sorted([n for n in active_nodes if n["type"] == "goal"], key=lambda n: (-centrality(n), n["id"]))[:5]
    top_hubs = sorted(active_nodes, key=lambda n: (-centrality(n), n["id"]))[:5]

    # Detect overlapping / mergeable tasks, decisions, and goals via Jaccard + shared tags + shared neighbors
    work_nodes = sorted(
        [n for n in active_nodes if n["type"] in ("task", "goal", "decision", "insight")],
        key=lambda n: n["id"],
    )
    tok_map = {n["id"]: node_token_set(n) for n in work_nodes}
    tag_map = {n["id"]: set(n.get("tags", [])) for n in work_nodes}
    nb_map = {n["id"]: {nb for nb, _, _, _ in adj.get(n["id"], [])} for n in work_nodes}
    overlaps = []
    for i in range(len(work_nodes)):
        a = work_nodes[i]["id"]
        for j in range(i + 1, len(work_nodes)):
            b = work_nodes[j]["id"]
            ta, tb = tok_map[a], tok_map[b]
            jac = (len(ta & tb) / len(ta | tb)) if (ta and tb) else 0.0
            shared_tags = sorted(tag_map[a] & tag_map[b])
            shared_nbs = sorted(nb_map[a] & nb_map[b])
            if jac >= overlap_threshold or len(shared_tags) >= 2 or (shared_tags and shared_nbs):
                reasons = []
                if shared_tags:
                    reasons.append("tags=" + ",".join(shared_tags[:3]))
                if shared_nbs:
                    reasons.append("shared_links=" + ",".join(shared_nbs[:2]))
                if jac >= overlap_threshold:
                    reasons.append(f"sim={jac:.2f}")
                overlaps.append({
                    "a": a,
                    "b": b,
                    "score": round(jac + 0.15 * len(shared_tags) + 0.1 * len(shared_nbs), 3),
                    "reason": "; ".join(reasons),
                })
    overlaps.sort(key=lambda x: (-x["score"], x["a"], x["b"]))

    # Blockers, contradictions, stakeholder interactions, ambiguous links, and active risks/constraints
    blockers = []
    interacted = []
    must_interact = []
    ambiguous_links = []
    for e in data["edges"]:
        if e["src"] in active_ids and e["dst"] in active_ids:
            note_s = f" ({e['note']})" if e.get("note") else ""
            if e["rel"] in ("blocks", "contradicts"):
                blockers.append(f"{e['src']} --{e['rel']}--> {e['dst']}{note_s}")
            elif e["rel"] == "interacted_with":
                interacted.append(f"{e['src']} <-> {e['dst']}{note_s}")
            elif e["rel"] == "must_interact_with":
                must_interact.append(f"{e['src']} -> {e['dst']}{note_s}")
            prov = e.get("provenance", "verified")
            conf = float(e.get("confidence", 1.0))
            if prov == "ambiguous" or conf < 0.6:
                ambiguous_links.append(f"{e['src']} --{e['rel']}--> {e['dst']} [{prov}, conf={conf:.2f}]{note_s}")
    risks = sorted([n for n in active_nodes if n["type"] in ("risk", "constraint")], key=lambda n: (-centrality(n), n["id"]))[:5]
    stale = [n["id"] for n in active_nodes if check_source_freshness(n) in ("stale", "missing")]

    return {
        "active_nodes": len(active_ids),
        "goals": [{"id": n["id"], "title": n["title"], "summary": n["summary"]} for n in goals],
        "top_hubs": [{"id": n["id"], "type": n["type"], "summary": n["summary"], "source": n.get("source", "")} for n in top_hubs],
        "overlapping_work": overlaps[:6],
        "must_interact": must_interact[:8],
        "interacted": interacted[:8],
        "blockers": blockers[:5],
        "ambiguous_links": ambiguous_links[:6],
        "risks": [{"id": n["id"], "type": n["type"], "summary": n["summary"]} for n in risks],
        "stale_nodes": sorted(stale),
    }


def render_helicopter_md(hv):
    lines = [
        f"# Helicopter View (Active: {hv['active_nodes']} nodes)",
        "",
    ]
    if hv["overlapping_work"]:
        lines.append("## Overlapping Tasks / Threads (Merge or Align)")
        for ov in hv["overlapping_work"]:
            lines.append(f"- `{ov['a']}` <-> `{ov['b']}` ({ov['reason']})")
    if hv.get("must_interact") or hv.get("interacted"):
        lines.append("## Stakeholders (Must Interact / Interacted)")
        for m in hv.get("must_interact", []):
            lines.append(f"- [MUST INTERACT] {m}")
        for it in hv.get("interacted", []):
            lines.append(f"- [INTERACTED] {it}")
    if hv["blockers"] or hv["risks"]:
        lines.append("## Active Blockers & Risks")
        for b in hv["blockers"]:
            lines.append(f"- [EDGE] {b}")
        for r in hv["risks"]:
            lines.append(f"- [{r['type']}] `{r['id']}`: {r['summary']}")
    if hv["goals"]:
        lines.append("## Active Goals")
        for g in hv["goals"]:
            lines.append(f"- `{g['id']}`: {g['title']} - {g['summary']}")
    if hv["top_hubs"]:
        lines.append("## Top Hubs (God Nodes)")
        for h in hv["top_hubs"]:
            src = f" ({h['source']})" if h.get("source") else ""
            lines.append(f"- [{h['type']}] `{h['id']}`: {h['summary']}{src}")
    if hv.get("ambiguous_links"):
        lines.append("## Ambiguous Links (Verify)")
        for al in hv["ambiguous_links"]:
            lines.append(f"- [AMBIGUOUS] {al}")
    if hv["stale_nodes"]:
        lines.append(f"## [STALE] Re-read before citing: `{', '.join(hv['stale_nodes'])}`")
    return "\n".join(lines)


def render_query_md(res):
    lines = [f"# 2nd Brain Query: `{res['query']}`", ""]
    if not res["nodes"]:
        lines.append("_No matching nodes found in graph._")
        return "\n".join(lines)
    if res.get("stale_nodes"):
        lines.append(f"> [!WARNING] Stale/missing source detected for: `{', '.join(res['stale_nodes'])}`. Re-read source and update node!")
        lines.append("")
    lines.append("## Matching & Connected Nodes (BM25 + PageRank)")
    for n in res["nodes"]:
        src = f" · `{n['source']}`" if n.get("source") else ""
        hop = "seed" if n["hop"] == 0 else f"hop-{n['hop']}"
        flag = ""
        if n.get("freshness") == "stale":
            flag = " **[STALE]**"
        elif n.get("freshness") == "missing":
            flag = " **[MISSING_SOURCE]**"
        lines.append(f"- **[{n['type']}] `{n['id']}`** ({hop}, ppr={n.get('rank_score', 0):.3f}){flag}: {n['title']} — {n['summary']}{src}")
    if res["edges"]:
        lines.append("")
        lines.append("## Relations")
        for e in res["edges"]:
            note = f" ({e['note']})" if e.get("note") else ""
            lines.append(f"- `{e['src']}` —*{e['rel']}*→ `{e['dst']}`{note}")
    if res["sources"]:
        lines.append("")
        lines.append("## Files to Open (Targeted Read)")
        for s in res["sources"]:
            lines.append(f"- `{s}`")
    return "\n".join(lines)


def render_map_md(data, include_mermaid=False, max_per_type=12):
    adj, active_ids = build_adjacency(data)
    active_nodes = [data["nodes"][nid] for nid in active_ids]
    active_edges = [e for e in data["edges"] if e["src"] in active_ids and e["dst"] in active_ids]
    uniform = {nid: 1.0 for nid in active_ids}
    ppr = personalized_pagerank(adj, active_ids, uniform)

    def centrality(n):
        return ppr.get(n["id"], 0.0) * 100.0 + len(adj.get(n["id"], [])) * 2 + n.get("weight", 1)

    hubs = sorted(active_nodes, key=lambda n: (-centrality(n), n["id"]))[:10]
    stale_count = sum(1 for n in active_nodes if check_source_freshness(n) in ("stale", "missing"))
    lines = [
        "# Agent 2nd Brain — Honeycomb Map",
        "",
        f"> Active nodes: **{len(active_nodes)}** · Active edges: **{len(active_edges)}** · "
        f"Archived: **{len(data['nodes']) - len(active_nodes)}** · Stale/Missing: **{stale_count}**",
        "",
        "## Top Hubs (Read First)",
    ]
    if not hubs:
        lines.append("_Graph is empty. Add nodes with `scripts/memory_graph.py add-node`._")
    else:
        for h in hubs:
            deg = len(adj.get(h["id"], []))
            src = f" · `{h['source']}`" if h.get("source") else ""
            fresh = check_source_freshness(h)
            flag = " **[STALE]**" if fresh == "stale" else (" **[MISSING]**" if fresh == "missing" else "")
            lines.append(f"- **`{h['id']}`** [{h['type']}] (deg={deg}, w={h.get('weight', 1)}){flag}: {h['summary']}{src}")

    by_type = defaultdict(list)
    for n in active_nodes:
        by_type[n["type"]].append(n)

    lines.append("")
    lines.append("## Clusters by Type")
    for ntype in sorted(by_type.keys()):
        group = sorted(by_type[ntype], key=lambda n: (-centrality(n), n["id"]))[:max_per_type]
        lines.append(f"### {ntype.title()} ({len(by_type[ntype])})")
        for n in group:
            src = f" → `{n['source']}`" if n.get("source") else ""
            lines.append(f"- `{n['id']}`: {n['title']} — {n['summary']}{src}")

    if active_edges:
        lines.append("")
        lines.append("## Key Links")
        for e in active_edges[:40]:
            prov = e.get("provenance", "verified")
            ptag = f" [{prov}]" if prov != "verified" else ""
            lines.append(f"- `{e['src']}` --{e['rel']}--> `{e['dst']}`{ptag}")

    ambig = [e for e in active_edges if e.get("provenance") == "ambiguous" or float(e.get("confidence", 1.0)) < 0.6]
    if ambig:
        lines.append("")
        lines.append("## Ambiguous Links (Verify)")
        for e in ambig[:15]:
            lines.append(f"- `{e['src']}` --{e['rel']}--> `{e['dst']}` ({e.get('provenance', 'ambiguous')}, conf={float(e.get('confidence', 1.0)):.2f})")

    if include_mermaid and hubs:
        hub_ids = {h["id"] for h in hubs}
        lines.extend(["", "## Honeycomb Visual (Top Hubs)", "```mermaid", "flowchart LR"])
        for h in hubs:
            safe_id = re.sub(r"[^a-zA-Z0-9_]", "_", h["id"])
            safe_title = h["title"].replace('"', "'")
            lines.append(f'  {safe_id}["{safe_title} ({h["type"]})"]')
        for e in active_edges:
            if e["src"] in hub_ids and e["dst"] in hub_ids:
                s_id = re.sub(r"[^a-zA-Z0-9_]", "_", e["src"])
                d_id = re.sub(r"[^a-zA-Z0-9_]", "_", e["dst"])
                lines.append(f"  {s_id} -->|{e['rel']}| {d_id}")
        lines.append("```")

    return "\n".join(lines) + "\n"


def prune_graph(data, older_than_days=90, min_degree=2, min_weight=3, today=None, apply=False):
    ref_date = date.fromisoformat(today_iso(today))
    cutoff = ref_date - timedelta(days=older_than_days)
    adj, active_ids = build_adjacency(data)
    candidates = []
    for nid in sorted(active_ids):
        n = data["nodes"][nid]
        try:
            upd = date.fromisoformat(n.get("updated_at", "1970-01-01"))
        except ValueError:
            upd = date(1970, 1, 1)
        deg = len(adj.get(nid, []))
        weight = int(n.get("weight", 1))
        if upd < cutoff and deg < min_degree and weight < min_weight:
            candidates.append(nid)
            if apply:
                n["status"] = "archived"
    return candidates


def cmd_add_node(a):
    data = load_graph(a.graph)
    tags = parse_tags(a.tags)
    nid = slugify(a.id or a.title)
    is_new = nid not in data["nodes"]
    similar = find_similar_nodes(data, a.title, a.summary, tags=tags, exclude_id=nid) if is_new else []
    node = upsert_node(
        data,
        node_id=a.id,
        ntype=a.type,
        title=a.title,
        summary=a.summary,
        source=a.source or "",
        tags=tags,
        weight=a.weight,
        today=a.today,
    )
    save_graph(a.graph, data)
    hash_info = f", sha256={node['source_sha256']}" if node.get("source_sha256") else ""
    print(f"Node saved: {node['id']} [{node['type']}] (w={node['weight']}{hash_info})")
    for sim, oid, otitle in similar[:3]:
        print(f"WARN: possible duplicate of '{oid}' ({otitle!r}, similarity={sim}) — consider merging/linking.")


def resolve_node_id(data, raw_query):
    """Resolve exact or unambiguous partial node ID.

    Returns (node_id, candidates):
      - exact or single partial match -> (nid, [])
      - multiple partial matches -> (None, sorted_candidates)  [exit code 3]
      - no match -> (None, [])                                 [exit code 4]
    """
    active = {nid for nid, n in data["nodes"].items() if n.get("status", "active") == "active"}
    slug = slugify(raw_query)
    if slug in active:
        return slug, []
    q_low = (raw_query or "").strip().lower()
    if q_low in active:
        return q_low, []
    matches = sorted(
        nid for nid in active
        if slug in nid or (q_low and q_low in data["nodes"][nid].get("title", "").lower())
    )
    if len(matches) == 1:
        return matches[0], []
    return None, matches


def affected_subgraph(data, node_id, max_hops=3):
    """Reverse impact analysis: find all downstream nodes impacted if `node_id` changes."""
    active_ids = {nid for nid, n in data["nodes"].items() if n.get("status", "active") == "active"}
    if node_id not in active_ids:
        return {"root": node_id, "affected": [], "edges": []}
    # If A depends_on B, changing B affects A. If B blocks/informs/supersedes/contradicts A, changing B affects A.
    impact_adj = defaultdict(list)
    for e in data["edges"]:
        s, d, r = e["src"], e["dst"], e["rel"]
        if s not in active_ids or d not in active_ids:
            continue
        if r in ("depends_on", "located_in"):
            impact_adj[d].append((s, e))
        elif r in ("blocks", "informs", "contradicts", "supersedes", "owns"):
            impact_adj[s].append((d, e))
        else:
            impact_adj[s].append((d, e))
            impact_adj[d].append((s, e))

    visited = {node_id: 0}
    used_edges = []
    q = deque([(node_id, 0)])
    while q:
        cur, dist = q.popleft()
        if dist >= max_hops:
            continue
        for nxt, edge in impact_adj.get(cur, []):
            used_edges.append(edge)
            if nxt not in visited:
                visited[nxt] = dist + 1
                q.append((nxt, dist + 1))

    affected = []
    for nid, hop in sorted(visited.items(), key=lambda x: (x[1], x[0])):
        if nid == node_id:
            continue
        n = data["nodes"][nid]
        affected.append({
            "id": nid,
            "type": n["type"],
            "title": n["title"],
            "summary": n["summary"],
            "hop": hop,
            "source": n.get("source", ""),
        })
    seen_e = set()
    uniq_edges = []
    for e in used_edges:
        k = (e["src"], e["dst"], e["rel"])
        if k not in seen_e:
            seen_e.add(k)
            uniq_edges.append(e)
    return {"root": node_id, "affected": affected, "edges": uniq_edges}


def shortest_path(data, src_id, dst_id):
    """Find shortest path between two active nodes using BFS."""
    adj, active_ids = build_adjacency(data)
    if src_id not in active_ids or dst_id not in active_ids:
        return None
    if src_id == dst_id:
        return {"nodes": [src_id], "steps": []}
    q = deque([(src_id, [src_id], [])])
    visited = {src_id}
    while q:
        cur, path_nodes, path_steps = q.popleft()
        for nb, rel, direction, note in adj.get(cur, []):
            if nb in visited:
                continue
            step = {"from": cur, "to": nb, "rel": rel, "direction": direction, "note": note}
            if nb == dst_id:
                return {"nodes": path_nodes + [nb], "steps": path_steps + [step]}
            visited.add(nb)
            q.append((nb, path_nodes + [nb], path_steps + [step]))
    return None


def ingest_path(data, target_path, today=None, max_files=200):
    """Zero-dependency stdlib ingest of Python (.py via ast) and Markdown (.md) files."""
    files = []
    if os.path.isfile(target_path):
        files = [target_path]
    elif os.path.isdir(target_path):
        skip_dirs = {".git", ".agent", "__pycache__", "node_modules", ".venv", "venv", "dist", "build"}
        for root, dirs, fnames in os.walk(target_path):
            dirs[:] = sorted(d for d in dirs if d not in skip_dirs and not d.startswith("."))
            for fn in sorted(fnames):
                if fn.endswith((".py", ".md")):
                    files.append(os.path.join(root, fn))
                    if len(files) >= max_files:
                        break
            if len(files) >= max_files:
                break
    else:
        raise SystemExit(f"Error: path not found: {target_path!r}")

    base_dir = target_path if os.path.isdir(target_path) else os.path.dirname(os.path.abspath(target_path))
    py_modules = {}
    md_paths = {}
    pending_edges = []
    added_nodes = 0

    for fp in files:
        rel = os.path.relpath(fp, base_dir).replace("\\", "/")
        nid = slugify("file-" + rel)
        try:
            with open(fp, encoding="utf-8", errors="ignore") as fh:
                content = fh.read()
        except OSError:
            continue

        if fp.endswith(".py"):
            mod_name = os.path.splitext(os.path.basename(fp))[0]
            py_modules[mod_name] = nid
            try:
                tree = ast.parse(content)
                raw_doc = ast.get_docstring(tree) or ""
                doc_lines = [ln.strip() for ln in raw_doc.splitlines() if ln.strip()][:2]
                doc = " ".join(doc_lines)
                defs = [
                    n.name for n in tree.body
                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not n.name.startswith("_")
                ]
                if doc and defs:
                    summary = f"{doc} | Exports: {', '.join(defs[:8])}"
                elif defs:
                    summary = f"Defines: {', '.join(defs[:8])}"
                else:
                    summary = doc or f"Python module {rel}"
                py_tags = ["code", "python"] + [d.lower() for d in defs[:40]]
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            pending_edges.append((nid, alias.name.split(".")[0], "depends_on", "import"))
                    elif isinstance(node, ast.ImportFrom) and node.module:
                        pending_edges.append((nid, node.module.split(".")[0], "depends_on", "from-import"))
            except SyntaxError:
                summary = f"Python file {rel}"
                py_tags = ["code", "python"]
            upsert_node(data, nid, "file", rel, summary[:220], source=fp, tags=py_tags, today=today)
            added_nodes += 1
        elif fp.endswith(".md"):
            md_paths[rel.lower()] = nid
            md_paths[os.path.basename(fp).lower()] = nid
            h1 = re.search(r"^#\s+(.+)$", content, re.M)
            h2s = re.findall(r"^##\s+(.+)$", content, re.M)[:4]
            title = h1.group(1).strip() if h1 else rel
            summary = f"Sections: {', '.join(h2s)}" if h2s else f"Markdown doc {rel}"
            for link in re.findall(r"\[[^\]]+\]\(([^)#]+)\)", content):
                if not link.startswith(("http://", "https://", "mailto:")):
                    pending_edges.append((nid, link.strip().lower(), "relates_to", "md-link"))
            upsert_node(data, nid, "file", title[:100], summary[:180], source=fp, tags=["doc", "markdown"], today=today)
            added_nodes += 1

    added_edges = 0
    for src_nid, target_ref, rel_type, note in pending_edges:
        dst_nid = py_modules.get(target_ref) or md_paths.get(target_ref) or md_paths.get(os.path.basename(target_ref))
        if dst_nid and dst_nid != src_nid:
            upsert_edge(data, src_nid, dst_nid, rel_type, note=note, provenance="verified", confidence=1.0, today=today)
            added_edges += 1
    return {"files_scanned": len(files), "nodes_upserted": added_nodes, "edges_upserted": added_edges}


def truncate_budget(text, max_chars):
    if not max_chars or len(text) <= max_chars:
        return text
    return text[: max(0, max_chars - 24)].rstrip() + "\n... [truncated budget]"


def cmd_link(a):
    data = load_graph(a.graph)
    edge = upsert_edge(
        data, a.src, a.dst, a.rel,
        note=a.note or "",
        provenance=a.provenance,
        confidence=a.confidence,
        today=a.today,
    )
    save_graph(a.graph, data)
    print(f"Edge saved: {edge['src']} --{edge['rel']}--> {edge['dst']} [{edge['provenance']}, conf={edge['confidence']}]")


def cmd_query(a):
    data = load_graph(a.graph)
    res = query_subgraph(data, a.q, hops=a.hops, limit=a.limit)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(truncate_budget(render_query_md(res), a.max_chars))


def cmd_map(a):
    data = load_graph(a.graph)
    md = render_map_md(data, include_mermaid=a.mermaid)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(md)
        print(f"Map written: {a.out}")
    else:
        print(md)


def cmd_helicopter(a):
    data = load_graph(a.graph)
    hv = build_helicopter_view(data, overlap_threshold=a.overlap_threshold)
    if a.json:
        print(json.dumps(hv, ensure_ascii=False, indent=2))
    else:
        print(truncate_budget(render_helicopter_md(hv), a.max_chars))


def cmd_affected(a):
    data = load_graph(a.graph)
    nid, cands = resolve_node_id(data, a.node)
    if not nid:
        if cands:
            print(f"AMBIGUOUS node '{a.node}'. Candidates: {', '.join(cands[:10])}")
            sys.exit(3)
        print(f"NOT_FOUND node '{a.node}'.")
        sys.exit(4)
    res = affected_subgraph(data, nid, max_hops=a.hops)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return
    lines = [f"# Affected by `{nid}` ({len(res['affected'])} downstream nodes)"]
    for n in res["affected"]:
        lines.append(f"- [hop-{n['hop']}] `{n['id']}` ({n['type']}): {n['title']} - {n['summary']}")
    print(truncate_budget("\n".join(lines), a.max_chars))


def cmd_path(a):
    data = load_graph(a.graph)
    s_id, s_cands = resolve_node_id(data, a.src)
    if not s_id:
        if s_cands:
            print(f"AMBIGUOUS src '{a.src}'. Candidates: {', '.join(s_cands[:10])}")
            sys.exit(3)
        print(f"NOT_FOUND src '{a.src}'.")
        sys.exit(4)
    d_id, d_cands = resolve_node_id(data, a.dst)
    if not d_id:
        if d_cands:
            print(f"AMBIGUOUS dst '{a.dst}'. Candidates: {', '.join(d_cands[:10])}")
            sys.exit(3)
        print(f"NOT_FOUND dst '{a.dst}'.")
        sys.exit(4)
    res = shortest_path(data, s_id, d_id)
    if res is None:
        print(f"NO_PATH between '{s_id}' and '{d_id}'.")
        sys.exit(4)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return
    print(f"Path ({len(res['steps'])} hops): " + " -> ".join(res["nodes"]))
    for st in res["steps"]:
        print(f"  {st['from']} --{st['rel']}({st['direction']})--> {st['to']}")


def build_ast_capsule(root_path, symbol_name, max_files=250):
    """Extract a compact structural AST capsule for a Python function/class:
    definition signature + exact lines + docstring + file imports + direct callers.
    Reduces output-token orientation chatter without reading whole files.
    """
    skip_dirs = {".git", ".agent", "__pycache__", "node_modules", ".venv", "venv", "dist", "build"}
    py_files = []
    if os.path.isfile(root_path) and root_path.endswith(".py"):
        py_files = [root_path]
        base_dir = os.path.dirname(os.path.abspath(root_path))
    elif os.path.isdir(root_path):
        base_dir = os.path.abspath(root_path)
        for cur, dirs, fnames in os.walk(base_dir):
            dirs[:] = sorted(d for d in dirs if d not in skip_dirs and not d.startswith("."))
            for fn in sorted(fnames):
                if fn.endswith(".py"):
                    py_files.append(os.path.join(cur, fn))
                    if len(py_files) >= max_files:
                        break
            if len(py_files) >= max_files:
                break
    else:
        raise SystemExit(f"Error: path not found: {root_path!r}")

    definitions = []
    callers = []
    target_re = re.compile(r"\b" + re.escape(symbol_name) + r"\s*\(")

    for fp in py_files:
        rel = os.path.relpath(fp, base_dir).replace("\\", "/")
        try:
            with open(fp, encoding="utf-8", errors="ignore") as fh:
                src = fh.read()
        except OSError:
            continue
        lines = src.splitlines()
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue

        file_imports = []
        for node in tree.body:
            if isinstance(node, ast.Import):
                file_imports.extend(a.name for a in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                file_imports.append(node.module)

        def_lines = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == symbol_name:
                start = node.lineno
                end = getattr(node, "end_lineno", start)
                sig = lines[start - 1].strip() if 0 <= start - 1 < len(lines) else f"def {symbol_name}(...)"
                doc = (ast.get_docstring(node) or "").splitlines()[0].strip() if ast.get_docstring(node) else ""
                definitions.append({
                    "file": rel,
                    "kind": "class" if isinstance(node, ast.ClassDef) else "function",
                    "lines": f"L{start}-L{end}",
                    "signature": sig,
                    "docstring": doc[:180],
                    "imports": sorted(set(file_imports))[:10],
                })
                def_lines.add(start)

        for idx, ln in enumerate(lines, 1):
            if idx in def_lines:
                continue
            if target_re.search(ln) and not ln.lstrip().startswith(("def ", "async def ", "class ", "#")):
                callers.append({"file": rel, "line": idx, "snippet": ln.strip()[:120]})

    return {
        "symbol": symbol_name,
        "definitions": definitions,
        "callers": callers[:15],
        "total_callers": len(callers),
    }


def render_capsule_md(cap):
    lines = [f"# AST Capsule: `{cap['symbol']}`"]
    if not cap["definitions"]:
        lines.append("_Symbol not found._")
        return "\n".join(lines)
    for d in cap["definitions"]:
        lines.append(f"- **Def ({d['kind']}):** `{d['file']}#{d['lines']}` -> `{d['signature']}`")
        if d["docstring"]:
            lines.append(f"  Doc: {d['docstring']}")
        if d["imports"]:
            lines.append(f"  Imports: `{', '.join(d['imports'])}`")
    if cap["callers"]:
        lines.append(f"## Direct Callers ({cap['total_callers']} total)")
        for c in cap["callers"]:
            lines.append(f"- `{c['file']}#L{c['line']}`: `{c['snippet']}`")
    return "\n".join(lines)


def dream_consolidate(data, dup_threshold=0.55, apply=False):
    """Offline memory consolidation ('Dreaming'):
    audits staleness/missing sources, flags duplicate nodes & ambiguous edges,
    refreshes unhashed local files when --apply is set, and returns a compact report.
    """
    ver = verify_graph(data, dup_threshold=dup_threshold)
    active_ids = {nid for nid, n in data["nodes"].items() if n.get("status", "active") == "active"}
    ambiguous_edges = [
        {"src": e["src"], "dst": e["dst"], "rel": e["rel"], "provenance": e.get("provenance", "verified"), "confidence": float(e.get("confidence", 1.0))}
        for e in data["edges"]
        if e["src"] in active_ids and e["dst"] in active_ids
        and (e.get("provenance") == "ambiguous" or float(e.get("confidence", 1.0)) < 0.6)
    ]
    rehashed = []
    if apply:
        for nid in sorted(active_ids):
            n = data["nodes"][nid]
            src = n.get("source", "")
            if src and not src.startswith(("http://", "https://")) and os.path.isfile(src) and not n.get("source_sha256"):
                n["source_sha256"] = file_sha256(src) or ""
                if n["source_sha256"]:
                    rehashed.append(nid)
    return {
        "active_nodes": ver["active_nodes"],
        "stale": ver["stale"],
        "missing": ver["missing"],
        "duplicates": ver["duplicates"],
        "orphans": ver["orphans"],
        "ambiguous_edges": ambiguous_edges,
        "rehashed_nodes": rehashed,
    }


def cmd_capsule(a):
    cap = build_ast_capsule(a.path, a.symbol, max_files=a.max_files)
    if not cap["definitions"]:
        print(f"NOT_FOUND symbol '{a.symbol}' in '{a.path}'.")
        sys.exit(4)
    if a.json:
        print(json.dumps(cap, ensure_ascii=False, indent=2))
    else:
        print(truncate_budget(render_capsule_md(cap), a.max_chars))


def cmd_dream(a):
    data = load_graph(a.graph)
    rep = dream_consolidate(data, dup_threshold=a.dup_threshold, apply=a.apply)
    if a.apply:
        save_graph(a.graph, data)
        if a.map_out:
            md = render_map_md(data)
            os.makedirs(os.path.dirname(os.path.abspath(a.map_out)), exist_ok=True)
            with open(a.map_out, "w", encoding="utf-8") as fh:
                fh.write(md)
            rep["map_written"] = a.map_out
    if a.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print(
            f"2nd Brain Dream: active={rep['active_nodes']}, stale={len(rep['stale'])}, "
            f"missing={len(rep['missing'])}, duplicates={len(rep['duplicates'])}, "
            f"ambiguous_edges={len(rep['ambiguous_edges'])}, rehashed={len(rep['rehashed_nodes'])}"
        )


def cmd_ingest(a):
    data = load_graph(a.graph)
    rep = ingest_path(data, a.path, today=a.today, max_files=a.max_files)
    save_graph(a.graph, data)
    print(json.dumps(rep, indent=2))


def cmd_verify(a):
    data = load_graph(a.graph)
    report = verify_graph(data, dup_threshold=a.dup_threshold)
    if a.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(
            f"2nd Brain Verify: active={report['active_nodes']}, "
            f"stale={len(report['stale'])}, missing={len(report['missing'])}, "
            f"duplicates={len(report['duplicates'])}, orphans={len(report['orphans'])}"
        )
        for s in report["stale"]:
            print(f"  [STALE] {s['id']} -> {s['source']}")
        for m in report["missing"]:
            print(f"  [MISSING] {m['id']} -> {m['source']}")
        for d in report["duplicates"]:
            print(f"  [DUP {d['similarity']}] {d['a']} <-> {d['b']}")
    if a.strict and (report["stale"] or report["missing"] or report["duplicates"]):
        sys.exit(1)


def cmd_prune(a):
    data = load_graph(a.graph)
    cands = prune_graph(
        data,
        older_than_days=a.older_than_days,
        min_degree=a.min_degree,
        min_weight=a.min_weight,
        today=a.today,
        apply=a.apply,
    )
    if a.apply:
        save_graph(a.graph, data)
        print(f"Archived {len(cands)} stale low-centrality nodes: {cands}")
    else:
        print(f"Dry-run: {len(cands)} stale nodes eligible for archive: {cands}")


def cmd_stats(a):
    data = load_graph(a.graph)
    adj, active_ids = build_adjacency(data)
    active = len(active_ids)
    archived = len(data["nodes"]) - active
    orphans = sum(1 for nid in active_ids if len(adj.get(nid, [])) == 0)
    active_edges = sum(1 for e in data["edges"] if e["src"] in active_ids and e["dst"] in active_ids)
    stale = sum(1 for nid in active_ids if check_source_freshness(data["nodes"][nid]) == "stale")
    print(json.dumps({
        "active_nodes": active,
        "archived_nodes": archived,
        "active_edges": active_edges,
        "orphan_nodes": orphans,
        "stale_nodes": stale,
    }, indent=2))


def main(argv=None):
    p = argparse.ArgumentParser(description="Agent 2nd Brain (v2) — Honeycomb Knowledge Graph")
    p.add_argument("--graph", default=DEFAULT_GRAPH, help="Path to graph.json")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_add = sub.add_parser("add-node", help="Create or update a knowledge node (auto-hashes local source file)")
    p_add.add_argument("--id", default="", help="Optional node slug (defaults to slugified title)")
    p_add.add_argument("--type", required=True, choices=sorted(NODE_TYPES))
    p_add.add_argument("--title", required=True)
    p_add.add_argument("--summary", required=True, help="Dense 1-line executive takeaway")
    p_add.add_argument("--source", default="", help="Source file path or URL")
    p_add.add_argument("--tags", default="", help="Comma-separated tags")
    p_add.add_argument("--weight", type=int, default=1)
    p_add.add_argument("--today", default=None)
    p_add.set_defaults(fn=cmd_add_node)

    p_link = sub.add_parser("link", help="Create or update a directed relation between two nodes")
    p_link.add_argument("--src", required=True)
    p_link.add_argument("--dst", required=True)
    p_link.add_argument("--rel", required=True, choices=sorted(RELATIONS))
    p_link.add_argument("--note", default="")
    p_link.add_argument("--provenance", default="verified", choices=sorted(PROVENANCE_LEVELS))
    p_link.add_argument("--confidence", type=float, default=1.0)
    p_link.add_argument("--today", default=None)
    p_link.set_defaults(fn=cmd_link)

    p_q = sub.add_parser("query", help="Retrieve compact N-hop subgraph via BM25 + Personalized PageRank")
    p_q.add_argument("--q", required=True, help="Search keywords")
    p_q.add_argument("--hops", type=int, default=1)
    p_q.add_argument("--limit", type=int, default=10)
    p_q.add_argument("--max-chars", type=int, default=0, help="Optional character budget cap")
    p_q.add_argument("--json", action="store_true")
    p_q.set_defaults(fn=cmd_query)

    p_map = sub.add_parser("map", help="Generate compact Honeycomb MAP.md index")
    p_map.add_argument("--out", default=DEFAULT_MAP, help="Output path (pass '' for stdout)")
    p_map.add_argument("--mermaid", action="store_true")
    p_map.set_defaults(fn=cmd_map)

    p_hv = sub.add_parser("helicopter", help="Print <=25-line top-down Helicopter View (overlapping tasks, blockers, hubs, stale nodes)")
    p_hv.add_argument("--overlap-threshold", type=float, default=0.25)
    p_hv.add_argument("--max-chars", type=int, default=0, help="Optional character budget cap")
    p_hv.add_argument("--json", action="store_true")
    p_hv.set_defaults(fn=cmd_helicopter)

    p_aff = sub.add_parser("affected", help="Reverse impact analysis: downstream nodes impacted if target node changes (exit 3=ambiguous, 4=not found)")
    p_aff.add_argument("--node", required=True)
    p_aff.add_argument("--hops", type=int, default=3)
    p_aff.add_argument("--max-chars", type=int, default=0)
    p_aff.add_argument("--json", action="store_true")
    p_aff.set_defaults(fn=cmd_affected)

    p_path = sub.add_parser("path", help="Shortest path between two nodes (exit 3=ambiguous, 4=not found)")
    p_path.add_argument("--src", required=True)
    p_path.add_argument("--dst", required=True)
    p_path.add_argument("--json", action="store_true")
    p_path.set_defaults(fn=cmd_path)

    p_ing = sub.add_parser("ingest", help="Zero-dependency stdlib ingest of Python (.py AST) and Markdown (.md) files")
    p_ing.add_argument("--path", required=True, help="File or directory to ingest")
    p_ing.add_argument("--max-files", type=int, default=200)
    p_ing.add_argument("--today", default=None)
    p_ing.set_defaults(fn=cmd_ingest)

    p_cap = sub.add_parser("capsule", help="Extract compact AST context capsule (signature, lines, imports, callers) for a Python symbol")
    p_cap.add_argument("--symbol", required=True, help="Function or class name")
    p_cap.add_argument("--path", default=".", help="File or directory to scan")
    p_cap.add_argument("--max-files", type=int, default=250)
    p_cap.add_argument("--max-chars", type=int, default=1800)
    p_cap.add_argument("--json", action="store_true")
    p_cap.set_defaults(fn=cmd_capsule)

    p_drm = sub.add_parser("dream", help="Offline 2nd Brain consolidation: audit stale/duplicates/ambiguous edges, rehash & rebuild MAP.md")
    p_drm.add_argument("--dup-threshold", type=float, default=0.55)
    p_drm.add_argument("--map-out", default=DEFAULT_MAP)
    p_drm.add_argument("--apply", action="store_true")
    p_drm.add_argument("--json", action="store_true")
    p_drm.set_defaults(fn=cmd_dream)

    p_ver = sub.add_parser("verify", help="Audit graph for stale/missing source files, duplicates, and orphans")
    p_ver.add_argument("--dup-threshold", type=float, default=0.55)
    p_ver.add_argument("--strict", action="store_true", help="Exit non-zero if stale, missing, or duplicate nodes exist")
    p_ver.add_argument("--json", action="store_true")
    p_ver.set_defaults(fn=cmd_verify)

    p_prune = sub.add_parser("prune", help="Archive stale low-centrality nodes (dry-run by default)")
    p_prune.add_argument("--older-than-days", type=int, default=90)
    p_prune.add_argument("--min-degree", type=int, default=2)
    p_prune.add_argument("--min-weight", type=int, default=3)
    p_prune.add_argument("--today", default=None)
    p_prune.add_argument("--apply", action="store_true")
    p_prune.set_defaults(fn=cmd_prune)

    p_stats = sub.add_parser("stats", help="Print graph health statistics")
    p_stats.set_defaults(fn=cmd_stats)

    args = p.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
