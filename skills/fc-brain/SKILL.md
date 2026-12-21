---
name: fc-brain
description: >-
  Zero-dependency Agent 2nd Brain knowledge graph (BM25 + Personalized PageRank, SHA-256 staleness detection, God Nodes, reverse impact analysis, shortest path, edge provenance, and Python AST / Markdown ingest).
---

# Founder Copilot: Agent 2nd Brain (`fc-brain`)

Thin entry skill into `founder-copilot`. Query `.agent/BRAIN/graph.json` before scanning >3 files to save tokens and prevent Lost-in-the-Middle drift.

## Commands (`scripts/memory_graph.py`)
- **Top-down snapshot (overlaps, blockers, God Nodes, ambiguous links, stale files):**
  `python3 ../../scripts/memory_graph.py helicopter --max-chars 1800`
- **Targeted subgraph retrieval (BM25 + Personalized PageRank):**
  `python3 ../../scripts/memory_graph.py query --q "<keywords>" --hops 2 --max-chars 2000`
- **Reverse impact analysis (what breaks if a decision/file changes; exit 3=ambiguous, 4=not found):**
  `python3 ../../scripts/memory_graph.py affected --node <id> --hops 3`
- **Shortest path between two nodes:**
  `python3 ../../scripts/memory_graph.py path --src <id1> --dst <id2>`
- **Zero-dep repo ingest (Python `ast` + Markdown headings/links):**
  `python3 ../../scripts/memory_graph.py ingest --path .`
- **Record node / link with provenance (`verified`, `inferred`, `ambiguous`) & verify freshness:**
  `python3 ../../scripts/memory_graph.py add-node ...` / `link ... --provenance verified --confidence 1.0` / `verify --strict`
