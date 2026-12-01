# Quick iteration

Short feedback on existing things, built at once. Owner looks, says the change, sees it in minutes.

## Fits

- Owner looks at the running app. Remarks are short: "change this icon".
- One clear reading. Cheap to undo.
- Several remarks in a row, or owner asks for speed.

## Does not fit

- New feature, several ways to build, or two readings: post it as an item ([long work](long-work.md)).
- Backend change, migration, new package, new page: full checks at once.

## How

- **Owner:** says: stop the default flow, start quick iteration. Then each feedback is a go for `iterate`. No word needed each time. Owner can hold back any item. Runs until owner says it changes.
- **Lead:** takes its own reading for what owner did not say. Lists its picks after.
- **Specs:**
  - One spec per area. Example: theme picker, notices, profile photo.
  - Each feedback: new decision, new milestone in its area's spec.
  - Fits no area: own spec, named after the thing ("version bar"). Later feedback on it goes there.
  - Never a mixed spec ("small follow-ups").
  - Area spec takes the next feedback, also when all its milestones have merged.
- **Builders:**
  - One standing builder per area. Runner keeps it between tasks. It keeps what it knows.
  - Areas built at the same time.
  - Tasks on the same files: one builder, in order, no wait for each merge.
- **Checks:**
  - Per task: light checks only (process file names them). No build, no browser, no screenshot, no judge.
  - Looks: owner's look in the preview.
  - Full checks once per batch: when owner says the area is good, and before a release.
- **Task files:**
  - Plain check lines. One `Owner:` line for the look. No `Browser:` line.
  - Owner answered: lead ticks `Owner:`, sets task done.
  - Owner wants a change: new decision, new milestone. A task never stays "your look" after owner spoke.

## Process file

Copy and fill:

```
- Quick iteration is on for <areas> (owner, <date>). Short feedback on these areas is built at once, with no item posted and no wait for the word `iterate`. The owner can hold back any item. It holds until the owner says stop.
- One spec per area: spec <n> <area>, spec <n> <area>. Feedback that fits no area gets a spec of its own.
- Each area has one standing builder, kept between tasks.
- Light checks of a quick iteration task: <commands>. No build and no browser check.
- The owner looks at <preview address>.
- Full checks, once per batch and before a release: <commands>.
- Full checks at once for: a backend change, a migration, a new package, a new page.
- A task that waits for the owner's look is news. The runner runs `lead/step.py <release> news --add "<task id>: your look" --add "What: <what>" --add "Where: <where>" --add "Check: <check>"`, sends the push, and sends no `NOTE <task id>: waits for the owner's look` line.
```

The last line makes a look news (D54): the next command of the lead prints it in a `News:` block, and the lead posts the `Your look` message on top of its reply. Without that line, a look wakes the lead with the `NOTE` line, as in long work.

## Stop

- Owner says stop, or says the area is good.
- Feedback becomes a feature: say so in one line, long work for that item.
