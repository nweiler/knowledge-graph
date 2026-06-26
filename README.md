# knowledge-graph

Graph-structured knowledge store. Markdown nodes that agents (and humans) query before acting. Hard-won knowledge only: topology, decisions, and gotchas.

**Not a wiki.** No flow content, no bulk inventory, no duplicating what docs or repos already own.

## Querying

```bash
# Find nodes on a topic
grep -h "^summary:" nodes/*.md | grep -i "nginx"

# Read a node
cat nodes/load-balancing.md

# What links to a node (backlinks)
/usr/bin/grep -rl "load-balancing" nodes/

# All nodes of a type
/usr/bin/grep -l "^type: gotcha" nodes/*.md
```

Full query patterns in [CLAUDE.md](CLAUDE.md). Schema and vocabulary in [SCHEMA.md](SCHEMA.md).

> The topology diagram and node inventory below are **generated** from node
> frontmatter by [`bin/gen-readme.py`](bin/gen-readme.py) — do not hand-edit
> between the markers. A pre-commit hook regenerates them; see CLAUDE.md.

<!-- BEGIN GENERATED: bin/gen-readme.py -->

## Topology (0 nodes: )

Infrastructure map: systems and services joined by structural edges (part_of/runs_on/depends_on/talks_to). Gotchas, concepts and decisions are omitted here for legibility — find them in the inventory below.

```mermaid
flowchart LR


```

## Node inventory



<!-- END GENERATED -->

