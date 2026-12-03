# Orca steps of run/runner.sh and run/nudge-watch.sh: the same steps as transport/tmux/steps.sh,
# under the same names, for the terminal tabs of the Orca app (D62). transport/pick.sh loads this
# file into the shell of a script whose caller is in an Orca terminal, and runs a step on an Orca
# handle (term_...) from a caller in another terminal in a bash of its own.
#
# A window and its pane are one Orca terminal handle: the registry fields "tmux" and "pane" both
# hold it, and "orca_pid" the pid of the login process of the tab. Every orca call goes through
# orca_term.py of this folder. A step that gives several values prints them on one line, split by
# the unit separator (0x1f), in the order of the step of the same name in transport/tmux/steps.sh.
#
# Three handlings are here only, because only Orca fails that way (reference/transport/orca.md):
# - no terminal opened: term_open says so in one line and fails; nothing is started;
# - a send that Orca refuses: term_type prints the reason and succeeds, so the caller can hold the
#   line (the note watcher) or stop with one line (runner.sh); term_enter prints a refused
#   second Enter in one line and succeeds, and the line counts as typed;
# - heal: term_heal and term_live find each terminal of the registry again by its tab title,
#   after an Orca restart gave it a new handle; each step on a handle does the same when Orca no
#   longer knows the handle, and runs again on the new one (orca_term.py: a handle that changes,
#   as Orca 1.4.286 gives some tabs a new handle at each `orca terminal list` call).
#
# Env (tests): EXPEDITION_ORCA_CMD (the orca command); REGISTRY, else EXPEDITION_REGISTRY, else
# ~/.claude/expedition-runners.json (the registry, for the pid of an entry).

ORCA_STEPS="${BASH_SOURCE[0]%/*}"

# Every Orca call goes through orca_term.py, to the orca command or to $EXPEDITION_ORCA_CMD in tests.
# The registry goes with it: a step on a handle that Orca no longer knows heals that registry.
ot() {
  EXPEDITION_REGISTRY="${REGISTRY:-${EXPEDITION_REGISTRY:-$HOME/.claude/expedition-runners.json}}" \
    python3 -I "$ORCA_STEPS/orca_term.py" "$@"
}

# term_inside: the caller is inside an Orca terminal.
term_inside() {
  [ -n "${ORCA_TERMINAL_HANDLE:-}" ]
}

# term_caller_pane: the handle of the calling terminal (the default pane of runner.sh adopt).
term_caller_pane() {
  printf '%s\n' "${ORCA_TERMINAL_HANDLE:-}"
}

# term_caller: the window and the pane (both the handle of the calling terminal), the folder of the
# program it runs, and the pid of its login process.
term_caller() {
  local info handle pid folder
  info="$(ot self)" || return
  handle="${info%%$'\t'*}"; info="${info#*$'\t'}"
  pid="${info%%$'\t'*}"; folder="${info#*$'\t'}"
  printf '%s\037%s\037%s\037%s\n' "$handle" "$handle" "$folder" "$pid"
}

# term_open <name> <folder> <command line> [resumed]: a new tab titled <name> in the Orca
# workspace of the caller, running the command line (which holds the cd into <folder>); its
# handle two times and the pid of its login process. The tab of the registry entry <name> is
# closed first when its program has ended and Orca still shows the tab (connected false, orphaned
# false); a tab in which a session still runs is kept. No tab opened: one line "<name>: no Orca terminal opened; nothing started"
# ("nothing resumed" with the fourth argument) and exit 1. The fifth argument ("inline") is for
# another tool; this step takes it and does nothing with it.
term_open() {
  local target="" pid=""
  ot retire "${REGISTRY:-${EXPEDITION_REGISTRY:-$HOME/.claude/expedition-runners.json}}" "$1" >/dev/null 2>&1 || true
  read -r target pid < <(ot create "$(ot worktree)" "$1" "$3") || true
  if [ -z "$target" ]; then
    echo "error: $1: no Orca terminal opened; nothing ${4:-started}" >&2
    return 1
  fi
  printf '%s\037%s\037%s\n' "$target" "$target" "$pid"
}

window_alive() {
  local target="$1"
  [ -n "$target" ] || return 1
  ot alive "$target"
}

# pane_typable <handle>: the terminal is connected and writable, and its foreground program is
# not a shell (orca_term.py typable: the entry's login pid, "orca_pid").
pane_typable() {
  ot typable "$1" "${REGISTRY:-${EXPEDITION_REGISTRY:-$HOME/.claude/expedition-runners.json}}"
}

