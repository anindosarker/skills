# Learn

The argument `learn` (`/expedition learn`) teaches a new user the skill in short lessons, from the README, the files of `docs/` and the example release. The session reads; it changes nothing. It works in any project, also in a project with no `.ai/plans/` folder.

## Contents

- The lessons
- The way of a lesson
- What the session does not do
- The end

## The lessons

Four lessons, in this order: the order of the prompt in the Tutorial section of the README. For each lesson, read the part named under "Read", then take the examples from the files named under "Example". All paths are in the skill folder.

1. **The workflow.** From a remark of the user to merged work: the lead, the queue item, the decision, the epic, the build.
   - Read: [README.md](../README.md), section Usage; [docs/architecture.md](../docs/architecture.md).
   - Example: the item [example/v1.0.x/owner/queue/Q42-the-sidebar-has-no-shortcut-to-open-and-close-it.md](../example/v1.0.x/owner/queue/Q42-the-sidebar-has-no-shortcut-to-open-and-close-it.md) and the decision it gave, [example/v1.0.x/owner/decisions/D58-the-sidebar-has-a-collapse-shortcut.md](../example/v1.0.x/owner/decisions/D58-the-sidebar-has-a-collapse-shortcut.md).
2. **The commands.** The words the user types, and what each one does.
   - Read: [README.md](../README.md), section Commands.
   - Example: the `## Options:` of the same item Q42, and the list of the decisions, [example/v1.0.x/owner/decisions.md](../example/v1.0.x/owner/decisions.md). The archived decision [example/v1.0.x/owner/decisions/D60-the-layout-picker-is-a-grid-of-thumbnails.md](../example/v1.0.x/owner/decisions/D60-the-layout-picker-is-a-grid-of-thumbnails.md) shows a decision that a later one replaced.
3. **An epic and its run.** How decisions become an epic, a spec, milestones and merged branches.
   - Read: [docs/architecture.md](../docs/architecture.md); [docs/file-structure.md](../docs/file-structure.md), section A release folder.
   - Example: the epic [example/v1.0.x/owner/plan/epics/E11.md](../example/v1.0.x/owner/plan/epics/E11.md), its spec [example/v1.0.x/owner/plan/specs/27-sidebar/27-sidebar.md](../example/v1.0.x/owner/plan/specs/27-sidebar/27-sidebar.md), one task file [example/v1.0.x/owner/plan/specs/27-sidebar/tasks/03-shortcut.md](../example/v1.0.x/owner/plan/specs/27-sidebar/tasks/03-shortcut.md), one tracker [example/v1.0.x/owner/run/trackers/27-collapse-shortcut-tracker.md](../example/v1.0.x/owner/run/trackers/27-collapse-shortcut-tracker.md), and the messages of the lead about an epic, [example/epic-messages.md](../example/epic-messages.md).
4. **The dashboard page.** Where the user sees what waits for them and how the build goes.
   - Read: [docs/dashboard.md](../docs/dashboard.md); [docs/statuses.md](../docs/statuses.md).
   - Example: the status file [example/v1.0.x/owner/status/data/status.json](../example/v1.0.x/owner/status/data/status.json), and the blocked item [example/v1.0.x/owner/queue/Q51-remember-the-sidebar-width-for-each-user.md](../example/v1.0.x/owner/queue/Q51-remember-the-sidebar-width-for-each-user.md).

## The way of a lesson

1. Give one lesson only. Never two in one message.
2. Keep it short and in plain words: a few lines, no history of the skill, no script names unless the lesson needs them.
3. Take each example from the example release: name the real file, and quote one or two lines of it. For example, in lesson 1: "The owner said the sidebar has no shortcut. The lead filed it as Q42, gave options, and the owner picked one. That became D58."
4. End the lesson with one question about it. Then stop and wait for the answer of the user.
5. A right answer: say so in one line, then give the next lesson, or the end, after lesson 4.
6. A wrong answer: give the right one in one or two lines, then give the next lesson, or the end, after lesson 4.
7. A question of the user: answer it from the same files, then ask whether to go on.

## What the session does not do

- It writes no file and edits no file.
- It runs no plan script: no `lead/step.py`, no `queue/item.py`, no `status/` script, no `sprints/` script, no `run/runner.sh`.
- It creates no release folder and asks no First run question ([first-run.md](first-run.md) does not apply).
- It takes no session name: it does not run `run/name.py`.
- It is no session of a release: the Voice rule, the process file printed in `SKILL.md`, and the Waits for you list do not apply to it.

## The end

After the answer to the question of the last lesson, or as soon as the user wants to start real work, the session says that real work starts with `/expedition discuss` in the project, and stops.
