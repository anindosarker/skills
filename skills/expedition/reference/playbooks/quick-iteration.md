# Quick iteration

Small change, built at once. Owner says it, sees it in minutes.

Two sessions read this file: the lead, and the runner on its first `QUICK` line.

## Contents

- Fits
- Does not fit
- Start
- Lead
- Runner
- Checks
- Beside epics
- Release
- Bigger than it looked
- Process file

## Fits

An item is small when all of these are true:

- One clear reading. No choice the owner must make first.
- Cheap to undo.
- No new feature, new page, new package, backend change, migration, public API or stored data.

A fault with one right answer that passes this test goes this way too.

## Does not fit

- Two readings, or several ways to build: post it as an item ([discuss.md](../discuss.md), Item format).
- The third line of the test is false: [long work](long-work.md).
- The owner asks for an item, a spec or an epic: [long work](long-work.md), however small it is.
- Exception: the owner types `quick iterate`. The item goes this way, whatever the test says. The lead says in one line what makes it big, and starts it.

## Start

- `quick iterate`: the open item, or every item the message names.
- No word needed: a remark of the owner that asks for a small change, or `iterate` on a small item. The remark is the go.
- A question is no go. "Is it expected or should we fix it?" gets an answer. "Fix it" after that is the go.
- The owner holds back an item in his own words, or with `hold`.

## Lead

1. Give the item an id: `run/quick.py <release> add "<the change, in the owner's words>"`. It prints `K<n>`. No queue item, decision file, spec, milestone, task file or spec writer. The item is in the queue already: the word decides it, so record it first (`lead/step.py <release> record Q<n> --option <n> --decider you --close < /dev/null`; an item with no options takes `--title "<title>"` and the body on stdin), then `add ... --decision D<n>`.
2. Type it into the runner: `run/runner.sh send --confirm <release> "QUICK K<n>: <the change>. <file or screen, when known>. <path of the owner's image>"`. No runner is live: `run/runner.sh start <release>` first.
3. Tell the owner in one line what is built, with each small choice the lead made.
4. On `QUICK K<n> ready: <where to look>` from the runner: tell the owner in one line. The item stays in the Waits for you list until the owner answers.
5. The owner's answer:
   - Approved ("perfect", "k", "looks good"): `run/quick.py <release> approve K<n> --title "<title>" --bullet "<what holds now>"`. It writes one decision, done. Several rounds on one thing are one decision. An item added with `--decision` takes no title and no bullet.
   - A change: `QUICK K<n>: <the change>` to the runner, and `run/quick.py <release> go K<n>`. Same id, no new record.
   - Not wanted: `QUICK K<n>: undo` to the runner, then `run/quick.py <release> drop K<n>`.

A fault the lead sent by itself waits for no look: `add ... --decider lead`, and `approve` on `ready`.

The lead does not build the item, reads no diff, and runs no check again that the runner ran on the same commit.

## Runner

- One standing agent builds every quick item. Start it with the Agent tool on the first `QUICK` line; send it the next items with `SendMessage`, so that it keeps what it knows. No Workflow, no judge, no review agent.
- A new runner starts a new agent. An item that `run/quick.py <release> list` shows as `building` goes on from the open changes and the commits.
- The agent codes directly in the main checkout, on the branch it is on: the owner's dev server shows the change at once. No branch, no worktree. Two exceptions, each built in a worktree and merged right after the light checks:
  - `process.md` forbids commits on that branch, or the checkout is not on the integration branch.
  - A file of the item has open changes that are not the agent's. They stay untouched.
- It commits each item by path, never `git add -A`, and pushes when `process.md` says that commits are pushed.
- The prompt of the agent holds the item, the light checks, and this: "Change only what the item asks. No plan file. No browser check. Do not reproduce a fault the owner described." When the owner asks for a browser check, or in an unattended run, "No browser check." becomes "Check the result in the browser or the app."
- After the commit: `run/quick.py <release> ready K<n> --commit <sha> --where "<page, screen or file>"`, then one line to the lead by `SendMessage`: `QUICK K<n> ready: <where to look>`.
- The owner types a small change into the runner window: the same way, without the lead. `add` it, build it, answer in this window. On the owner's approval run `approve` here. The lead gets no line.

## Checks

- Each item: the light checks only, the type check and the lint of the changed package. `process.md` names the commands. When it does not, the lead finds them in the package manifest and adds the line of Process file, below.
- A check that takes over a minute is no light check: the owner is waiting.
- A browser check: only when the owner asks, or in an unattended run, where nobody else looks.
- The full checks run one time, right before a release, or when the owner says the batch is good (the lead types `QUICK checks: full checks`). The standing agent fixes a failure as the next item.
- A result holds for its commit. Nobody runs the same check on the same commit again.

## Beside epics

The way belongs to the item, not to the release. Quick items land while epics build.

- **Same files.** A milestone in build owns a file of the item (the Ownership table of its epic): the runner gives the item to the builder of that milestone, and it lands with that merge. It runs `run/quick.py <release> wait K<n> "lands with <milestone>"` and sends the lead `QUICK K<n> waits: lands with <milestone>`. Right after that merge the runner runs `run/quick.py <release> ready K<n> --commit <merge sha> --where "<where>"` and sends `QUICK K<n> ready: <where to look>`.
- **Merge.** An epic merges between two commits of the quick agent, never while the agent has open changes in the checkout. The runner asks the agent to commit first. git refuses the commit of the agent while a merge is in progress: the agent waits and tries again, and never aborts the merge.

## Release

- The owner's yes: "fix and release", "quick iterate, and release", or a yes to the lead's question. Nothing else is a yes.
- `run/quick.py <release> list ready` prints the items that the owner has not approved. They are on the branch, so the release has them. The lead names them and asks in one message. None, or the owner's release word was about exactly those items: go on. In an unattended run with a yes to release: go on, and name them in the last message.
- The lead starts it with `run/runner.sh send --confirm <release> "QUICK release: full checks, then the release steps of process.md"`. The runner does them. No release spec, no task files, no spec writer.
- A wait for CI is a background watcher ([tick.md](../tick.md), Waiting on CI).

## Bigger than it looked

The agent finds that the item fails the test of Fits:

1. It stops, and undoes nothing. The runner runs `run/quick.py <release> wait K<n> "<why>" --bigger` and sends the lead `QUICK K<n> bigger: <why>`.
2. The lead tells the owner in one line what makes it bigger.
3. **It never moves to an epic without the owner's word.** The item waits; every other item goes on. "Move it": the lead records the decision with no `--close` and starts it as `iterate` does ([discuss.md](../discuss.md), Epics), then `run/quick.py <release> drop K<n>`. An item added with `--decision` gets a second decision with another `--title`: the first one is done, and no epic takes it. "Keep it quick": `run/quick.py <release> go K<n>`, and `QUICK K<n>: go on` to the runner.

An item the owner started with `quick iterate` never stops for this: the owner chose already.

## Process file

One line of project facts. Copy and fill:

```
- Light checks of a quick item: <commands>. The owner looks at <address or app>.
```

A process file of an older release can hold a section "Quick iteration is on for <areas>". The lead takes it out and keeps its commands in the line above.