# term_entry_pane <recorded handle> <window>: the recorded terminal when Orca still knows it; for
# an older entry without one, the terminal of its window field (a tab has one pane).
term_entry_pane() {
  local pane="${1:-$2}"
  if [ -n "$pane" ] && ot exists "$pane"; then echo "$pane"; fi
  return 0
}

# term_pane_exists <handle>: Orca knows the terminal.
term_pane_exists() {
  ot exists "$1"
}

# term_pane <handle>: the window and the pane (both the handle), and the pid of its login process
# ("" when it is not found).
term_pane() {
  local info
  info="$(ot login "$1")" || info=""
  printf '%s\037%s\037%s\n' "$1" "$1" "${info%%$'\t'*}"
}

# term_pane_folder <handle>: the folder of the program the terminal runs, from its login pid;
# the folder of the caller when Orca cannot give it (reference/transport/orca.md).
term_pane_folder() {
  local info folder=""
  info="$(ot login "$1")" && folder="${info#*$'\t'}"
  [ -n "$folder" ] || folder="$(pwd)"
  printf '%s\n' "$folder"
}

# term_type <handle> <text> [seconds]: a text of one line and Enter in one orca terminal send; a
# text of several lines goes in as one paste and then one Enter (orca_term.py paste), so that a
# line break does not send it (D70). While Orca
# answers agent_prompt_blocked (a dialog is open in the tab, as in a new tab), the send is tried
# again once a second for up to [seconds] (runner.sh: EXPEDITION_SEND_READY, the time it waits
# for the input box; the note watcher: 0, it tries the note again at its next poll). A person
# answers such a dialog: no key is sent to close it. A send Orca refuses: one line with the reason
# on stdout, exit 0, nothing typed.
term_type() {
  local wait="${3:-0}" end err op=send
  [ "${2%%$'\n'*}" = "$2" ] || op=paste
  [[ "$wait" =~ ^[0-9]+$ ]] || wait=0
  end=$((SECONDS + wait))
  while :; do
    err="$(ot "$op" "$1" "$2" 2>&1 >/dev/null)" && return 0
    case "$err" in
      # A person needs seconds to answer the dialog; one orca call a second costs nothing.
      *agent_prompt_blocked*) if [ "$SECONDS" -lt "$end" ]; then sleep 1; continue; fi ;;
    esac
    break
  done
  printf '%s\n' "${err:-orca terminal send to $1 failed}"
}

# term_enter <handle>: one Enter. Refused: one line on stdout, exit 0: the text went into the tab
# already, so the line counts as typed and is not typed again (runner.sh shows the line on stderr,
# the note watcher writes it to its log).
term_enter() {
  local err
  err="$(ot enter "$1" 2>&1 >/dev/null)" \
    || printf '%s: the second Enter was refused (%s); the line counts as typed\n' "$1" "${err:-orca terminal send failed}"
  return 0
}

# term_screen <handle>: the rendered screen, one line per row.
term_screen() {
  ot screen "$1"
}

# term_close <handle>: close the terminal.
term_close() {
  ot close "$1"
}

# term_rename <handle> <name>: set the tab title.
term_rename() {
  ot rename "$1" "$2"
}

# term_live: every connected Orca terminal handle, one per line, after stale handles in the
# registry follow their terminals (heal). live with the registry heals again when a handle of the
# registry is not in its list, and then prints the list of that heal: the handle in the registry is
# among the handles printed, also for a tab that gets a new handle at each list call.
term_live() {
  ot heal "${REGISTRY:-${EXPEDITION_REGISTRY:-$HOME/.claude/expedition-runners.json}}" >/dev/null 2>&1 || true
  ot live "${REGISTRY:-${EXPEDITION_REGISTRY:-$HOME/.claude/expedition-runners.json}}" 2>/dev/null || true
}

# term_heal <registry>: each entry follows its terminal (orca_term.py heal).
term_heal() {
  ot heal "$1"
}

# term_text <key>: a text that names the tool (keys: transport/tmux/steps.sh term_text).
term_text() {
  case "$1" in
    run_elsewhere) echo "Not inside an Orca terminal. Run this in a terminal of its own:" ;;
    not_inside) echo "not inside an Orca terminal" ;;
    no_window) echo "no Orca terminal" ;;
  esac
}
