# Upgrading

## After a skill update

Read `CHANGELOG.md` first: it says what is new and what a release in work has to do. The scripts read a release of format 2.2 only: every command refuses a release in an older format with one line that names the guide of the next migration step. Each migration folder under `scripts/migrate/` has a guide with the commands, a way to check the result, a way to undo it, and a prompt to paste into the lead session.
