# tmux steps of run/runner.sh and run/nudge-watch.sh: the tmux lines of those two scripts,
# moved here as they were (D62). transport/pick.sh loads this file into the shell of a script
# whose caller is in tmux, and runs a step on a tmux handle ("<session>:@<n>", "%<n>") from a
# caller in another terminal in a bash of its own (set -euo pipefail, as the two scripts).
#
# A window is a tmux window ("<session>:<window id>"), a pane a tmux pane ("%<n>"). A step that
# gives several values prints them on one line, split by the unit separator (0x1f), in the order
# its comment names; a value this tool does not have is empty (the pid of a window).
# A step that holds more than one tmux call returns at the first call that fails, with its exit
# status: a step can run inside "$(...)", where bash does not end on a failed command. Called
# plainly, it ends the script where the line ended it before (set -e). term_type is the one
# exception: the scripts call it plainly, so set -e acts on each of its calls as it did on the
# lines it holds (inside "cmd || ...", where set -e is off, the Enter is still sent).
#
# Env (tests): EXPEDITION_TMUX_SOCKET (tmux -L <socket>).

# Every tmux call goes to the default server, or to "tmux -L $EXPEDITION_TMUX_SOCKET" in tests.
tmux() {
  if [ -n "${EXPEDITION_TMUX_SOCKET:-}" ]; then command tmux -L "$EXPEDITION_TMUX_SOCKET" "$@"; else command tmux "$@"; fi
}

# term_inside: the caller is inside tmux.
term_inside() {
  [ -n "${TMUX:-}" ]
}

# term_caller_pane: the pane of the caller (the default pane of runner.sh adopt).
term_caller_pane() {
  printf '%s\n' "${TMUX_PANE:-}"
}

# term_caller: the window, the pane and the folder of the caller (#{pane_current_path}, the folder
# its session was started in), and an empty pid.
term_caller() {
  local target pane folder
  target="$(tmux display-message -p -t "${TMUX_PANE:-}" '#{session_name}:#{window_id}')" || return
  pane="$(tmux display-message -p -t "${TMUX_PANE:-}" '#{pane_id}')" || return
  folder="$(tmux display-message -p -t "${TMUX_PANE:-}" '#{pane_current_path}')" || return
  printf '%s\037%s\037%s\037%s\n' "$target" "$pane" "$folder" ""
}

# term_open <name> <folder> <command line> [started|resumed] [inline]: a new window named <name>
# in the tmux session of the caller, in <folder>, running the command line; its window, its pane
# and an empty pid. A new-window that fails ends with the error text of tmux (the fourth argument
# is for another tool). Without "inline" (start), a display-message that fails ends the step, as
# start did before spec 31. With "inline" (fork and the resume of a dead fork), the session name
# is read inside the target of new-window, as those two did before spec 31: when display-message
# fails, the target is ":" and tmux opens the window in the current session (D66).
term_open() {
  local session target pane
  if [ "${5:-}" = inline ]; then
    read -r target pane < <(tmux new-window -d -P -F '#{session_name}:#{window_id} #{pane_id}' -t "$(tmux display-message -p '#{session_name}'):" -n "$1" -c "$2" "$3") || return
  else
    session="$(tmux display-message -p '#{session_name}')" || return
    read -r target pane < <(tmux new-window -d -P -F '#{session_name}:#{window_id} #{pane_id}' -t "$session:" -n "$1" -c "$2" "$3") || return
  fi
  printf '%s\037%s\037%s\n' "$target" "$pane" ""
}

window_alive() {
  local target="$1"
  [ -n "$target" ] || return 1
  command -v tmux >/dev/null 2>&1 || return 1
  tmux list-windows -a -F '#{session_name}:#{window_id}' 2>/dev/null | grep -qxF "$target"
}

