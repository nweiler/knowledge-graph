#!/usr/bin/env python3
"""Regenerate the README's node inventory + Mermaid topology from node frontmatter.

The node frontmatter is the single source of truth; this script renders a *view*
of it into the README between the GENERATED markers. Hand-written prose outside
those markers is preserved. Run it from anywhere in the repo; it locates the repo
root via its own path.

Usage:
  bin/gen-readme.py          # rewrite README.md in place
  bin/gen-readme.py --check  # exit 1 if README.md is out of date (for CI/hooks)
"""
import os
import re
import sys
import glob

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
README = os.path.join(REPO, "README.md")
BEGIN = "<!-- BEGIN GENERATED: bin/gen-readme.py -->"
END = "<!-- END GENERATED -->"

# Display order + heading per node type. 'host' included for forward-compat.
TYPE_SECTIONS = [
    ("system", "Systems"),
    ("service", "Services"),
    ("host", "Hosts"),
    ("concept", "Concepts"),
    ("decision", "Decisions"),
    ("gotcha", "Gotchas"),
]
# The topology diagram is infra-only: these node types, joined by these edges.
# Everything else (gotcha/concept/decision, `about` edges) lives in the table.
DIAGRAM_TYPES = ["system", "service", "host"]
STRUCTURAL = ["part_of", "runs_on", "depends_on", "talks_to"]


def parse_frontmatter(block):
    """Tolerant line-based parser. Node frontmatter is intentionally simple
    (scalar `key: value`, plus an `edges:` map of inline flow lists), and
    summaries contain unescaped colons that strict YAML rejects — grep never
    cared, so neither do we. Returns {scalars..., 'edges': {etype: [targets]}}."""
    fm = {"edges": {}}
    in_edges = False
    for line in block.splitlines():
        if not line.strip():
            continue
        indented = line[0] in " \t"
        key, _, val = line.strip().partition(":")
        val = val.strip()
        if not indented:
            in_edges = (key == "edges")
            if not in_edges:
                fm[key] = val
        elif in_edges and key:
            # inline flow list: [a, b]  (or a bare scalar)
            inner = val.strip()
            if inner.startswith("[") and inner.endswith("]"):
                inner = inner[1:-1]
            targets = [t.strip() for t in inner.split(",") if t.strip()]
            fm["edges"][key] = targets
    return fm


def load_nodes():
    nodes = []
    for path in sorted(glob.glob(os.path.join(REPO, "nodes", "*.md"))):
        text = open(path, encoding="utf-8").read()
        m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
        if not m:
            print(f"WARN: no frontmatter in {path}", file=sys.stderr)
            continue
        fm = parse_frontmatter(m.group(1))
        fm["_file"] = os.path.basename(path)
        nodes.append(fm)
    return nodes


def mermaid_id(node_id):
    return re.sub(r"[^0-9A-Za-z_]", "_", node_id)


def render_inventory(nodes):
    by_id = {n["id"]: n for n in nodes if "id" in n}
    out = []
    for type_key, heading in TYPE_SECTIONS:
        rows = [n for n in nodes if n.get("type") == type_key]
        if not rows:
            continue
        out.append(f"### {heading}")
        out.append("| Node | Summary |")
        out.append("|------|---------|")
        for n in sorted(rows, key=lambda x: x["id"]):
            summary = (n.get("summary") or "").replace("|", "\\|").strip()
            dep = " *(deprecated)*" if n.get("status") == "deprecated" else ""
            out.append(f"| [{n['id']}](nodes/{n['_file']}){dep} | {summary} |")
        out.append("")
    # Flag any type not covered by a section so the schema/script stay in sync.
    known = {t for t, _ in TYPE_SECTIONS}
    unknown = sorted({n.get("type") for n in nodes} - known - {None})
    if unknown:
        out.append(f"<!-- WARN: untyped/unsectioned nodes of type: {', '.join(unknown)} -->")
        out.append("")
    return "\n".join(out).rstrip()


def render_mermaid(nodes):
    """Infrastructure topology only: the diagram shows DIAGRAM_TYPES nodes joined
    by STRUCTURAL edges. Gotchas/concepts/decisions and their `about` edges are
    deliberately omitted — they're annotation-dense and dominate the layout while
    carrying the least topological signal. They stay in the inventory table and
    are fully grep-able. Dangling edges (any type) still surface as comments so
    the lint value survives the simplification."""
    all_ids = {n["id"] for n in nodes if "id" in n}
    diagram = [n for n in nodes if n.get("type") in DIAGRAM_TYPES and "id" in n]
    diagram_ids = {n["id"] for n in diagram}
    lines = ["```mermaid", "flowchart LR"]
    for n in sorted(diagram, key=lambda x: x["id"]):
        lines.append(f'  {mermaid_id(n["id"])}["{n["id"]}"]')
    lines.append("")
    for n in sorted(nodes, key=lambda x: x.get("id", "")):
        nid = n.get("id")
        edges = n.get("edges") or {}
        if not nid or not isinstance(edges, dict):
            continue
        # Lint across the whole graph, independent of what the diagram draws.
        for etype, targets in edges.items():
            for t in targets:
                if t not in all_ids:
                    lines.append(f"  %% dangling edge: {nid} {etype} {t}")
        # Draw only structural edges between two nodes that are both in the diagram.
        if nid not in diagram_ids:
            continue
        for etype in STRUCTURAL:
            for t in edges.get(etype, []):
                if t in diagram_ids:
                    lines.append(f"  {mermaid_id(nid)} -->|{etype}| {mermaid_id(t)}")
    lines.append("")
    # Color by type (only the types actually drawn).
    palette = {
        "system": "fill:#dbeafe,stroke:#1e40af",
        "service": "fill:#dcfce7,stroke:#166534",
        "host": "fill:#fef3c7,stroke:#92400e",
    }
    for type_key in DIAGRAM_TYPES:
        members = [mermaid_id(n["id"]) for n in diagram if n.get("type") == type_key]
        if members:
            lines.append(f"  classDef {type_key} {palette[type_key]};")
            lines.append(f"  class {','.join(members)} {type_key};")
    lines.append("```")
    return "\n".join(lines)


def build_block(nodes):
    counts = {}
    for n in nodes:
        counts[n.get("type", "?")] = counts.get(n.get("type", "?"), 0) + 1
    tally = ", ".join(f"{counts[t]} {t}" for t in sorted(counts))
    parts = [
        BEGIN,
        "",
        f"## Topology ({len(nodes)} nodes: {tally})",
        "",
        "Infrastructure map: systems and services joined by structural edges "
        "(part_of/runs_on/depends_on/talks_to). Gotchas, concepts and decisions "
        "are omitted here for legibility — find them in the inventory below.",
        "",
        render_mermaid(nodes),
        "",
        "## Node inventory",
        "",
        render_inventory(nodes),
        "",
        END,
    ]
    return "\n".join(parts)


def main():
    nodes = load_nodes()
    block = build_block(nodes)
    text = open(README, encoding="utf-8").read()
    if BEGIN in text and END in text:
        new = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END), block, text, flags=re.DOTALL)
    else:
        new = text.rstrip() + "\n\n" + block + "\n"
    if "--check" in sys.argv:
        sys.exit(0 if new == text else 1)
    if new != text:
        open(README, "w", encoding="utf-8").write(new)
        print(f"README.md regenerated ({len(nodes)} nodes).")
    else:
        print("README.md already up to date.")


if __name__ == "__main__":
    main()
