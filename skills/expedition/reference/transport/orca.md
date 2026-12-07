# Orca

The windows of the skill in the Orca app. The shared rules (what a window is, how the tool is picked, the registry): [../transport.md](../transport.md).

## What Orca needs

- The Orca app, and the `orca` command.
- A lead that is started in a terminal tab of an Orca workspace. `run/runner.sh start` and `fork` open each new window as a tab in the workspace of the caller (`ORCA_WORKTREE_ID`), with the name of the session as its tab title.

## Registry fields

- `tmux` and `pane`: both hold the handle of the tab (`term_...`).
- `orca_pid`: the pid of the login process of the tab, the parent of the program that runs in it. The scripts read from it the folder of the tab and whether the tab runs a shell.

## Three handlings only Orca has

They handle failures that only Orca has. None of them runs for a tmux entry.

1. No terminal opened. When Orca opens no tab, `start`, `fork` and the resume of a dead spec writer stop with `error: <name>: no Orca terminal opened; nothing started` (or `nothing resumed`), exit 1, and write no entry.
2. A send that Orca refuses.
   - The note watcher holds the note, writes one `held (...)` line to its log, and types the note again at its next poll.
   - When the text went into the tab and only the second Enter is refused, the line counts as typed, and the refusal goes to the log. A line is never typed two times.
   - While Orca answers `agent_prompt_blocked` (a dialog is open in the tab), the typing step tries again once a second, for as long as `run/runner.sh` waits for the input box (`EXPEDITION_SEND_READY`, default 40 s). After that, `run/runner.sh` says which line it did not type, prints the line, and exits 1. It sends no key to close the dialog: the dialog is a choice of the owner.
   - `run/name.py <release> lead --apply` stops with `error: could not type into '<pane>': <reason>; nothing typed. Type /rename <name> yourself`, exit 1.
3. Heal. Before `start`, `list`, `stop`, `send`, `resume`, `fork` and `adopt`, and before each poll of the note watcher, each entry of the registry whose handle is stale (after Orca started again) or that has no handle (a runner adopted after its roll over) gets the handle of the one connected tab titled with the name of the entry, and `orca_pid` when it had none.
   - The old handles: for each entry it moves, the heal of `scripts/run/transport/orca/orca_term.py` writes the old handle and the name of the entry to the file `<registry>.handles` beside the registry (`~/.claude/expedition-runners.json.handles`). A command that read a handle at its start then still finds its entry after a heal moved that entry to a new handle. The file keeps the last 100 old handles (`OLD_HANDLES` in `orca_term.py`); it is not part of the registry. When the file is not there or cannot be read, a handle that no entry holds belongs to no entry.

Before `start` and `fork` open a new tab for an entry, they close the old tab of that entry only when its program has ended and Orca still shows the tab. A tab in which a session still runs is kept.

## What Orca cannot do

Each point where Orca does less than tmux, or does it another way:

- A tmux session that runs inside an Orca terminal gets the Orca steps: Orca sets `ORCA_TERMINAL_HANDLE` there too.
- After Orca starts again, the handle of each tab is new. The scripts find the tab again by its title, so do not rename the tab of a runner or of a spec writer by hand.
- The folder of another tab (`run/runner.sh adopt --pane <handle>`) and the program in a tab come from the login pid of the tab. When Orca gives no folder for that tab, `adopt` takes the folder of the caller. `adopt --pane` writes `orca_pid` for any tab.
- The live page judges an entry with no `orca_pid` by what Orca says about its tab: live when Orca reports an agent in it. A program that Orca does not see as an agent counts as not live.
- A dialog in a new tab (a trust or permission prompt of `claude`) stops the first typed lines. The script tries again while it waits for the input box, then names the line it did not type.
- Orca closes a tab by itself about 1 s after its program ends, and the tab leaves `orca terminal list`. Such a window reads as dead; the close of an old tab before `start` and `fork` then finds no tab to close.
- A new tab does not get the environment of the caller: only what the command line of the tab sets.
- Orca shows the title that the program in a tab sets, not the tab title. The heal step reads the tab title from the layout of the workspace (`orca terminal list --include-visual-layouts`).
- One `orca terminal send` types the text and Enter. tmux types the text, waits 0.3 s, and then sends Enter.

A session in tmux can drive an Orca entry: the `orca` command reads and types into a tab from a shell that is not in an Orca terminal.

## Test variable

`EXPEDITION_ORCA_CMD`: the `orca` command of every Orca step; a check points it at a stub or at a wrapper.

## Files

- `scripts/run/transport/orca/steps.sh`: the Orca steps of `run/runner.sh` and `run/nudge-watch.sh`, as shell functions.
- `scripts/run/transport/orca/steps.py`: the Orca steps of `run/name.py` and of the live page job of the note watcher.
- `scripts/run/transport/orca/orca_term.py`: every `orca` call; each command and each function keeps the name it had in the old copy `expedition-orca`.
