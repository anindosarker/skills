# Migrating a release folder

A release states its format in `status/data/status.json` (`format`); a release with no status file is format `1.0`. The scripts read format 2.3 only: every command refuses a release of a lower format with one line that names the guide of the next step. The migrations sit in `scripts/migrate/`, one folder per version step, each with a `README.md` to follow top to bottom. Run the steps in this order, from the release's own format up:

- [../scripts/migrate/v1.0-v2.0/README.md](../scripts/migrate/v1.0-v2.0/README.md): `format.py`, from flat spec files and tracker statuses to spec folders, task files and the status file.
- [../scripts/migrate/v2.0-v2.1/README.md](../scripts/migrate/v2.0-v2.1/README.md): `format.py`, from the kanban board `queue.md` to one item file per card in `queue/` and `queue.md` as a list.
- [../scripts/migrate/v2.1-v2.2/README.md](../scripts/migrate/v2.1-v2.2/README.md): `format.py`, to the status words of format 2.2 for the queue items, decisions, epics, specs, milestones and tasks, one decision file per decision in `decisions/` with `decisions.md` as their list, the epic file without its `decisions:` and `specs:` lines, and no `status/sprints.md`. A release of format 2.2 that still has the decisions board gets the decision files alone from the same command.
- [../scripts/migrate/v2.2-v2.3/README.md](../scripts/migrate/v2.2-v2.3/README.md): `format.py`, to format 2.3: the `status:` line leaves the spec, task and epic files, and `launched`, `step`, the id of the merge commit and the live state of a build move from the status file to the run file `status/data/runs.json`. It runs while a milestone builds.

Each guide names the next step. The guide of the last step in this list also has the checks for the end of the chain, for a release that came from a lower format.

What changed in each version: [../CHANGELOG.md](../CHANGELOG.md).
