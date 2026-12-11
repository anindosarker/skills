# Epic messages

<!--
Messages of the lead to the owner, in chat. Each shape is a default: the lead leaves it when a case needs something else, and no script reads these messages. The Waits for you list is the last lines of the message, after the `Say:` block when there is one: every line `status/waits.py` printed, unchanged (../reference/formats.md, Waits for you list). The settled list has its own shape: ../reference/formats.md, Settled list.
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

Waits for you:
- [D<n>](<file:// url of the decision file>): compose
- [D<n>](<file:// url of the decision file>): compose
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

## Changed item

When the owner asks for the changed item ("share the updated item") and the proposal changed since the last post: the heading, the diff of the lead's edit of the item file, the `Say:` block. The lead writes the diff from the edit it just made: each removed line with `-`, each added line with `+`, one line that stays before and after each change. The whole item comes only on the owner's word `restate` (../reference/discuss.md, Item format, Repost).

````Markdown
# Q<n>. <title>

```diff
 <a line that stays>
-<the removed line>
+<the added line>
 <a line that stays>
```

**Say:**
- A. `record it`: record.
- B. `iterate`: record and start now.
````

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
