# Transport

The skill drives its other sessions (the runner, the spec writers) through the terminal each one runs in. Two tools give such a terminal: tmux and the Orca app. The scripts pick the tool by themselves. There is no flag and no variable to choose it by hand.

## Window

A window is the terminal of one session:

- tmux: a tmux window (`<session>:@<n>`) with its pane (`%<n>`).
- Orca: a terminal tab of the Orca app (`term_...`). A tab has one pane, so its window and its pane are the same handle.

`run/runner.sh start` and `fork` open a new window beside the window of the lead, with the name of the session.

## How the tool is picked

1. The tool of the caller: Orca when the session runs in an Orca terminal (`ORCA_TERMINAL_HANDLE` is set), else tmux, also outside tmux. Outside both, `run/runner.sh` and `run/name.py` print what to type in a terminal of its own, and exit 0.
2. The tool of a handle: a handle that starts with `term_` is of Orca. Every other handle (`<session>:@<n>`, `%<n>`) is of tmux.
3. A new window opens in the tool of the caller. `start`, `fork` and `resume` of an old entry open it in the tool of the caller too, and the entry then holds the new handle.
4. A step on the window of an entry runs with the tool of that entry.

Each run of a script picks again from the environment of its caller. The note watcher has the environment of the session that started it.

## One registry for both tools

- The registry `~/.claude/expedition-runners.json` holds the entries of both tools, with the same fields. The fields `tmux` and `pane` hold the window and the pane of the entry in its own tool; an Orca entry also has `orca_pid`. The field `folder`, the release folder of the entry, is the same for both tools ([scripts.md](scripts.md), run/runner.sh, Release folder).
- Each entry is driven with its own tool: a lead in Orca types into a runner in tmux, and a lead in tmux into a runner in Orca. The one note watcher of a machine types each note with the tool of its entry.
- A registry with entries of one tool only loads no file and starts no command of the other tool.
- When the command of the other tool is not there, or its app does not answer, an entry of that tool reads as a dead window, with no error.

## The file of each tool

A session reads only the file of its own tool, and only when it needs it:

- [transport/tmux.md](transport/tmux.md): what tmux needs, the registry fields, the test variable, the files.
- [transport/orca.md](transport/orca.md): what Orca needs, the registry fields, the three handlings only Orca has, the test variable, the files, and the list "What Orca cannot do".

A text of one line is typed as it is, then Enter. A text of several lines (a `NUDGE` message with a long text, D70) goes into the window as one paste, so that a line break in it does not send it, then one Enter: tmux pastes it from a buffer with bracketed paste, and Orca writes it inside the paste marks with `orca terminal send` and no `--enter`, then sends the Enter.

The scripts have the same cut. `scripts/run/runner.sh`, `run/nudge-watch.sh` and `run/name.py` call no tool. `scripts/run/transport/pick.sh` and `pick.py` pick the tool. The folder of each tool, under `scripts/run/transport/`, holds the same steps under the same names. A change for one tool changes the files of that tool only.
