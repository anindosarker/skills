# Epic message examples

Filled messages in the shapes of [../templates/epic-messages.md](../templates/epic-messages.md).

## Epic ready

```Markdown
**Epic ready: E12**
- D63: Sidebar menu scrolls above a fixed footer.
- D64: Billing is its own sidebar section with three pages.

**Say:**
- A. `compose`: plan.
- B. `compose delegate`: plan and start.
```

## Epic ready, with the Waits for you list

In a release of format 2.2: D65 is held until Q80, and task 27-06 waits for the owner's look. The links are the paths of the example release on the owner's machine.

```Markdown
**Epic ready: E12**
- D63: Sidebar menu scrolls above a fixed footer.
- D64: Billing is its own sidebar section with three pages.

**Say:**
- A. `compose`: plan.
- B. `compose delegate`: plan and start.

Waits for you:
- [D63](file:///Users/owner/shop/.ai/plans/v1.0.x/owner/decisions/D63-sidebar-menu-scrolls-above-a-fixed-footer.md): compose
- [D64](file:///Users/owner/shop/.ai/plans/v1.0.x/owner/decisions/D64-billing-is-its-own-sidebar-section-with-three-pages.md): compose
- [27-06](file:///Users/owner/shop/.ai/plans/v1.0.x/owner/plan/specs/27-sidebar/tasks/06-menu-keeps-blur.md), your look: the blur strength looks right against the page.
- Held: [D65](file:///Users/owner/shop/.ai/plans/v1.0.x/owner/decisions/D65-sidebar-header-shows-the-team-name.md)
```

## Epic ready, with a blocked decision

```Markdown
**Epic ready: E12**
- D63: Sidebar menu scrolls above a fixed footer.
- D64: Billing is its own sidebar section with three pages.

**Blocked:**
- D65: Sidebar header shows the team name. Waits for E11, same file.

**Say:**
- A. `compose`: plan.
- B. `compose delegate`: plan and start.
- C. `compose delegate with D65`: the same, with D65 in it.
```

## Epic planned

```Markdown
**Epic planned: E12**
- Spec 27 Sidebar: the menu scrolls above the footer.
- Spec 29 Billing area: three pages in their own sidebar section.

**Say:**
- A. `delegate`: start.
```

## Epic set

```Markdown
**Epic set: E11**
- D42 No error line says to restore a file from git.
- D43 An epic started with `compose delegate` never waits for delegate.
```

## Your look

```Markdown
**Your look: 23-08**
- What: the new epic card on the dashboard.
- Where: four screenshots in reference/dashboard-live-work/.
- Check: the card shows its step, the counts and who works on it.

**Say:**
- A. `good`: it merges.
- B. say what to change: it becomes a new item.
```

## Changed item

````Markdown
# Q57. The lead rolls over by itself after a record

```diff
   - A lead over 150k adds one line: `Roll over due: 180k.`
-  - The lead rolls over by itself after a record.
+  - The lead never rolls over by itself.
   - On `roll over`, a script writes the handoff.
```

**Say:**
- A. `record it`: record.
- B. `iterate`: record and start now.
````

## Recorded

```Markdown
**Recorded: Q44 as D38**, option 1, by you.
```

## Started

```Markdown
**Started: E12**, specs 24 and 25, 2 milestones.
```
