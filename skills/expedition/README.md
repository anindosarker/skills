# Expedition

Expedition is a skill for long work that does not fit one session. You discuss and assign. Agents build while you go on.

```mermaid
flowchart LR
  D["<b>Discuss</b><br/>you and the lead decide"]
  B["<b>Build</b><br/>agents build and merge"]
  D -->|assign| B
  B -->|questions| D
```

## Installation

Requires: tmux or the Orca app, the `claude` command, python3.

```
npx skills add anindosarker/skills
```

The command asks which skills to install. Choose `expedition`, `roll-over`, `write-handoff` and `recall`: expedition uses the other three.

Optional: the sessions of a release speak in a short voice, from the caveman plugin. In Claude Code:

```
/plugin marketplace add JuliusBrussee/caveman
/plugin install caveman@caveman
```

## Usage

This guide shows you how to run a first release: from a remark of yours to merged work.

1. **Start the lead.** In a session of your project, type:

   ```
   /expedition discuss
   ```

   This session is now the lead. If it asks where the plans go, pick the layout it shows.

2. **Say what you want.** Type a remark or a problem in your own words:

   ```
   The export button is hard to find.
   ```

   The lead posts it as a queue item, with options and a `Say:` block at the end.

3. **Discuss the queue item.** If you want to know more, ask. If you want an option changed, say so. The lead decides nothing while you discuss.

4. **Decide.** Type a letter of the `Say:` block:

   ```
   A
   ```

   - To record the decision, type `A`.
   - To record it and start the work at once, type `B`. Then go to step 6.
   - If the queue item can wait, type `later`. If it is not worth the work, type `drop it`.

   The lead posts the next queue item.

5. **Assign the work.** When the lead says that a decision is ready, type:

   ```
   compose delegate
   ```

   If you want to see the plan before the build starts, type `compose`, read the plan, then type `delegate`.

6. **Go on.** Repeat steps 2 to 5 while the build runs. If the build needs an answer from you, it arrives as a new queue item.

7. **Check the state.** Type:

   ```
   progress
   ```

   If you want to see every queue item and the build, open `status/index.html` of the release in a browser.

For every word you can type, see Commands.

### Commands

| You type | What happens |
|---|---|
| `A` or `B` | The letter of the `Say:` block under a queue item. With several options, give the number too: `2, A`. |
| `record it` | The lead writes the decision. |
| `iterate` | The lead writes the decision and starts the work at once. |
| `quick iterate` | A small change, built in minutes on your branch. You look, then the decision is written. |
| `unattended` | You are away. The lead asks what it needs in one message, then finishes all the work and decides by itself. |
| `later` | The queue item is parked. |
| `drop it` | The queue item is closed with no decision. |
| `restate` | The lead posts the whole queue item again, with every change from the talk. |
| `compose` | The decisions that are ready become an epic. The specs are written. |
| `delegate` | The epic starts to build. |
| `compose delegate` | Both in one word: plan and start, with no wait. |
| `hold D12` | Decision 12 waits until you say so. |
| `progress` | The status of every epic, in a few lines. |
| `roll over` | The session is full: a fresh session continues from a handoff note. |

A small change needs no word. Say "the export icon is too big" and it is built at once, also while an epic builds. If it turns out bigger, the lead tells you and waits for your word.

An unattended run stops before a release, unless you allow it: `unattended, release when done`. It ends with one message: what is done, what was decided for you, what waits for you.

Any other reply is discussion. A question, a comment or "makes sense" changes nothing: the lead answers and writes no decision.

### Tutorial

Type `/expedition learn`. The lead teaches you in short lessons, from this page and from the example release. It changes no file.

Or paste this prompt into any session that has the skill:

```
Teach me the expedition skill. Read its README.md, its SKILL.md and example/README.md.
Then teach me in short lessons, one at a time: the workflow, the commands,
an epic and its run, the dashboard page. Use the example release for each example.
After each lesson, ask me one question and wait for my answer. Change no file.
```

More in `docs/`:

- [Architecture](docs/architecture.md): the roles, what runs where, from discussion to merged.
- [File structure](docs/file-structure.md): the skill folder and a release folder.
- [Statuses](docs/statuses.md): the six status words.
- [Dashboard](docs/dashboard.md): the dashboard page of a release.
- [Upgrading](docs/upgrading.md): what to do after a skill update.
