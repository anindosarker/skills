# Upgrading

## After a skill update

Read `CHANGELOG.md` first: it says what is new and what a release in work has to do. The scripts read a release of format 2.3 only: every command refuses a release in an older format with one line that names the guide of the next migration step. The steps go one format at a time, from format 1.0 to format 2.3; the last one is `scripts/migrate/v2.2-v2.3/`, and the list of all of them is in `reference/migrate.md`. Each migration folder under `scripts/migrate/` has a guide with the commands, a way to check the result, a way to undo it, and a prompt to paste into the lead session.
