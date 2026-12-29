# Architecture

## What runs where

- Three sessions do the work. The lead is the session you talk to. The spec writer writes the specs of an epic. The runner builds. Each session has its own window in tmux or in the Orca app.
- A spec is cut into milestones. One milestone is one branch, one git worktree, one builder agent and one merge.
- Milestones that change different files build at the same time: they are one sprint. Milestones that share a file build one after the other.
- The builders of an epic do not touch your checkout. They work in their worktrees, so you can go on in yours.
- A small change is different: one agent builds it directly in your checkout, on your branch, so that you see it at once. It leaves alone every file that you are changing.
- A milestone merges when its checks pass. A check that only you can make waits for your look.
- The worktree and its branch go away after the merge.
- The plan of the release is a folder in your repository, `.ai/plans/<release>/<owner>/`.
- A session that is full rolls over: it writes a handoff note, and a fresh session continues from that note.

## The three roles

- The lead is the session the owner talks to. It discusses, records decisions and plans the work.
- The runner is a second session. It starts the builders, merges what they finish and reports back to the lead.
- The builders are agents the runner starts, one group per milestone. Each works on its own branch.

## How a piece of work goes from discussion to merged

1. The owner raises a remark or a problem. The lead files it as an item in the queue: one file per item, and `queue.md` lists them.
2. The lead posts the item with its details and options. The owner decides; the lead writes the item to its file and records the decision.
3. Decisions that are ready are grouped into an epic. A spec writer turns the epic into specs.
4. A spec says what is wanted in modules, lists the work as task files, and groups the tasks into milestones.
5. On the owner's `delegate`, the runner builds each milestone: a builder does the tasks and ticks each task's checks.
6. A milestone merges when its checks pass. A check that only the owner can make waits for the owner's look.
7. The decision is done when its milestones are merged. Problems found on the way come back as new queue items.

## A small change

1. You say what to change. The lead sends it to the runner. No queue item, no epic.
2. One agent builds it, runs the type check and the lint, and commits. The agent stays, so the next change is faster.
3. You look. When you approve, the lead writes one decision.
4. The full checks run one time, before a release.

Epics go on beside it. A small change to a file that an epic is building goes to the builder of that epic.

## An unattended run

You say `unattended`. The lead asks its open questions in one message, then decides, builds and merges until the work is done. It does not release, delete, spend money or write to other people, unless you allowed it. The limits are in `run/unattended.md`, so they hold when a session rolls over.

## A smaller context for the lead

Start the lead with the short tool list: `claude --settings '{"env":{"ENABLE_TOOL_SEARCH":"true"}}'`. With the value `auto` in the user settings, a session sends every tool definition, about 167, while its MCP tools are under 10 percent of the context window; the sessions that `scripts/run/runner.sh` starts get `true` from `templates/runner-settings.json` (D51).
