---
name: knowledge-graph
description: Use when you need to query, capture, or maintain the knowledge graph — troubleshooting a tool/system, checking for a known gotcha, tracing what depends on a service, or finding the "why" behind a past decision. Also covers proactive reads (check KG before answering domain questions) and autonomous capture (write earned knowledge to the graph). Routes queries to the right grep strategy. Triggers on "check the knowledge graph", "what do we know about X", "is there a node on X", "what breaks if X dies", or /knowledge-graph.
allowed-tools: Read, Write, Edit, Bash
---

# knowledge-graph

Query, capture, and maintain the knowledge graph by **routing the question to the strategy that fits it**, not by reflexively grepping the keyword. grep is the query engine; the skill is choosing *which* grep.

**Configuration:** Set `KG` to the absolute path of your knowledge graph clone before running any commands:

```bash
KG=/path/to/your/knowledge-graph   # <-- set this to your actual clone path
```

This skill covers three paths:
1. **Explicit recall** — user asks for KG info directly (main body below)
2. **Proactive read** — check KG before answering domain questions unprompted
3. **Capture** — write earned knowledge to the graph autonomously

## Proactive read — no invocation needed

When the user asks about a tool, system, or error **without explicitly requesting a KG query**, check the graph before answering from memory:

```bash
/usr/bin/grep -h "^summary:" "$KG"/nodes/*.md | /usr/bin/grep -i "<topic>"
```

If a node hits, anchor your answer to it and cite `nodes/foo.md`. If nothing hits, answer from context and flag it as a capture candidate if the answer was non-obvious.

## Environment (read first — these bite)

- **Use `/usr/bin/grep` directly.** Some CLI proxy hooks intercept piped grep output and mangle counts/help text. The raw binary avoids it.
- Frontmatter edge lists wrap across lines. When a one-line `edges:` grep misses, fall back to `grep -A6 "^edges:"`.
- Backlinks are computed, never stored. A backlink grep returns the node itself — filter it out of results.

## Route the question (pick ONE primary strategy, then widen if dry)

Classify the question, then run the matching command.

| Question shape | Strategy | Command |
|----------------|----------|---------|
| "What do we know about X?" / open topic | **summary scan** (cheapest, start here) | `/usr/bin/grep -h "^summary:" "$KG"/nodes/*.md \| /usr/bin/grep -i "X"` |
| "Is there a node on X?" / locate the file | **id+body locate** | `/usr/bin/grep -ril "X" "$KG"/nodes/ -l` |
| "What is node N?" | **read it** | Read `"$KG"/nodes/N.md` (frontmatter = its outgoing edges) |
| "What references / links to N?" | **backlinks** (filter out N.md) | `/usr/bin/grep -rl "N" "$KG"/nodes/` |
| "What breaks if N dies?" / blast radius | **dependency recurse** | `/usr/bin/grep -l "depends_on:.*N\|runs_on:.*N" "$KG"/nodes/*.md` then recurse on each hit |
| "Known issues / gotchas for entity N?" | **about-edge** | `/usr/bin/grep -l "about:.*N" "$KG"/nodes/*.md` |
| "All the X-type nodes" (gotcha, service…) | **type filter** | `/usr/bin/grep -l "^type: X" "$KG"/nodes/*.md` |

**Default opening move for a fuzzy question:** summary scan first (it's the curated one-liner per node), then `id+body locate` if the summary scan is dry. Only escalate to edge/dependency traversal once you've found the anchor node(s).

## After locating: read, then traverse

1. Read the matching node(s). Frontmatter `edges:` are its outgoing links — follow the ones relevant to the question.
2. For "why" / decision questions, the answer is usually in the node body, not the summary — read the whole node.
3. For blast-radius / dependency questions, **recurse**: each dependent node may have its own dependents. Don't stop at depth 1.

## When grep comes up dry (the semantic-miss guard)

Keyword grep misses nodes worded differently than the question ("504 timeout" vs "nginx non-streaming hang"). Before concluding "nothing in the graph", escalate in order — cheapest first:

1. **Re-grep with synonyms / the underlying symptom**, not the user's phrasing. Think how the *author* would have summarized it.
2. **Broaden to a full-text body grep** (`-ri` without `-l`) on the core noun.
3. **Scan the README topology** (`"$KG"/README.md`, generated from node frontmatter) for a related node you can pivot from.
4. **Semantic fallback (Tier 0).** If 1–3 are still dry, dispatch the semantic retriever below. This is the only step that catches pure vocabulary mismatch — but it costs a model call, so it fires ONLY here, after keyword search has genuinely failed. Normal lookups never reach it.

If still nothing after the semantic fallback, say so plainly — "no node covers this" — and note it's a capture candidate (the write protocol in the KG's own CLAUDE.md applies). Don't fabricate a recall.

