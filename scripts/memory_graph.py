#!/usr/bin/env python3
"""Agent 2nd Brain: Honeycomb Knowledge Graph for token-efficient persistent memory.

Maintains a lightweight, stdlib-only knowledge graph of project entities, decisions,
files, risks, constraints, and insights so an agent can query a compact subgraph
instead of re-reading entire repositories on every prompt.

Default storage:
  Graph: .agent/BRAIN/graph.json
  Map:   .agent/BRAIN/MAP.md

Commands:
  memory_graph.py add-node --id pricing-v2 --type decision --title "Tiered Pricing" \
                           --summary "3 tiers; enterprise requires custom SLA" \
                           --source docs/pricing.md --tags "pricing,revenue"
  memory_graph.py link     --src pricing-v2 --dst enterprise-sla --rel depends_on
  memory_graph.py query    --q "pricing sla" [--hops 2] [--limit 10] [--json]
  memory_graph.py map      [--out .agent/BRAIN/MAP.md] [--mermaid]
  memory_graph.py prune    [--older-than-days 90] [--today YYYY-MM-DD] [--apply]
  memory_graph.py stats
"""
import argparse
import json
import os
import re
import sys
from collections import defaultdict, deque
from datetime import date, timedelta

DEFAULT_GRAPH = os.path.join(".agent", "BRAIN", "graph.json")
DEFAULT_MAP = os.path.join(".agent", "BRAIN", "MAP.md")

NODE_TYPES = {
    "goal", "decision", "file", "concept", "entity",
    "risk", "constraint", "insight", "task",
}
RELATIONS = {
    "depends_on", "blocks", "owns", "relates_to",
    "contradicts", "supersedes", "located_in", "informs",
}


def slugify(text):
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:64] or "node"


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
        return {"version": 1, "nodes": {}, "edges": []}
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    data.setdefault("version", 1)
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


def upsert_node(data, node_id, ntype, title, summary, source="", tags=None, weight=1, today=None):
    if ntype not in NODE_TYPES:
        raise SystemExit(f"Error: --type must be one of {sorted(NODE_TYPES)}, got: {ntype!r}")
    now = today_iso(today)
    nid = slugify(node_id or title)
    nodes = data["nodes"]
    existing = nodes.get(nid)
    merged_tags = list(tags or [])
    if existing:
        for t in existing.get("tags", []):
            if t not in merged_tags:
                merged_tags.append(t)
        node = {
            "id": nid,
            "type": ntype,
            "title": title or existing["title"],
            "summary": summary or existing["summary"],
            "source": source if source else existing.get("source", ""),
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
            "source": source or "",
            "tags": sorted(set(merged_tags)),
            "weight": max(1, int(weight)),
            "status": "active",
            "created_at": now,
            "updated_at": now,
        }
    nodes[nid] = node
    return node


def upsert_edge(data, src, dst, rel, note="", today=None):
    if rel not in RELATIONS:
        raise SystemExit(f"Error: --rel must be one of {sorted(RELATIONS)}, got: {rel!r}")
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
            e["updated_at"] = now
            return e
    edge = {"src": src_id, "dst": dst_id, "rel": rel, "note": note or "", "updated_at": now}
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


def query_subgraph(data, query_text, hops=1, limit=10):
    tokens = [t for t in re.findall(r"[a-z0-9а-яё_-]+", query_text.lower()) if len(t) >= 2]
    adj, active_ids = build_adjacency(data)
    scored = []
    for nid in active_ids:
        n = data["nodes"][nid]
        haystack = " ".join([
            nid,
            n.get("title", ""),
            n.get("summary", ""),
            n.get("source", ""),
            " ".join(n.get("tags", [])),
            n.get("type", ""),
        ]).lower()
        hits = sum(1 for t in tokens if t in haystack)
        if not tokens:
            hits = 1
        if hits > 0:
            degree = len(adj.get(nid, []))
            score = hits * 10 + min(n.get("weight", 1), 20) + degree
            scored.append((score, nid))

    scored.sort(key=lambda x: (-x[0], x[1]))
    seed_ids = [nid for _, nid in scored[:limit]]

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
    for nid, dist in sorted(visited.items(), key=lambda x: (x[1], -data["nodes"][x[0]].get("weight", 1), x[0])):
        n = dict(data["nodes"][nid])
        n["hop"] = dist
        result_nodes.append(n)

    sub_set = set(visited.keys())
    result_edges = [
        e for e in data["edges"]
        if e["src"] in sub_set and e["dst"] in sub_set
    ]
    sources = sorted({n["source"] for n in result_nodes if n.get("source")})
    return {"query": query_text, "nodes": result_nodes, "edges": result_edges, "sources": sources}


