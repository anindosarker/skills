# Stage 4: triage

Folded into stage 1: the run's items in the queue are queue items like any other, read when a `News:` block reports a done epic (or the runner sends `DONE` or `BLOCKED`). An item the run fixed itself is closed already, by the run agent (`queue/item.py <release> --move Q<n> Autofix --decider agent`: `status: done`, `decider: agent`); every other item is closed in triage with `--decider you` or `--decider lead`, below.

## Steps

1. Run `python3 -I <skill>/scripts/queue/next.py <release>` for the `to-do` item with the lowest number.
2. Run the screen ([discuss.md](discuss.md), Screen) on every item. Settle every item that is not a real choice first, without the owner (a decision file with `source: Q<n>` through `lead/step.py <release> record Q<n> --decider lead --title "<title>"`, the body on stdin, follow-up routed, spec or process text fixed inline, or the Lead-side close). A fault with one right answer that triage finds gets no item and no decision: it goes to a milestone with `plan/milestone.py add` and no `--decision` ([discuss.md](discuss.md), Screen). The lead starts each decision it settled, in the same turn ([discuss.md](discuss.md), Epics, Lead starts). Post the settled list ([formats.md](formats.md), Settled list). Then go through the real choices one at a time. For each, give the facts and a recommendation. Use the item format from [discuss.md](discuss.md), Item format (`# Q<n>.` title sentence, `Details`, `Options:` with the recommended option first, the `Say:` block); the next item only after the explicit word on this one. The owner gives feedback. Discuss in chat, not in the file; the item goes into its file when it settles ([discuss.md](discuss.md), Item format, Storing).
3. Record a decision only on the explicit word (SKILL.md, Explicit word), with `lead/step.py <release> record Q<n> --option <n> --decider you`, which runs `queue/item.py <release> D "<title>" --source Q<n> --option <n> --decider you` and writes the body. The first decision of the triage adds `--new-round`, so it and the rest of the triage carry the next round (stored in the status file). Numbering continues. Each decision is a decision file with `source: Q<n>` and `decider: you` ([formats.md](formats.md), Decision file), and the item's `status` becomes `done`, with the decider stored in its file too. The body of the decision file: [discuss.md](discuss.md), Item format, Recording. "later" sets it to `backlog` (`queue/item.py <release> --move Q<n> Later`), "drop it" to `archived` (`queue/item.py <release> --move Q<n> Dropped --decider you`). Format: [formats.md](formats.md).
4. An item the owner takes as it is still gets a short decision with `--source Q<n>`, on the explicit word, so the item is `done`.
5. File bugs found during triage that need the owner's choice as queue items (`queue/item.py <release> Q "<title>" --bullet "<first fact line>"`); a bug with one right answer goes to a milestone (step 2).
6. A decision that changes an earlier one: [discuss.md](discuss.md), Changing a decision.
7. Route each piece of follow-up work (rules below).
8. The new decisions join the next epic ([discuss.md](discuss.md), Epics): the spec writer writes their specs.
9. Handoff: only when the owner asks.

## Routing

| Follow-up | Goes to | Example |
|---|---|---|
| Minor: fits the current decisions, touches one area, can land before the next spec | a new module, task and milestone in the spec it follows while that spec is not done, `plan/milestone.py add <release> <spec> "<Name>" --decision D<n>`; a new spec when it is done | review fixes after spec 04 and before release spec 05 become a milestone of spec 04 |
| Major: a new public API, re-decides an accepted decision, spans several specs, or needs its own release | a new release folder, made with `scripts/plan/new_release.py` | a new feature area found during the run |

- In doubt: a new release. Follow-up work that grows past the current decisions blocks the release.
- A decision moved to another release is closed with `decisions/close.py <release> D<n> --backlog` (`status: backlog`). That release's specs cite it as `(v0.<m>.x D<n>)`.
- `plan/milestone.py add` writes the module, the task files and the milestone into the spec, with the current sprint as its start; its sprint in the status file comes from the same call. A fix with one right answer, found by the lead or while an epic runs, needs no item and no decision and goes through the same command without `--decision` ([run.md](run.md), Milestones and sprints); a done spec takes it too and is `in progress` again.
- A follow-up milestone runs as its own milestone in the sprint `lib/ownership.py` gives it, as one agent or as a Workflow, by the runner's judgment ([run.md](run.md), Orchestration).
