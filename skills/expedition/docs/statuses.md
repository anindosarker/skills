# Statuses

## The status words

There are six status words: to-do, in progress, blocked, done, backlog, archived.

- Every epic, spec, milestone and task has one of five of them: to-do, in progress, blocked, done, archived. A blocked or archived one has a short reason. These statuses are kept in one file and set by one command, so no file has to be edited to change one.
- A queue item has one of five of them: to-do, blocked, done, backlog, archived. Backlog is for a queue item only, and a queue item is never in progress. A closed item also says who made the call: you (the owner), the lead or an agent. An item that waits for other items is blocked until they are done; the scripts set that.
- An epic is in progress from the owner's `compose`: its specs are being written, then it runs. It is blocked while its specs are ready and it waits for the owner's `delegate`; after `compose delegate` it never waits.
- A decision uses all six. It is to-do when decided and in no epic, in progress in an epic, and done when its work has merged or there is nothing to run. It is blocked when it is in no epic and needs a file that a running epic changes; it is to-do again when that epic has merged. It is backlog when it moves to another release, and archived when a later decision replaces it. A decision file also says who made the call. The scripts set every status.
- `scripts/sprints/grid.py <release>` prints the grid: the milestones by sprint, with one mark for each status.