def render_query_md(res):
    lines = [f"# 2nd Brain Query: `{res['query']}`", ""]
    if not res["nodes"]:
        lines.append("_No matching nodes found in graph._")
        return "\n".join(lines)
    lines.append("## Matching & Connected Nodes")
    for n in res["nodes"]:
        src = f" · `{n['source']}`" if n.get("source") else ""
        hop = "seed" if n["hop"] == 0 else f"hop-{n['hop']}"
        lines.append(f"- **[{n['type']}] `{n['id']}`** ({hop}, w={n.get('weight', 1)}): {n['title']} — {n['summary']}{src}")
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

    def centrality(n):
        return len(adj.get(n["id"], [])) * 3 + n.get("weight", 1)

    hubs = sorted(active_nodes, key=lambda n: (-centrality(n), n["id"]))[:10]
    lines = [
        "# Agent 2nd Brain — Honeycomb Map",
        "",
        f"> Active nodes: **{len(active_nodes)}** · Active edges: **{len(active_edges)}** · "
        f"Archived: **{len(data['nodes']) - len(active_nodes)}**",
        "",
        "## Top Hubs (Read First)",
    ]
    if not hubs:
        lines.append("_Graph is empty. Add nodes with `scripts/memory_graph.py add-node`._")
    else:
        for h in hubs:
            deg = len(adj.get(h["id"], []))
            src = f" · `{h['source']}`" if h.get("source") else ""
            lines.append(f"- **`{h['id']}`** [{h['type']}] (deg={deg}, w={h.get('weight', 1)}): {h['summary']}{src}")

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
            lines.append(f"- `{e['src']}` --{e['rel']}--> `{e['dst']}`")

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
    node = upsert_node(
        data,
        node_id=a.id,
        ntype=a.type,
        title=a.title,
        summary=a.summary,
        source=a.source or "",
        tags=parse_tags(a.tags),
        weight=a.weight,
        today=a.today,
    )
    save_graph(a.graph, data)
    print(f"Node saved: {node['id']} [{node['type']}] (w={node['weight']})")


def cmd_link(a):
    data = load_graph(a.graph)
    edge = upsert_edge(data, a.src, a.dst, a.rel, note=a.note or "", today=a.today)
    save_graph(a.graph, data)
    print(f"Edge saved: {edge['src']} --{edge['rel']}--> {edge['dst']}")


def cmd_query(a):
    data = load_graph(a.graph)
    res = query_subgraph(data, a.q, hops=a.hops, limit=a.limit)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(render_query_md(res))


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
    print(json.dumps({
        "active_nodes": active,
        "archived_nodes": archived,
        "active_edges": active_edges,
        "orphan_nodes": orphans,
    }, indent=2))


def main(argv=None):
    p = argparse.ArgumentParser(description="Agent 2nd Brain — Honeycomb Knowledge Graph")
    p.add_argument("--graph", default=DEFAULT_GRAPH, help="Path to graph.json")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_add = sub.add_parser("add-node", help="Create or update a knowledge node")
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
    p_link.add_argument("--today", default=None)
    p_link.set_defaults(fn=cmd_link)

    p_q = sub.add_parser("query", help="Retrieve compact N-hop subgraph for a topic")
    p_q.add_argument("--q", required=True, help="Search keywords")
    p_q.add_argument("--hops", type=int, default=1)
    p_q.add_argument("--limit", type=int, default=10)
    p_q.add_argument("--json", action="store_true")
    p_q.set_defaults(fn=cmd_query)

    p_map = sub.add_parser("map", help="Generate compact Honeycomb MAP.md index")
    p_map.add_argument("--out", default=DEFAULT_MAP, help="Output path (pass '' for stdout)")
    p_map.add_argument("--mermaid", action="store_true")
    p_map.set_defaults(fn=cmd_map)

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