# pane_typable <pane id>: the pane exists, is not dead, and its foreground program is not a shell.
pane_typable() {
  local info
  info="$(tmux display-message -p -t "$1" '#{pane_dead} #{pane_current_command}' 2>/dev/null)" || return 1
  case "$info" in
    "0 "*) ;;
    *) return 1 ;;
  esac
  case "${info#0 }" in
    ""|zsh|-zsh|bash|-bash|sh|-sh|fish|-fish|dash|-dash|ksh|-ksh|tcsh|-tcsh) return 1 ;;
  esac
  return 0
}

# term_entry_pane <recorded pane> <window>: the recorded pane when it still exists; for an older
# entry without one, the window's pane running claude (claude, node, or the version-named binary).
term_entry_pane() {
  if [ -n "$1" ]; then
    tmux display-message -p -t "$1" '#{pane_id}' 2>/dev/null || true
    return 0
  fi
  tmux list-panes -t "$2" -F '#{pane_id} #{pane_current_command}' 2>/dev/null \
    | awk '$2 == "claude" || $2 == "node" || $2 ~ /^[0-9]+\.[0-9]+\.[0-9]+$/ { print $1; exit }'
}

# term_pane_exists <pane>: the pane exists.
term_pane_exists() {
  tmux display-message -p -t "$1" '#{pane_id}' >/dev/null 2>&1
}

# term_pane <pane>: the window and the pane id of the pane, and an empty pid.
term_pane() {
  local target pane
  target="$(tmux display-message -p -t "$1" '#{session_name}:#{window_id}')" || return
  pane="$(tmux display-message -p -t "$1" '#{pane_id}')" || return
  printf '%s\037%s\037%s\n' "$target" "$pane" ""
}

# term_pane_folder <pane>: the folder of the pane (#{pane_current_path}).
term_pane_folder() {
  tmux display-message -p -t "$1" '#{pane_current_path}'
}

# term_type <pane> <text> [seconds]: a text of one line is typed literally; a text of several
# lines goes in as one paste (a tmux buffer, pasted with bracketed paste when the program in the
# pane asks for it, as claude does, and its line breaks kept), so that a line break does not send
# it (D70). Then Enter as a separate key. It prints nothing (the third argument is for another
# tool). Called plainly, never inside "$(...)".
term_type() {
  local buf
  if [ "${2%%$'\n'*}" = "$2" ]; then
    tmux send-keys -t "$1" -l -- "$2"
  else
    buf="expedition-paste-$$-$RANDOM"
    printf '%s' "$2" | tmux load-buffer -b "$buf" -
    tmux paste-buffer -p -r -d -b "$buf" -t "$1"
  fi
  sleep 0.3  # tmux needs a moment to draw the typed text before Enter; less and the line is sent cut
  tmux send-keys -t "$1" Enter
}

# term_enter <pane>: one Enter.
term_enter() {
  tmux send-keys -t "$1" Enter
}

# term_screen <pane>: the text the pane shows, one line per row.
term_screen() {
  tmux capture-pane -p -t "$1"
}

# term_close <window>: close the window.
term_close() {
  tmux kill-window -t "$1"
}

# term_rename <window> <name>: rename the window.
term_rename() {
  tmux rename-window -t "$1" "$2"
}

# term_live: every "<session>:<window id>" of the tmux server, one per line.
term_live() {
  tmux list-windows -a -F '#{session_name}:#{window_id}' 2>/dev/null || true
}

# term_heal <registry>: nothing; a tmux handle does not change while its window lives.
term_heal() {
  :
}

# term_text <key>: a text that names the tool. run_elsewhere: the first line of the printed
# command when a window cannot be opened; not_inside: the reason in a line of runner.sh resume;
# no_window: an entry with no window in a line of runner.sh adopt.
term_text() {
  case "$1" in
    run_elsewhere) echo "Not inside tmux. Run this in a terminal of its own:" ;;
    not_inside) echo "not inside tmux" ;;
    no_window) echo "no tmux window" ;;
  esac
}
