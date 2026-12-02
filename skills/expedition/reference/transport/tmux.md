# tmux

The windows of the skill in tmux. The shared rules (what a window is, how the tool is picked, the registry): [../transport.md](../transport.md).

## What tmux needs

- The `tmux` command.
- A lead that is started inside tmux. `run/runner.sh start` and `fork` open each new window in the tmux session of the caller, in the folder of the call.

## Outside tmux

A session that is not in a window of any tool gets the tmux steps:

- `run/runner.sh start`, `fork` and `resume` print `Not inside tmux. Run this in a terminal of its own:` and the command line, and exit 0.
- `run/name.py <release> lead --apply` prints the line `/rename <name>` for the owner to type, and exits 0.
- `start`, `send` and `fork` record no lead entry.

## Registry fields

- `tmux`: the window, `<session>:@<n>`.
- `pane`: the pane, `%<n>`. An entry with no pane is found by the pane of its window that runs `claude`.
- A tmux entry has no `orca_pid`.
- A window renamed by hand keeps working: every mode finds a session by its registry entry and its pane.
- `run/name.py` takes the folder of the calling pane from `#{pane_current_path}`: the folder the session was started in, whatever folder its shell is in now.

## Failures

- A tmux call that fails ends the script with the exit status and the error text of `tmux`.
- In the note watcher, a failed typing ends the watcher with no log line. The note stays pending, and the next `run/runner.sh start` or `fork` starts the watcher again.

## Test variable

`EXPEDITION_TMUX_SOCKET`: every tmux call of `run/runner.sh`, `run/name.py` and `run/nudge-watch.sh` goes to `tmux -L <socket>`, a server of its own.

## Files

- `scripts/run/transport/tmux/steps.sh`: the tmux steps of `run/runner.sh` and `run/nudge-watch.sh`, as shell functions.
- `scripts/run/transport/tmux/steps.py`: the tmux steps of `run/name.py` and of the live page job of the note watcher.
