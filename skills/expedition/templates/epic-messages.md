# Epic messages

<!--
The two messages of the lead on an epic, in chat. The Waits for you line follows the `Say:` block as the last line of the message (../reference/formats.md, Waits for you line).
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
