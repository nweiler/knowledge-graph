# Schema

The whole database is three conventions: **filename = node id**, **YAML
frontmatter = typed edges**, **grep = query engine**. This file is the only
schema. Extending it is deliberate: edit this file first, then use the new
term. Never coin a type or edge ad hoc; flag the gap instead (see CLAUDE.md
write protocol).

## Node format

One entity per file in `nodes/`. Filename is the node id, kebab-case.

```markdown
---
id: <kebab-case-slug, MUST equal filename minus .md>
type: <one of the node types below>
status: active            # active | deprecated | planned
summary: <one line; this is the retrieval surface — write it for the searcher>
edges:
  <edge_type>: [<node-id>, <node-id>]
---

# <Human title>

Mental-model prose: just enough to orient, models that predict variants over
one-off facts. Inline [[wikilinks]] for soft references that aren't typed
relationships.

## <optional sections as content demands>
```

Rules:
- `id` must equal the filename minus `.md`. Edge values are node ids.
- Every node needs a one-line `summary:`.
- Edges and `[[wikilinks]]` MAY point at nodes that don't exist yet; that
  marks a node worth writing, not an error.
- Omit empty edge keys entirely; don't write `edges:` if there are none.
- Edge values MUST use YAML inline flow format (single line), even for a single target: `about: [my-node]`; never block sequences; the grep queries assume one line. A node with no edges ends its frontmatter after `summary:`.

## Node types

| type | use for |
|------|---------|
| `system` | a composite capability made of services (load-balancing, kubernetes-clusters) |
| `service` | a running piece of software with an operational surface (nginx-external-lb, keepalived) |
| `host` | a physical/virtual machine |
| `concept` | a mental model, convention, or cross-cutting idea |
| `decision` | a choice and its rationale, dated |
| `gotcha` | symptom-led trouble knowledge: cause + fix + verify |

## Edge types

| edge | meaning (read as "X `edge` Y") |
|------|--------------------------------|
| `depends_on` | X needs Y at runtime; Y broken ⇒ X degraded. Drives impact analysis. |
| `runs_on` | service/system X runs on host Y |
| `part_of` | X is a member of composite Y |
| `talks_to` | X communicates with Y over network/API (weaker than depends_on) |
| `about` | gotcha/decision/synthesis X concerns entity Y; on a synthesis, about lists its input nodes |
| `supersedes` | X replaces Y. When adding this edge, set Y's status to deprecated in the same commit. |

## Authoring checklist (every node, every edit)

- [ ] **Lead with the retrieval cue.** Title and `summary:` by what brings a
      searcher here; the symptom, task, or topic. Never the internal
      mechanism name.
- [ ] **Pair the claim with its resolution.** No symptom without its fix; no
      fix without why; no how-to without a verify step.
- [ ] **Commands are runnable and literal.** Real paths, copy-pasteable, no
      `<placeholder>` an agent can't resolve from context.
- [ ] **Date incidents** as `(YYYY-MM-DD)`; in gotcha nodes use the **Incident (YYYY-MM-DD):** bullet.
- [ ] **Mental model over trivia.** Prefer the model that predicts variants
      of a problem over a one-off patch.
- [ ] **Point, don't duplicate.** If a skill, runbook, or repo already owns
      the authoritative procedure, link to it and capture only orphan facts.
      A divergent copy of a safety-critical list is worse than no copy.

## Gotcha node shape

```markdown
---
id: <symptom-as-slug>
type: gotcha
status: active            # active | deprecated | planned
summary: <the symptom, stated the way you'd observe it>
edges:
  about: [<entity-node-id>]
---

# <symptom, observable phrasing>

- **Cause:** the mechanism, not just a label.
- **Fix:** what to do, copy-paste commands.
- **Verify:** how to confirm it's actually fixed.
- **Incident (YYYY-MM-DD):** if from a real one; omit the bullet entirely otherwise.
```

The `about:` edge is required on every gotcha; other edge types may also apply when true.

## Decision node shape

```markdown
---
id: <decision-as-slug>
type: decision
status: active            # active | deprecated | planned
summary: <the choice, stated as what was decided>
date: YYYY-MM-DD
edges:
  about: [<entity-node-id>]
---

# <the decision>

- **Decision:** what was chosen.
- **Why:** the rationale, including constraints that drove it.
- **Rejected:** alternatives weighed and why not; omit the bullet if none were.
```

The `date:` frontmatter field is required on decision nodes only.

## Synthesis (concept) nodes

A synthesis is stored ONLY when it was earned: the answer was not recoverable
from any single node or one grep (it took multi-hop traversal plus judgment)
AND it surprised us or settled something contested. Routine grep-derivable
answers are never stored. Shape: `type: concept` with `about:` edges listing
the input nodes the synthesis was derived from. Unlike gotchas, syntheses are
derivable in principle and rot silently when their inputs change; the `about:`
edges make this detectable (see Gardening in CLAUDE.md).