### Tier 0 semantic retriever (LLM over summaries)

At this corpus size an LLM reading the curated `summary:` lines is a better semantic retriever than any embedding index — semantic, zero-index, zero-staleness, no new infra. Operationalize it as a **haiku subagent** so the full summary dump and the matching stay off this (possibly Opus) session and out of the main context — you get back only a short candidate list.

Dispatch a subagent with `model: haiku` (cheap; this is one-liner matching, not hard reasoning), prompted roughly:

> You are a semantic retriever over a markdown knowledge graph. Run:
> `/usr/bin/grep -H "^summary:" <KG_PATH>/nodes/*.md`
> Each line is `nodes/<id>.md:summary: <text>` — the filename is the node id.
> The user is looking for: **"<the original question>"**.
> Return the 3–7 nodes whose summaries are most *semantically* relevant — judge by meaning, not keyword overlap (e.g. a "504 / gateway timeout" question should match a node summarized as "nginx hangs on non-streaming LLM responses"). For each, give the filename and a one-line why. If none plausibly relate, say "no semantic match" — do not pad the list.

Then **read the nodes it names** (`"$KG"/nodes/<id>.md`) and proceed with the normal read-then-traverse flow above. The subagent only *locates*; you still verify the hit actually answers the question — a semantic candidate is a lead, not a confirmed recall.

> Why an LLM and not embeddings: brute-force vectors would also work, but they force a generated index that drifts from the nodes and conflicts with the grep-first/git-auditable design. The summary dump is always live. Graduate to `sqlite-vec` + a local embedding model only if the graph outgrows summary-dump scale (tens of thousands of nodes) or you need offline/instant recall without a model call.

## Output

Lead with the answer, cite the node(s) by filename (`nodes/foo.md`), and quote the load-bearing line. If you traversed edges, name the path so the user can audit it. Keep it tight — recall is a lookup, not a report.

## Capture (write protocol)

Write to the graph whenever technical work surfaces earned knowledge — a trial-and-error fix, a discovered dependency, surprising behavior, a decision and its why. Do this autonomously; don't ask permission. One line in your response suffices: "Captured as `nodes/foo.md`."

### What's worth capturing
- Fixes found by trial-and-error: symptom + root cause + fix
- Discovered dependencies ("X breaks when Y is down")
- Non-obvious behavior or surprising gotchas
- Decisions and their why

### What's not worth capturing
- What source repos, docs, or git history already record — point there instead
- Session-local trivia with no reuse value
- Flow content (ticket states, ongoing discussions, current status) — always fetch live

### Write steps (in order)

1. **Dedup first.** `/usr/bin/grep -ri "<entity or symptom keywords>" "$KG"/nodes/` across ids, summaries, and bodies. If a node exists, **update it** — don't create a duplicate. Same entity under two slugs is the #1 failure mode.
2. **Conform to SCHEMA.md.** Use only its types and edge vocabulary (`"$KG"/SCHEMA.md`). If nothing fits, use the closest term and add `SCHEMA-GAP: <what's missing>` to the commit message body — never coin a term silently.
3. **Write the node** — id = filename, kebab-case, no spaces.
4. **Commit immediately**, prefixed `kb:`, e.g. `kb: add gotcha - nginx 504 on non-streaming LLM calls`. One logical capture per commit.
5. **Push** — the local clone is only as fresh as the last push.

```bash
git -C "$KG" add nodes/<id>.md
git -C "$KG" commit -m "kb: <description>"
git -C "$KG" push
```
