# Epic messages

<!--
Messages of the lead to the owner, in chat. Each shape is a default: the lead leaves it when a case needs something else, and no script reads these messages. The Waits for you line is the last line of the message, after the `Say:` block when there is one (../reference/formats.md, Waits for you line). The settled list has its own shape: ../reference/formats.md, Settled list.
Example of filled messages: ../example/epic-messages.md.
-->

## Epic ready

```Markdown
**Epic ready: E<n>**
- D<n>: <the decision's title, one plain line>
- D<n>: <the decision's title, one plain line>

**Say:**
- A. `compose`: plan.
- B. `compose delegate`: plan and start.
```

## Epic planned

```Markdown
**Epic planned: E<n>**
- Spec <n> <name>: <what it builds, one plain line>
- Spec <n> <name>: <what it builds, one plain line>

**Say:**
- A. `delegate`: start.
```

## Epic set

On `compose`: the decisions of the epic as a set.

```Markdown
**Epic set: E<n>**
- D<n> <the decision's title, one plain line>
- D<n> <the decision's title, one plain line>
```

## Your look

When a task waits for the owner's look.

```Markdown
**Your look: <task id>**
- What: <what to look at, one plain line>
- Where: <the files or the page to open>
- Check: <what the owner checks>

**Say:**
- A. `good`: it merges.
- B. say what to change: it becomes a new item.
```

## Recorded

After a decision is recorded: one line.

```Markdown
**Recorded: Q<n> as D<n>**, option <n>, by <you | the lead>.
```

## Started

After an epic has started: one line.

```Markdown
**Started: E<n>**, specs <n> and <n>, <n> milestones.
```
