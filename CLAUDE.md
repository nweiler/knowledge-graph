# knowledge-graph

Graph-structured knowledge store. Nodes are markdown files in `nodes/`;
typed edges live in YAML frontmatter; **grep is the query engine**.
`SCHEMA.md` defines the only vocabulary; read it before writing anything.

Agents are the primary authors. The human audits via `git log`, he does not
review writes; so the write protocol below is mandatory, not advisory.

## Reading the graph

| question | command |
|----------|---------|
| find a node on topic X | `grep -ri "X" nodes/ -l` or `grep -h "^summary:" nodes/*.md \| grep -i "X"` |
| what is node N | Read `nodes/N.md` (frontmatter = its outgoing edges) |
| what links TO node N (backlinks) | `grep -rl "N" nodes/`; backlinks are computed, never stored; results include `N.md` itself, filter it out |
| what depends on N / what breaks if N dies | `grep -l "depends_on:.*N\|runs_on:.*N" nodes/*.md` then recurse |
| all nodes of a type | `grep -l "^type: gotcha" nodes/*.md` |
| known issues for entity N | `grep -l "about:.*N" nodes/*.md` |

Frontmatter edge lists may wrap; when a one-line grep over `edges:` misses,
fall back to `grep -A6 "^edges:" nodes/*.md`.

## Write protocol (mandatory, in order)

Capture knowledge here whenever technical work surfaces something earned:
a trial-and-error fix, a discovered dependency, surprising behavior, a
decision and its why. Write it, then mention it in your response; don't ask.
When mentioning a capture, one line suffices: "Captured as `nodes/foo.md`."

1. **Worthiness check.** Skip what source repos, docs, or git history already
   record; point to them instead. Skip session-local trivia.
   Flow content (status, ongoing discussions, ticket states) is never stored; fetch it live. Bulk harvests from authoritative sources never write nodes directly; nominate candidates in your response for curation instead.
2. **Dedup before create.** `grep -ri "<entity or symptom keywords>" nodes/`
   search ids AND summaries AND body text. If a node exists, UPDATE it.
   Same-entity-under-two-slugs is the #1 failure mode; this step is never
   optional.
3. **Conform to SCHEMA.md.** Use only its types and edges. If nothing fits,
   use the closest existing term and add `SCHEMA-GAP: <what's missing>` to
   the commit message body; never coin a term silently.
4. **Write the node** per the SCHEMA.md format and authoring checklist.
   Update edges on related existing nodes only when the relationship is
   theirs to declare (e.g. new service X part_of system Y ⇒ edge goes on X;
   don't touch Y). Exception: a `supersedes` edge also requires setting the superseded node's `status: deprecated` in the same commit, per SCHEMA.md.
5. **Commit immediately**, message prefixed `kb:`, e.g.
   `kb: add gotcha - nginx 504 on non-streaming LLM calls`.
   One logical capture per commit. Git history is the audit surface.
   Push after committing; the clone URL in global CLAUDE.md is only as
   fresh as the last push.

Earned synthesis: when an answer took multi-hop traversal plus judgment AND surprised or settled something contested, store it per SCHEMA.md's synthesis shape (concept node, about: edges to its inputs). Grep-derivable answers are never stored.

## Gardening

Agent-authored content drifts. A **gardener pass** (run when asked, or
suggest one if you notice drift while reading) does:

- Merge duplicate nodes (`supersedes` edge + `status: deprecated` on the
  loser, or delete outright if never referenced).
- Normalize vocabulary against SCHEMA.md; collect `SCHEMA-GAP` flags from
  `git log --grep=SCHEMA-GAP` and propose schema extensions for recurring ones.
- Sweep broken edges/wikilinks: harvest (write the missing node) or prune.
- Check `id` = filename everywhere:
  `for f in nodes/*.md; do id=$(awk -F': ' '/^id:/{print $2; exit}' "$f"); [ "$id" = "$(basename "$f" .md)" ] || echo "MISMATCH: $f"; done`
- Scan for contradictions between nodes (two nodes asserting incompatible facts).
- Orphan nodes (no edges in or out, no inbound wikilinks) get linked or justified.
- Re-check any synthesis (concept) node whose about: targets changed after the synthesis was committed; git log dates make this mechanical.

## Forget (staleness sweep)

Stale knowledge is worse than missing knowledge: a confidently-wrong node gets
trusted and acted on. **Forget is a first-class operation, not a side effect of
gardening.** Run this sweep on its own cadence — whenever you touch the graph
for a topic, forget-check the nodes you read; run a full sweep when asked or
when the oldest nodes age past relevance for their domain.

The decision for each suspect node is one of: **confirm** (still true — touch
nothing), **update** (correct it in place), **deprecate** (superseded but worth
keeping for history), or **delete** (just wrong, never referenced).

1. **Find the suspects.** Oldest-first is the cheapest heuristic:
   `git -C "$KG" log --diff-filter=A --format="%ad %H" --date=short --name-only -- 'nodes/*.md'`
   surfaces node birth dates; the long-untouched ones in fast-moving domains
   are the prime stale risks. Also re-check any node whose body makes a
   time-bound claim (a version number, "currently", "as of", a person's role).
2. **Verify against reality, not memory.** Confirm the claim still holds by
   checking current source material (live systems, docs, repos). Flow content
   was never supposed to be stored — if a node has calcified into status/flow,
   that's a delete signal.
3. **Apply the verdict:**
   - **update** — correct the line; commit `kb: update <node> - <what changed>`.
   - **deprecate** — set `status: deprecated`; if a newer node replaces it, add the
     `supersedes` edge on the replacement (per SCHEMA.md, supersede + deprecate
     happen in the *same* commit). Keep deprecated nodes for the audit trail.
   - **delete** — only when the node is plain wrong AND has no inbound references
     (`/usr/bin/grep -rl "<id>" "$KG"/nodes/` returns just itself). If anything
     points to it, deprecate instead so you don't dangle their edges.
4. **Commit one verdict per commit**, `kb:` prefixed, so `git log` stays the
   audit surface for what was forgotten and why. Push after.

A node you *confirmed* still-true costs one commit you don't make — but the next
reader now trusts it for a reason. Silence on a stale node is the failure mode
this sweep exists to kill.

## Generated README

The README's topology diagram (Mermaid, renders in GitLab) and node inventory
are **generated** from node frontmatter by `bin/gen-readme.py` — the nodes are
the only source of truth, the README is a view. Do not hand-edit between the
`<!-- BEGIN/END GENERATED -->` markers; prose outside them is preserved.

A tracked pre-commit hook (`bin/githooks/pre-commit`) regenerates and re-stages
the README on every commit, so the view can't drift from `nodes/`. It is not
copied by `git clone` — activate once per clone:

```bash
git config core.hooksPath bin/githooks
```

Regenerate manually with `python3 bin/gen-readme.py`; `--check` exits non-zero
if stale (CI-friendly). The parser is line-based, not strict YAML, because node
summaries contain unescaped colons — same tolerance grep relies on. Dangling
edges (targets with no node) surface as `%% dangling edge` comments in the
diagram, making them a gardener cue.

## What this repo is not

No generated *query* index, no embeddings — grep is the query engine and the
frontmatter is its own index. The generated README (above) is a human-facing
*view*, not a query path, and is regenerated from nodes on commit rather than
maintained in parallel, so it can't drift silently. Beyond that: if a mechanical
check keeps recurring in gardening, that's the signal to write a small janitor
script; not before.

