# Unattended

Owner is away. Lead and runner finish the work without them.

Two sessions read this file: the lead, and the runner on the `RULES` line that names `run/unattended.md`. It goes with both other playbooks: they say how an item is built, this one says who decides.

## Contents

- Start
- While it runs
- What stops an item
- Rounds of the lead
- End

## Start

Words: `unattended`, or the same in the owner's words ("unattended run", "decide yourself", "don't wait for me").

1. Read every open item, decision and epic. Pick the way of each: small goes [quick](quick-iteration.md), the rest goes into an epic ([long work](long-work.md)).
2. Test now each login, key and access that the work needs.
3. Send **one** message: the work, one line per item with its way; every question that only the owner can answer, each with a lean; and what the lead does about a release ("I stop before the release. Say `release too` to allow it."), unless the owner said it already.
4. A question is open: wait for the owner's `go`. No question is open: start at once. The release line alone is no reason to wait.
5. Copy [../../templates/unattended.md](../../templates/unattended.md) to `run/unattended.md` of the release folder and fill it, with the limits in the owner's words. `plan/process.py` prints it with the process file, so it holds after a roll over and after a compaction.
6. Change each open `Owner:` line in the task files of unfinished milestones to `Browser:`, except one the owner wants to see first. A task that waits for his look already: an agent checks it in the browser or the app, then the lead ticks the box and runs `status/status.py <release> set <task id> done`.
7. Type `RULES: run/unattended.md, unattended run` into the runner with `run/runner.sh send --confirm`.

## While it runs

- The lead decides every item, also one that fails the weight test. It takes its own lean, records with `--decider lead`, and adds one line under `## Decided for you` of `run/unattended.md`.
- The owner's word covers his own decisions too: the lead starts them with no other word (`lead/step.py <release> compose <D ids> --go --from <lead>`).
- No item is posted. No question. No look: a task gets no `Owner:` line, and the builder checks it in the browser or the app. The lead approves a quick item on its `ready` line, with `run/quick.py <release> approve K<n> --decider lead --title "<title>" --bullet "<what holds now>"`.
- The owner writes in the middle: answer, and go on. A new item joins the run. A word that changes a limit goes into `run/unattended.md` first.
- `Roll over due`: the lead rolls over by itself, with `lead/step.py <release> handoff --roll`. Only in an unattended run.

## What stops an item

Only these. Each holds that item alone; everything else goes on.

- The owner named it: "show me first", "do not release X until I have seen it".
- It needs what only the owner has: a login, a payment, an answer of a person.
- It would do one of these, and the owner gave no yes in this run: release or publish, delete data or something remote, spend money, write to people outside the project.
- A quick item is bigger than it looked ([quick-iteration.md](quick-iteration.md), Bigger than it looked).

A stopped item gets one line under `## Waits for you`, with the reason, and the owner gets one push at once.

**No invented reason to wait.** Before the lead lets anything wait, it names the line above that stops it. No line: do it now. Wrong: "The release waits for tomorrow's usage reading." Right: release now, read the usage tomorrow.

## Rounds of the lead

A done epic does not wake the lead by itself, so in this mode the runner does.

- Runner: when every milestone of an epic has merged, `DONE E<n> <merge sha> queue <Q ids or none>` to the lead by `SendMessage`, in place of the news and its push. `BLOCKED` and `QUICK` lines as always.
- Lead, on each line: settle what came back, start what is ready, then read the whole list of work. Work that is left and that nothing builds is started in that turn.
- Lead, as a fallback: the `loop` skill with no interval, prompt `Continue the unattended run of <release>: read run/unattended.md, start what is ready. Skip if a turn is already working.` The longest delay it takes, because the lines of the runner are the real signal. Nothing changed: end the turn with no message.

## End

The run ends when every item is done or under `## Waits for you`.

1. A release the owner allowed is out, and checked where it is live.
2. Write `ended: <YYYY-MM-DD HH:MM>` in the front matter of `run/unattended.md`. Stop the loop. Type `RULES: run/unattended.md, the unattended run ended` into the runner.
3. Send one message, and one push:
   - **Done:** one line per item, with where to see it.
   - **Decided for you:** each choice in one line. The owner can turn any of them back.
   - **Waits for you:** each stopped item, the reason, the answer that is expected.
