# Transport diff: expedition -> expedition-orca

Each copied file against `skills/expedition/scripts/run/<file>` of the skills repo at `BASE` (`diff -u`). Every hunk replaces a tmux call, tmux env (`TMUX`, `TMUX_PANE`, `EXPEDITION_TMUX_SOCKET`), a pane or window id, or a path so that sibling scripts resolve to expedition. New file: `scripts/run/orca_term.py` (all `orca` CLI calls, the stale-handle re-find, the foreground-program check).

Registry: same file and fields. `tmux` and `pane` hold the Orca terminal handle; one new field, `orca_pid` (login pid of the tab).

## runner.sh

1. Header: tmux window of the lead's tmux session -> Orca terminal tab of the lead's Orca workspace.
2. Usage comment of adopt: `$TMUX_PANE` -> `$ORCA_TERMINAL_HANDLE`.
3. Env comment: `EXPEDITION_TMUX_SOCKET` (tmux -L) -> `EXPEDITION_ORCA_CMD` (test seam).
4. Paths: `SKILL_DIR` now names expedition (templates, other scripts); `ORCA_RUN` names this folder; the watcher is the Orca copy. `tmux()` wrapper -> `ot()` (orca_term.py); new `pane_pid` (login pid of the calling terminal, for `adopt`).
5. `window_alive`: `tmux list-windows` -> `orca terminal show` connected. `pane_typable`: `#{pane_dead} #{pane_current_command}` -> connected, writable, foreground program of the login pid not a shell. `entry_pane`: `display-message`/`list-panes` -> the handle, when Orca knows it.
6. `type_into`: `send-keys -l` + pause + `Enter` -> one `orca terminal send --text --enter`.
7. `next_runner_name`: name.py of this folder (the Orca copy).
8. `record_lead`: `$TMUX`/`$TMUX_PANE` + `display-message` (window, pane, `pane_current_path`) -> `$ORCA_TERMINAL_HANDLE` and `orca_term.py self` (handle, login pid, the claude process's folder by lsof).
9. `cmd_start`: the runner line also exports `EXPEDITION_RUNNER_SH` (the Orca runner.sh); not-in-tmux -> not-in-an-Orca-terminal text; `tmux new-window -d -n <name> -c <cwd>` -> `orca terminal create --worktree <caller's workspace> --title <name> --command <same line>`; an exited old tab of the entry is closed first (tmux removed a dead window itself); registry gets the handle in `tmux` and `pane`, and `orca_pid`.
10. `cmd_stop`: `tmux kill-window` -> `orca terminal close`.
11. `cmd_fork`: name.py of this folder.
12. `cmd_fork`: same as `cmd_start` (export, text, create, close of the exited tab, registry fields).
13. `cmd_resume`: reason `not inside tmux` -> `not inside an Orca terminal`.
14. `cmd_resume` of a dead fork: `tmux new-window` -> `orca terminal create`; registry `tmux`, `pane`, `orca_pid`.
15. `cmd_adopt` comment and default pane: `$TMUX_PANE` -> `$ORCA_TERMINAL_HANDLE`.
16. `cmd_adopt`, session already registered: `display-message` -> the handle; `orca_pid` when it is the calling terminal.
17. `cmd_adopt`, new entry: window, pane and `pane_current_path` -> handle, login pid and claude folder (calling terminal only; another terminal keeps the caller's folder, as with no pane); `tmux rename-window` -> `orca terminal rename`; `no tmux window` -> `no Orca terminal`.
18. `input_box`/`box_shown`: `tmux capture-pane -p` -> `orca terminal read --screen`.
19. `type_line` re-Enter: `send-keys Enter` -> `orca terminal send --enter`.
20. `start_prompt`: `$TMUX` -> `$ORCA_TERMINAL_HANDLE`.
21. `cmd_send` LEAD check: name.py of this folder.
22. Dispatch: before each command that reads windows, `orca_term.py heal` moves entries with a stale handle (Orca restart) to the terminal in the tab titled with their name (no tmux counterpart: tmux targets do not go stale).

```diff
--- expedition/scripts/run/runner.sh
+++ expedition-orca/scripts/run/runner.sh
@@ -1,6 +1,7 @@
 #!/usr/bin/env bash
-# Runner session for the expedition flow: a second Claude Code session in a tmux window
-# of the lead's own tmux session. It receives "RUN E<n> <release folder> epic <epic file> from <lead>",
+# Runner session for the expedition flow: a second Claude Code session in an Orca terminal tab
+# of the lead's own Orca workspace (expedition-orca: the transport of expedition's runner.sh,
+# tmux, replaced by the orca CLI through orca_term.py). It receives "RUN E<n> <release folder> epic <epic file> from <lead>",
 # typed into its window by "send", and replies "DONE ..." or "BLOCKED ..." by SendMessage
 # (reference/run.md).
 #
@@ -25,7 +26,7 @@
 #        runner.sh adopt <release> [--uuid UUID] [--pane PANE] [--replaces <name>]
 #                                                register a claude session that is already running
 #                                                (default: the calling session, $CLAUDE_CODE_SESSION_ID
-#                                                in $TMUX_PANE) as the next runner name (Names below),
+#                                                in $ORCA_TERMINAL_HANDLE) as the next runner name (Names below),
 #                                                with its own uuid; --replaces marks the entry it
 #                                                takes over stopped. Never copy a registry entry by hand
 #
@@ -94,7 +95,7 @@
 # replaces the file by rename. A put that would give a session uuid to a second entry that is not
 # stopped is refused (exit 4): one session is one entry. Env overrides (tests): EXPEDITION_REGISTRY,
 # EXPEDITION_STATE_DIR, EXPEDITION_PROJECTS (session transcripts, default ~/.claude/projects),
-# EXPEDITION_CLAUDE (the claude command), EXPEDITION_TMUX_SOCKET (tmux -L <socket>). Status files:
+# EXPEDITION_CLAUDE (the claude command), EXPEDITION_ORCA_CMD (the orca command). Status files:
 # ~/.claude/expedition-runners/<name>.status, written by the hooks in
 # templates/runner-settings.json ("idle" on Stop, "busy" on UserPromptSubmit); the hooks find
 # the name in EXPEDITION_RUNNER, exported here before exec.
@@ -102,21 +103,29 @@
 # $EXPEDITION_FORK_MODEL, else fable. Forks are registry entries of kind "fork", no status file.
 set -euo pipefail
 
-SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
+# The expedition skill (templates, every script not replaced here); this folder holds the Orca
+# copies of runner.sh, nudge-watch.sh and name.py, and orca_term.py.
+SKILL_DIR="${EXPEDITION_SKILL_DIR:-$HOME/.claude/skills/expedition}"
+ORCA_RUN="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
 REGISTRY="${EXPEDITION_REGISTRY:-$HOME/.claude/expedition-runners.json}"
 STATE_DIR="${EXPEDITION_STATE_DIR:-$HOME/.claude/expedition-runners}"
 SETTINGS="$SKILL_DIR/templates/runner-settings.json"
 BRIEF_TEMPLATE="$SKILL_DIR/templates/runner-brief.md"
-WATCHER="$SKILL_DIR/scripts/run/nudge-watch.sh"
+WATCHER="$ORCA_RUN/nudge-watch.sh"
 WATCH_PID="$STATE_DIR/nudge-watch.pid"
 PROJECTS="${EXPEDITION_PROJECTS:-$HOME/.claude/projects}"
 CLAUDE_BIN="${EXPEDITION_CLAUDE:-claude}"
 # Set by resume "<window name>" of a runner entry (D30): the entry cmd_start resumes.
 RESUME_NAME=""
 
-# Every tmux call goes to the default server, or to "tmux -L $EXPEDITION_TMUX_SOCKET" in tests.
-tmux() {
-  if [ -n "${EXPEDITION_TMUX_SOCKET:-}" ]; then command tmux -L "$EXPEDITION_TMUX_SOCKET" "$@"; else command tmux "$@"; fi
+# Every Orca call goes through orca_term.py, to the orca command or to $EXPEDITION_ORCA_CMD in
+# tests. A window and its pane are one Orca terminal handle (fields "tmux" and "pane").
+ot() { python3 -I "$ORCA_RUN/orca_term.py" "$@"; }
+
+# pane_pid <handle>: the login pid of the calling terminal when the handle is its own, else "".
+pane_pid() {
+  [ -n "$1" ] && [ "$1" = "${ORCA_TERMINAL_HANDLE:-}" ] || return 0
+  ot self | cut -f2
 }
 
 # transcript_exists <uuid>: a session transcript <projects>/<project folder>/<uuid>.jsonl exists,
@@ -263,35 +272,23 @@
 window_alive() {
   local target="$1"
   [ -n "$target" ] || return 1
-  command -v tmux >/dev/null 2>&1 || return 1
-  tmux list-windows -a -F '#{session_name}:#{window_id}' 2>/dev/null | grep -qxF "$target"
+  ot alive "$target"
 }
 
-# pane_typable <pane id>: the pane exists, is not dead, and its foreground program is not a shell.
+# pane_typable <pane id>: the terminal is connected and writable, and its foreground program is
+# not a shell (orca_term.py typable: the entry's login pid, "orca_pid").
 pane_typable() {
-  local info
-  info="$(tmux display-message -p -t "$1" '#{pane_dead} #{pane_current_command}' 2>/dev/null)" || return 1
-  case "$info" in
-    "0 "*) ;;
-    *) return 1 ;;
-  esac
-  case "${info#0 }" in
-    ""|zsh|-zsh|bash|-bash|sh|-sh|fish|-fish|dash|-dash|ksh|-ksh|tcsh|-tcsh) return 1 ;;
-  esac
-  return 0
+  ot typable "$1" "$REGISTRY"
 }
 
-# entry_pane <name>: the entry's recorded pane when it still exists; for an older entry without
-# one, the pane of its window running claude (claude, node, or the version-named binary).
+# entry_pane <name>: the entry's recorded terminal when it still exists; for an older entry
+# without one, the terminal of its window field.
 entry_pane() {
   local pane
   pane="$(reg field "$1" pane)"
-  if [ -n "$pane" ]; then
-    tmux display-message -p -t "$pane" '#{pane_id}' 2>/dev/null || true
-    return 0
-  fi
-  tmux list-panes -t "$(reg field "$1" tmux)" -F '#{pane_id} #{pane_current_command}' 2>/dev/null \
-    | awk '$2 == "claude" || $2 == "node" || $2 ~ /^[0-9]+\.[0-9]+\.[0-9]+$/ { print $1; exit }'
+  [ -n "$pane" ] || pane="$(reg field "$1" tmux)"
+  if [ -n "$pane" ] && ot exists "$pane"; then echo "$pane"; fi
+  return 0
 }
 
 # type_into <name> <line>: type the line into the entry's pane and submit it, or fail with one
@@ -301,9 +298,7 @@
   pane="$(entry_pane "$1")"
   [ -n "$pane" ] || die "$1: no claude pane found in its window; nothing typed"
   pane_typable "$pane" || die "$1: pane $pane is not running claude (a shell or gone); nothing typed"
-  tmux send-keys -t "$pane" -l -- "$2"
-  sleep 0.3  # tmux needs a moment to draw the typed text before Enter; less and the line is sent cut
-  tmux send-keys -t "$pane" Enter
+  ot send "$pane" "$2"  # the text and Enter in one orca terminal send
   TYPED_PANE="$pane"
 }
 
@@ -327,7 +322,7 @@
 }
 
 next_runner_name() {
-  python3 -I "$SKILL_DIR/scripts/run/name.py" "$1" runner --cwd "${2:-$PWD}"
+  python3 -I "$ORCA_RUN/name.py" "$1" runner --cwd "${2:-$PWD}"
 }
 
 # resolve_name <release | window name>: the registry entry a command acts on. A release: its
@@ -344,16 +339,15 @@
   echo "$1"
 }
 
-# record_lead [name] [release]: inside tmux, store the calling window as the lead of the release
+# record_lead [name] [release]: inside an Orca terminal, store the calling window as the lead of the release
 # under registry key "lead" (Lead above), with the folder of the calling pane as "cwd"; an empty
 # name keeps the recorded one of the release.
 record_lead() {
-  [ -n "${TMUX:-}" ] || return 0
+  [ -n "${ORCA_TERMINAL_HANDLE:-}" ] || return 0
   [ -z "${EXPEDITION_RUNNER:-}" ] || return 0
-  local target pane folder name="${1:-}" release="${2:-}"
-  target="$(tmux display-message -p -t "${TMUX_PANE:-}" '#{session_name}:#{window_id}')"
-  pane="$(tmux display-message -p -t "${TMUX_PANE:-}" '#{pane_id}')"
-  folder="$(tmux display-message -p -t "${TMUX_PANE:-}" '#{pane_current_path}')"
+  local target pane folder pid name="${1:-}" release="${2:-}"
+  IFS=$'\t' read -r target pid folder <<< "$(ot self)"
+  pane="$target"
   reg lead "$release" "$name" "$(python3 -I -c 'import json,sys; print(json.dumps({"tmux": sys.argv[1], "pane": sys.argv[3], "session": sys.argv[2], "cwd": sys.argv[4]}))' "$target" "${CLAUDE_CODE_SESSION_ID:-}" "$pane" "$folder")"
 }
 
@@ -516,21 +510,23 @@
   typed="$(start_prompt "$prompt")" || cmd+=("$prompt")
 
   local line
-  line="export EXPEDITION_RUNNER=$(printf '%q' "${name// /-}"); cd $(printf '%q' "$cwd") && exec$(printf ' %q' "${cmd[@]}")"
+  line="export EXPEDITION_RUNNER=$(printf '%q' "${name// /-}") EXPEDITION_RUNNER_SH=$(printf '%q' "$ORCA_RUN/runner.sh"); cd $(printf '%q' "$cwd") && exec$(printf ' %q' "${cmd[@]}")"
 
-  if [ -z "${TMUX:-}" ]; then
-    echo "Not inside tmux. Run this in a terminal of its own:"
+  if [ -z "${ORCA_TERMINAL_HANDLE:-}" ]; then
+    echo "Not inside an Orca terminal. Run this in a terminal of its own:"
     echo "$line"
     exit 0
   fi
 
   [ -z "$typed" ] || check_waits
-  local session
-  session="$(tmux display-message -p '#{session_name}')"
-  local pane
-  read -r target pane < <(tmux new-window -d -P -F '#{session_name}:#{window_id} #{pane_id}' -t "$session:" -n "$name" -c "$cwd" "$line")
+  # The exited tab of a dead entry goes first (tmux closed a window whose command ended).
+  if [[ "$target" == term_* ]] && ot exists "$target"; then ot close "$target" >/dev/null || true; fi
+  local pane pid
+  read -r target pid < <(ot create "$(ot worktree)" "$name" "$line") || true
+  [ -n "$target" ] || die "$name: no Orca terminal opened; nothing started"
+  pane="$target"
   printf 'busy' > "$(file_of "$name").status"
-  reg put "$name" "$(python3 -I -c 'import json,sys,datetime; print(json.dumps({"name": sys.argv[1], "kind": "runner", "uuid": sys.argv[2], "tmux": sys.argv[3], "pane": sys.argv[6], "cwd": sys.argv[4], "release": sys.argv[5], "started": datetime.datetime.now().isoformat(timespec="seconds"), "state": "running"}))' "$name" "$uuid" "$target" "$cwd" "$release" "$pane")"
+  reg put "$name" "$(python3 -I -c 'import json,sys,datetime; print(json.dumps({"name": sys.argv[1], "kind": "runner", "uuid": sys.argv[2], "tmux": sys.argv[3], "pane": sys.argv[6], "orca_pid": sys.argv[7], "cwd": sys.argv[4], "release": sys.argv[5], "started": datetime.datetime.now().isoformat(timespec="seconds"), "state": "running"}))' "$name" "$uuid" "$target" "$cwd" "$release" "$pane" "$pid")"
   [ -z "$typed" ] || type_start "$name" "$typed"
   if [ "$resume" = 1 ]; then
     echo "$name resumed in $target (session $uuid)"
@@ -573,7 +569,7 @@
   [ -n "$(reg field "$name" state)" ] || die "no registry entry for $name"
   target="$(reg field "$name" tmux)"
   if window_alive "$target"; then
-    tmux kill-window -t "$target"
+    ot close "$target"
   fi
   reg put "$name" '{"state": "stopped"}'
   if [ "$(reg field "$name" kind)" != fork ]; then
@@ -611,7 +607,7 @@
   # Window name (D28): "<code>-<release>-E<n>" (scripts/run/name.py); a live or resumable entry
   # of the older form "<release> specs E<n>" keeps its name.
   if [ -z "$(reg field "$name" uuid)" ] || [ "$(reg field "$name" state)" = stopped ]; then
-    name="$(python3 -I "$SKILL_DIR/scripts/run/name.py" "$release" "$epic" --cwd "$cwd")"
+    name="$(python3 -I "$ORCA_RUN/name.py" "$release" "$epic" --cwd "$cwd")"
   fi
   uuid="$(reg field "$name" uuid)"
   if [ -n "$uuid" ] && [ "$(reg field "$name" state)" != stopped ]; then
@@ -643,16 +639,20 @@
   local typed
   typed="$(start_prompt "$prompt")" || cmd+=("$prompt")
   local line
-  line="cd $(printf '%q' "$cwd") && exec$(printf ' %q' "${cmd[@]}")"
-  if [ -z "${TMUX:-}" ]; then
-    echo "Not inside tmux. Run this in a terminal of its own:"
+  line="export EXPEDITION_RUNNER_SH=$(printf '%q' "$ORCA_RUN/runner.sh"); cd $(printf '%q' "$cwd") && exec$(printf ' %q' "${cmd[@]}")"
+  if [ -z "${ORCA_TERMINAL_HANDLE:-}" ]; then
+    echo "Not inside an Orca terminal. Run this in a terminal of its own:"
     echo "$line"
     exit 0
   fi
   [ -z "$typed" ] || check_waits
-  local pane
-  read -r target pane < <(tmux new-window -d -P -F '#{session_name}:#{window_id} #{pane_id}' -t "$(tmux display-message -p '#{session_name}'):" -n "$name" -c "$cwd" "$line")
-  reg put "$name" "$(python3 -I -c 'import json,sys,datetime; print(json.dumps({"name": sys.argv[1], "kind": "fork", "uuid": sys.argv[6], "parent": sys.argv[2], "tmux": sys.argv[3], "pane": sys.argv[7], "cwd": sys.argv[4], "release": sys.argv[5], "started": datetime.datetime.now().isoformat(timespec="seconds"), "state": "running"}))' "$name" "$parent" "$target" "$cwd" "$release" "$uuid" "$pane")"
+  target="$(reg field "$name" tmux)"
+  if [[ "$target" == term_* ]] && ot exists "$target"; then ot close "$target" >/dev/null || true; fi
+  local pane pid
+  read -r target pid < <(ot create "$(ot worktree)" "$name" "$line") || true
+  [ -n "$target" ] || die "$name: no Orca terminal opened; nothing started"
+  pane="$target"
+  reg put "$name" "$(python3 -I -c 'import json,sys,datetime; print(json.dumps({"name": sys.argv[1], "kind": "fork", "uuid": sys.argv[6], "parent": sys.argv[2], "tmux": sys.argv[3], "pane": sys.argv[7], "orca_pid": sys.argv[8], "cwd": sys.argv[4], "release": sys.argv[5], "started": datetime.datetime.now().isoformat(timespec="seconds"), "state": "running"}))' "$name" "$parent" "$target" "$cwd" "$release" "$uuid" "$pane" "$pid")"
   [ -z "$typed" ] || type_start "$name" "$typed"
   if [ "$resume" = 1 ]; then
     echo "$name resumed in $target (session $uuid, model $model)"
@@ -709,7 +709,7 @@
     local typed=""
     if [ "$state" = stopped ]; then why="the entry is stopped"
     elif ! transcript_exists "$uuid"; then why="no transcript $uuid.jsonl under $PROJECTS"
-    elif [ -z "${TMUX:-}" ]; then why="not inside tmux"
+    elif [ -z "${ORCA_TERMINAL_HANDLE:-}" ]; then why="not inside an Orca terminal"
     elif [ ! -d "$cwd" ]; then why="its folder $cwd is gone"
     fi
     if [ -n "$why" ]; then
@@ -720,8 +720,12 @@
     fi
     typed="$(start_prompt "resume")" || cmd+=("resume")
     [ -z "$typed" ] || check_waits
-    read -r target pane < <(tmux new-window -d -P -F '#{session_name}:#{window_id} #{pane_id}' -t "$(tmux display-message -p '#{session_name}'):" -n "$name" -c "$cwd" "cd $(printf '%q' "$cwd") && exec$(printf ' %q' "${cmd[@]}")")
-    reg put "$name" "$(python3 -I -c 'import json,sys; print(json.dumps({"tmux": sys.argv[1], "pane": sys.argv[2], "state": "running"}))' "$target" "$pane")"
+    if [[ "$target" == term_* ]] && ot exists "$target"; then ot close "$target" >/dev/null || true; fi
+    local pid
+    read -r target pid < <(ot create "$(ot worktree)" "$name" "export EXPEDITION_RUNNER_SH=$(printf '%q' "$ORCA_RUN/runner.sh"); cd $(printf '%q' "$cwd") && exec$(printf ' %q' "${cmd[@]}")") || true
+    [ -n "$target" ] || die "$name: no Orca terminal opened; nothing resumed"
+    pane="$target"
+    reg put "$name" "$(python3 -I -c 'import json,sys; print(json.dumps({"tmux": sys.argv[1], "pane": sys.argv[2], "orca_pid": sys.argv[3], "state": "running"}))' "$target" "$pane" "$pid")"
     [ -z "$typed" ] || type_start "$name" "$typed"
     echo "$name resumed in $target (session $uuid)"
   fi
@@ -732,12 +736,12 @@
 # its own entry under the next unused runner name (Names above; "Exp-2.1-R3" after "Exp-2.1-R2",
 # "Exp-2.1-R4" after "v2.1.x runner3"), with its own session uuid, its pane
 # and window and the pane's folder; the window is renamed to that name and the brief file written.
-# Defaults: the calling session ($CLAUDE_CODE_SESSION_ID, $TMUX_PANE). --replaces marks the entry
+# Defaults: the calling session ($CLAUDE_CODE_SESSION_ID, $ORCA_TERMINAL_HANDLE). --replaces marks the entry
 # it takes over stopped (its window is left alone). Refuses a uuid with no transcript, and a uuid
 # another entry that is not stopped holds. The session keeps the settings it started with, so its
 # busy or idle status file is written only when it was started with templates/runner-settings.json.
 cmd_adopt() {
-  local release="" uuid="${CLAUDE_CODE_SESSION_ID:-}" pane="${TMUX_PANE:-}" replaces=""
+  local release="" uuid="${CLAUDE_CODE_SESSION_ID:-}" pane="${ORCA_TERMINAL_HANDLE:-}" replaces=""
   while [ $# -gt 0 ]; do
     case "$1" in
       --uuid) [ $# -ge 2 ] || usage; uuid="$2"; shift 2 ;;
@@ -755,12 +759,12 @@
   held="$(reg uuid "$uuid")"
   if [ -n "$held" ]; then
     # The session moved to another window (a restart with claude --resume): the entry follows it.
-    if [ -n "$pane" ] && tmux display-message -p -t "$pane" '#{pane_id}' >/dev/null 2>&1; then
+    if [ -n "$pane" ] && ot exists "$pane"; then
       local now_target now_pane
-      now_target="$(tmux display-message -p -t "$pane" '#{session_name}:#{window_id}')"
-      now_pane="$(tmux display-message -p -t "$pane" '#{pane_id}')"
+      now_target="$pane"
+      now_pane="$pane"
       if [ "$now_target" != "$(reg field "$held" tmux)" ] || [ "$now_pane" != "$(reg field "$held" pane)" ]; then
-        reg put "$held" "$(python3 -I -c 'import json,sys; print(json.dumps({"tmux": sys.argv[1], "pane": sys.argv[2], "state": "running"}))' "$now_target" "$now_pane")"
+        reg put "$held" "$(python3 -I -c 'import json,sys; print(json.dumps({"tmux": sys.argv[1], "pane": sys.argv[2], "orca_pid": sys.argv[3], "state": "running"}))' "$now_target" "$now_pane" "$(pane_pid "$now_pane")")"
         echo "session $uuid is the registry entry '$held': window updated to $now_target"
         return 0
       fi
@@ -771,20 +775,25 @@
   [ -z "$replaces" ] || [ -n "$(reg field "$replaces" uuid)" ] || die "no registry entry for $replaces"
   local name target="" cwd
   cwd="$(pwd)"
-  if [ -n "$pane" ] && tmux display-message -p -t "$pane" '#{pane_id}' >/dev/null 2>&1; then
-    target="$(tmux display-message -p -t "$pane" '#{session_name}:#{window_id}')"
-    pane="$(tmux display-message -p -t "$pane" '#{pane_id}')"
-    cwd="$(tmux display-message -p -t "$pane" '#{pane_current_path}')"
+  local pid=""
+  if [ -n "$pane" ] && ot exists "$pane"; then
+    target="$pane"
+    if [ "$pane" = "${ORCA_TERMINAL_HANDLE:-}" ]; then
+      # The calling terminal: its login pid and the folder of its claude session.
+      local self_cwd
+      IFS=$'\t' read -r _ pid self_cwd <<< "$(ot self)"
+      [ -z "$self_cwd" ] || cwd="$self_cwd"
+    fi
   else
     pane=""
   fi
   name="$(next_runner_name "$release" "$cwd")"
-  [ -z "$target" ] || tmux rename-window -t "$target" "$name"
+  [ -z "$target" ] || ot rename "$target" "$name"
   mkdir -p "$STATE_DIR"
   sed -e "s|{{release}}|$release|g" -e "s|{{name}}|$name|g" -e "s|{{brief}}|$(file_of "$name").brief.md|g" "$BRIEF_TEMPLATE" > "$(file_of "$name").brief.md"
-  reg put "$name" "$(python3 -I -c 'import json,sys,datetime; print(json.dumps({"name": sys.argv[1], "uuid": sys.argv[2], "tmux": sys.argv[3], "pane": sys.argv[4], "cwd": sys.argv[5], "release": sys.argv[6], "started": datetime.datetime.now().isoformat(timespec="seconds"), "state": "running"}))' "$name" "$uuid" "$target" "$pane" "$cwd" "$release")"
+  reg put "$name" "$(python3 -I -c 'import json,sys,datetime; print(json.dumps({"name": sys.argv[1], "uuid": sys.argv[2], "tmux": sys.argv[3], "pane": sys.argv[4], "orca_pid": sys.argv[7], "cwd": sys.argv[5], "release": sys.argv[6], "started": datetime.datetime.now().isoformat(timespec="seconds"), "state": "running"}))' "$name" "$uuid" "$target" "$pane" "$cwd" "$release" "$pid")"
   [ -z "$replaces" ] || reg put "$replaces" '{"state": "stopped"}'
-  echo "$name registered: session $uuid in ${target:-no tmux window}${replaces:+, $replaces marked stopped}"
+  echo "$name registered: session $uuid in ${target:-no Orca terminal}${replaces:+, $replaces marked stopped}"
 }
 
 # send --confirm waits (D19 asks for short waits; a test sets them through the environment):
@@ -802,13 +811,13 @@
 
 # input_box <pane>: the input box is the text between the last two rule lines of the pane.
 input_box() {
-  tmux capture-pane -p -t "$1" \
+  ot screen "$1" \
     | awk '/^[[:space:]]*─/ { n++; box[n] = buf; buf = ""; next } { buf = buf $0 } END { print box[n] }'
 }
 
 # box_shown <pane>: the pane shows the input box, two rule lines or more.
 box_shown() {
-  [ "$(tmux capture-pane -p -t "$1" 2>/dev/null | grep -c '^[[:space:]]*─')" -ge 2 ]
+  [ "$(ot screen "$1" 2>/dev/null | grep -c '^[[:space:]]*─')" -ge 2 ]
 }
 
 # wait_ready <name> [<what to do>]: wait up to SEND_READY seconds until the entry's pane runs claude
@@ -875,7 +884,7 @@
   type_into "$1" "$2"
   sleep 1
   if input_box "$TYPED_PANE" | grep -qF -- "${2:0:40}" && pane_typable "$TYPED_PANE"; then
-    tmux send-keys -t "$TYPED_PANE" Enter
+    ot enter "$TYPED_PANE"
   fi
 }
 
@@ -901,9 +910,9 @@
 VOICE="${EXPEDITION_VOICE-/caveman:ultracave}"
 
 # start_prompt <prompt>: print the prompt and succeed when it is to be typed after the voice line
-# (inside tmux, a voice line set); fail when it goes on the claude command line.
+# (inside an Orca terminal, a voice line set); fail when it goes on the claude command line.
 start_prompt() {
-  [ -n "${TMUX:-}" ] && [ -n "$VOICE" ] || return 1
+  [ -n "${ORCA_TERMINAL_HANDLE:-}" ] && [ -n "$VOICE" ] || return 1
   printf '%s' "$1"
 }
 
@@ -946,7 +955,7 @@
   lead_name="$(sed -nE 's/^LEAD (.+)$/\1/p' <<< "$2")"
   if [ -n "$lead_name" ] && [ -n "${CLAUDE_CODE_SESSION_ID:-}" ]; then
     [ -n "$release" ] || die "$name has no release in the registry; nothing typed. Send the LEAD line to the release: runner.sh send <release> \"$2\""
-    python3 -I "$SKILL_DIR/scripts/run/name.py" "$release" lead --check "$lead_name" || exit 1
+    python3 -I "$ORCA_RUN/name.py" "$release" lead --check "$lead_name" || exit 1
   fi
   # The lead name: --from, else the "from <name>" that ends a RUN or HELLO line, else the name
   # of a "LEAD <name>" line. A LEAD line from outside a Claude session stores no lead entry.
@@ -982,7 +991,11 @@
 sub=""
 [ $# -ge 1 ] || usage
 sub="$1"; shift
+# Handles go stale after an Orca restart: each entry follows its terminal (orca_term.py heal).
 case "$sub" in
+  start|list|stop|send|resume|fork|adopt) ot heal "$REGISTRY" >/dev/null 2>&1 || true ;;
+esac
+case "$sub" in
   start) cmd_start "$@" ;;
   list) [ $# -le 1 ] || usage; cmd_list "${1:-}" ;;
   stop) cmd_stop "$@" ;;
```

## nudge-watch.sh

1. Env comment: `EXPEDITION_TMUX_SOCKET` -> `EXPEDITION_ORCA_CMD`.
2. Paths: `check.py` and `scripts/` are expedition's (were siblings); `ORCA_RUN` names this folder; `tmux()` -> `ot()`.
3. `window_alive`, `pane_typable`, `entry_pane`: as in runner.sh. `type_line`: `send-keys` -> `orca terminal send --enter`, `capture-pane` -> `read --screen`, re-Enter -> `send --enter`; a refused send returns 1 (tmux under `set -e` ended the watcher). `live_windows`: `tmux list-windows` -> connected handles, after `heal`.
4. `resume_check`: a refused send types nothing and is not recorded as typed.
5. Live page job: the path of orca_term.py as a new last argument.
6. Live page job: the `tmux()` helper -> orca_term.py loaded as a module.
7. Live page job: `list-windows`/`list-panes` -> `OT.live()` and `OT.typable()` (same rule: window live, pane runs no shell).
8. Note forwarding: a refused send is not acked, so the note stays held (as for a pane that runs a shell).

```diff
--- expedition/scripts/run/nudge-watch.sh
+++ expedition-orca/scripts/run/nudge-watch.sh
@@ -75,7 +75,8 @@
 # Env overrides (tests): NUDGE_STORE, NUDGE_STATE, NUDGE_LOG, NUDGE_REGISTRY (else
 # EXPEDITION_REGISTRY), NUDGE_INTERVAL, NUDGE_RESUME_EVERY, NUDGE_STALE_MINUTES,
 # NUDGE_RESUME_STATE, EXPEDITION_STATE_DIR, EXPEDITION_PROJECTS (default ~/.claude/projects),
-# EXPEDITION_TMUX_SOCKET (tmux -L <socket>), NUDGE_LIVE_EVERY.
+# EXPEDITION_ORCA_CMD (the orca command), NUDGE_LIVE_EVERY. expedition-orca: the transport (tmux
+# in expedition) is Orca terminals through orca_term.py; a window and its pane are one handle.
 # State keeps the seen list, the shown line of each session, the offered (id, turn) pairs, the
 # held notes and the session of each held note ("sources"), so a restart replays nothing; a first
 # run, or a state in the old form ("seen" a number), initialises from the current store without
@@ -93,16 +94,16 @@
 RESUME_EVERY="${NUDGE_RESUME_EVERY:-60}"
 STALE_MINUTES="${NUDGE_STALE_MINUTES:-20}"
 RESUME_STATE="${NUDGE_RESUME_STATE:-$STATE_DIR/resume-watch.json}"
-CHECK="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/check.py"
+# check.py and the other scripts are the expedition skill's; orca_term.py is beside this file.
+ORCA_RUN="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
+CHECK="${EXPEDITION_SKILL_DIR:-$HOME/.claude/skills/expedition}/scripts/run/check.py"
 LIVE_EVERY="${NUDGE_LIVE_EVERY:-10}"
-SCRIPTS="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
+SCRIPTS="${EXPEDITION_SKILL_DIR:-$HOME/.claude/skills/expedition}/scripts"
 OLD_SEEN="$STATE_DIR/nudge-watch.old-formats"
 export EXPEDITION_REGISTRY="$REGISTRY"
 
-# Every tmux call goes to the default server, or to "tmux -L $EXPEDITION_TMUX_SOCKET" in tests.
-tmux() {
-  if [ -n "${EXPEDITION_TMUX_SOCKET:-}" ]; then command tmux -L "$EXPEDITION_TMUX_SOCKET" "$@"; else command tmux "$@"; fi
-}
+# Every Orca call goes through orca_term.py, to the orca command or to $EXPEDITION_ORCA_CMD in tests.
+ot() { python3 -I "$ORCA_RUN/orca_term.py" "$@"; }
 
 mkdir -p "$STATE_DIR" "$(dirname "$STATE")" "$(dirname "$LOG")"
 
@@ -118,51 +119,40 @@
 window_alive() {
   local target="$1"
   [ -n "$target" ] || return 1
-  tmux list-windows -a -F '#{session_name}:#{window_id}' 2>/dev/null | grep -qxF "$target"
+  ot alive "$target"
 }
 
-# pane_typable <pane id>: the pane exists, is not dead, and its foreground program is not a shell.
+# pane_typable <pane id>: the terminal is connected and writable, and its foreground program is
+# not a shell (orca_term.py typable: the entry's login pid, "orca_pid").
 pane_typable() {
-  local info
-  info="$(tmux display-message -p -t "$1" '#{pane_dead} #{pane_current_command}' 2>/dev/null)" || return 1
-  case "$info" in
-    "0 "*) ;;
-    *) return 1 ;;
-  esac
-  case "${info#0 }" in
-    ""|zsh|-zsh|bash|-bash|sh|-sh|fish|-fish|dash|-dash|ksh|-ksh|tcsh|-tcsh) return 1 ;;
-  esac
-  return 0
+  ot typable "$1" "$REGISTRY"
 }
 
-# entry_pane <recorded pane> <window>: the recorded pane when it still exists; for an older entry
-# without one, the window's pane running claude (claude, node, or the version-named binary).
+# entry_pane <recorded pane> <window>: the recorded terminal when it still exists; for an older
+# entry without one, the terminal of its window field.
 entry_pane() {
-  if [ -n "$1" ]; then
-    tmux display-message -p -t "$1" '#{pane_id}' 2>/dev/null || true
-    return 0
-  fi
-  tmux list-panes -t "$2" -F '#{pane_id} #{pane_current_command}' 2>/dev/null \
-    | awk '$2 == "claude" || $2 == "node" || $2 ~ /^[0-9]+\.[0-9]+\.[0-9]+$/ { print $1; exit }'
+  local pane="${1:-$2}"
+  if [ -n "$pane" ] && ot exists "$pane"; then echo "$pane"; fi
+  return 0
 }
 
-# Same method as runner.sh cmd_send: literal text, pause, Enter, re-Enter if still in the box.
+# Same method as runner.sh cmd_send: the text and Enter, re-Enter if still in the box.
 type_line() {
   local target="$1" line="$2"
-  tmux send-keys -t "$target" -l -- "$line"
-  sleep 0.3
-  tmux send-keys -t "$target" Enter
+  ot send "$target" "$line" 2>>"$LOG" || return 1  # refused or failed: nothing typed, the caller holds it
   sleep 1
-  if tmux capture-pane -p -t "$target" \
+  if ot screen "$target" \
       | awk '/^[[:space:]]*─/ { n++; box[n] = buf; buf = ""; next } { buf = buf $0 } END { print box[n] }' \
       | grep -qF -- "${line:0:40}"; then
-    tmux send-keys -t "$target" Enter
+    ot enter "$target"
   fi
 }
 
-# live_windows: every "<session>:<window id>" of the tmux server, one per line.
+# live_windows: every connected Orca terminal handle, one per line, after stale handles in the
+# registry follow their terminals (orca_term.py heal).
 live_windows() {
-  tmux list-windows -a -F '#{session_name}:#{window_id}' 2>/dev/null || true
+  ot heal "$REGISTRY" >/dev/null 2>&1 || true
+  ot live 2>/dev/null || true
 }
 
 # poll <live windows>: compares the store with the state file, adds each new note as a cleaned
@@ -411,7 +401,7 @@
     [ -n "$name" ] || continue
     pane="$(entry_pane "$rpane" "$rtmux")"
     if [ -n "$pane" ] && pane_typable "$pane"; then
-      type_line "$pane" "ultracode resume"
+      type_line "$pane" "ultracode resume" || continue
       resume_typed "$name"
       log "resume typed into $name ($pane): $rows"
     fi
@@ -499,7 +489,7 @@
 # live. An entry named in <old entries> is passed over (D56). Each render and each failure is one
 # log line; any other failure goes to the log too.
 live_job() {
-  python3 -I -B - "$REGISTRY" "$SCRIPTS" "$LIVE_EVERY" "${1:-}" "${2:-}" <<'PY' >>"$LOG" 2>&1 || log "live page job failed"
+  python3 -I -B - "$REGISTRY" "$SCRIPTS" "$LIVE_EVERY" "${1:-}" "${2:-}" "$ORCA_RUN/orca_term.py" <<'PY' >>"$LOG" 2>&1 || log "live page job failed"
 import contextlib, importlib.util, io, json, os, re, subprocess, sys, time
 from pathlib import Path
 registry, scripts, period, final = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), sys.argv[4] == "final"
@@ -509,11 +499,9 @@
 def log(msg):
     print(time.strftime("%Y-%m-%dT%H:%M:%S") + " " + msg)
 
-def tmux(*args):
-    sock = os.environ.get("EXPEDITION_TMUX_SOCKET")
-    cmd = ["tmux", "-L", sock] if sock else ["tmux"]
-    r = subprocess.run(cmd + list(args), capture_output=True, text=True)
-    return r.stdout if r.returncode == 0 else ""
+ospec = importlib.util.spec_from_file_location("expedition_orca_term", sys.argv[6])
+OT = importlib.util.module_from_spec(ospec)
+ospec.loader.exec_module(OT)  # Orca terminals (orca_term.py), as the tmux calls of expedition
 
 try:
     reg = json.loads(registry.read_text())
@@ -528,19 +516,14 @@
 C = importlib.util.module_from_spec(spec)
 sys.modules["expedition_lib_common"] = C
 spec.loader.exec_module(C)
-windows = set(tmux("list-windows", "-a", "-F", "#{session_name}:#{window_id}").split())
-panes = {}  # window: [(pane id, dead, command)], one tmux call for every pane of the server
-for row in tmux("list-panes", "-a", "-F", "#{session_name}:#{window_id} #{pane_id} #{pane_dead} #{pane_current_command}").splitlines():
-    f = row.split(" ", 3) + [""] * 3
-    panes.setdefault(f[0], []).append((f[1], f[2], f[3].lstrip("-")))
+windows = set(OT.live())  # every connected terminal handle, one orca call
 
 def live(e):
     """The rule of the watcher: the window exists and its pane (the recorded one, else any pane
     of the window) runs a program that is not a shell."""
     if final or not e.get("tmux") or e["tmux"] not in windows:
         return False
-    own = [p for p in panes.get(e["tmux"], []) if not e.get("pane") or p[0] == e["pane"]]
-    return any(dead == "0" and cmd and cmd not in SHELLS for _, dead, cmd in own)
+    return OT.typable(e.get("pane") or e["tmux"], str(registry))
 
 def folder_of(e):
     """(root, release folder) the scripts write in for this entry, or None."""
@@ -648,7 +631,7 @@
     fi
     pane="$(entry_pane "$rpane" "$rtmux")"
     if [ -n "$pane" ] && pane_typable "$pane"; then
-      type_line "$pane" "$line"
+      type_line "$pane" "$line" || continue
       ack "$line"
       log "forwarded to $name ($pane): $line"
     elif [ "$kind" = new ]; then
```

## name.py

1. Docstring env line: `EXPEDITION_TMUX_SOCKET` -> `EXPEDITION_ORCA_CMD`; one line saying tmux reads as Orca terminal.
2. `tmux()` helper -> `orca_term()` (loads orca_term.py beside it).
3. `pane_folder`: `$TMUX`/`$TMUX_PANE` + `pane_current_path` -> `$ORCA_TERMINAL_HANDLE` + `orca_term.py self` folder.
4. `live_runner`: `tmux list-windows` -> connected Orca handles.
5. `apply`: `$TMUX` -> `$ORCA_TERMINAL_HANDLE`; `display-message` -> `orca terminal show`; `send-keys /rename` + pause + `Enter` -> one `orca terminal send --text --enter`; the registry lead entry gets the handle as `tmux` and `pane`.

```diff
--- expedition/scripts/run/name.py
+++ expedition-orca/scripts/run/name.py
@@ -45,7 +45,9 @@
 The names are a default, not a rule: the owner can rename any session at any time, and the
 scripts find a session by its registry entry, not by its name.
 
-Env (tests): EXPEDITION_REGISTRY, EXPEDITION_STATE_DIR, EXPEDITION_PROJECTS, EXPEDITION_TMUX_SOCKET.
+Env (tests): EXPEDITION_REGISTRY, EXPEDITION_STATE_DIR, EXPEDITION_PROJECTS, EXPEDITION_ORCA_CMD.
+expedition-orca: the transport (tmux in expedition) is the calling Orca terminal
+($ORCA_TERMINAL_HANDLE) through orca_term.py; "Inside tmux" below means inside an Orca terminal.
 """
 import argparse
 import fcntl
@@ -129,10 +131,13 @@
         n += 1
 
 
-def tmux(*args, check=False):
-    sock = os.environ.get("EXPEDITION_TMUX_SOCKET")
-    cmd = ["tmux", "-L", sock, *args] if sock else ["tmux", *args]
-    return subprocess.run(cmd, capture_output=True, text=True, check=check)
+def orca_term():
+    """orca_term.py beside this file: every Orca terminal call (the tmux calls of expedition)."""
+    import importlib.util
+    spec = importlib.util.spec_from_file_location("expedition_orca_term", Path(__file__).resolve().parent / "orca_term.py")
+    mod = importlib.util.module_from_spec(spec)
+    spec.loader.exec_module(mod)
+    return mod
 
 
 def session_title():
@@ -178,11 +183,9 @@
     """The folder of the calling tmux pane ($TMUX_PANE, #{pane_current_path}): the folder its
     session was started in, whatever folder its shell is in now. "" outside tmux, or when the pane
     is not found."""
-    pane = os.environ.get("TMUX_PANE", "")
-    if not os.environ.get("TMUX") or not pane:
+    if not os.environ.get("ORCA_TERMINAL_HANDLE"):
         return ""
-    r = tmux("display-message", "-p", "-t", pane, "#{pane_current_path}")
-    folder = r.stdout.strip() if r.returncode == 0 else ""
+    folder = orca_term().self_info()[2]
     return folder if folder and Path(folder).is_dir() else ""
 
 
@@ -223,7 +226,7 @@
 
 def live_runner(reg, release):
     """The name of a runner entry of the release that is not stopped and whose window is alive."""
-    windows = set(tmux("list-windows", "-a", "-F", "#{session_name}:#{window_id}").stdout.split())
+    windows = set(orca_term().live())
     for n, e in reg.items():
         if n == "lead" or not isinstance(e, dict) or e.get("state") == "stopped":
             continue
@@ -246,17 +249,16 @@
         print(f"lead of {release} was renamed to {done.get('name')} by name.py before; nothing typed "
               "(the owner may have chosen another name since)")
         return
-    if not os.environ.get("TMUX"):
+    if not os.environ.get("ORCA_TERMINAL_HANDLE"):
         print(f"/rename {name}")
         return
-    pane = os.environ.get("TMUX_PANE", "")
-    info = tmux("display-message", "-p", "-t", pane, "#{session_name}:#{window_id} #{pane_id}")
-    if not pane or info.returncode or len(info.stdout.split()) != 2:
-        die(f"no tmux pane found for TMUX_PANE='{pane}'; nothing typed. Type /rename {name} yourself")
-    target, pane_id = info.stdout.split()
-    tmux("send-keys", "-t", pane_id, "-l", "--", f"/rename {name}", check=True)
-    time.sleep(0.3)  # tmux needs a moment to draw the typed text before Enter (as runner.sh type_into)
-    tmux("send-keys", "-t", pane_id, "Enter", check=True)
+    OT = orca_term()
+    pane = os.environ.get("ORCA_TERMINAL_HANDLE", "")
+    if OT.show(pane) is None:
+        die(f"no Orca terminal found for ORCA_TERMINAL_HANDLE='{pane}'; nothing typed. Type /rename {name} yourself")
+    target, pane_id = pane, pane
+    if OT.orca("terminal", "send", "--terminal", pane_id, "--text", f"/rename {name}", "--enter") is None:
+        die(f"/rename {name} not typed into {pane_id}: {OT.orca.last_error}. Type /rename {name} yourself")
     write_json(REGISTRY, lambda d: put_lead(d, release, {"tmux": target, "pane": pane_id, "session": sid, "name": name,
                                                    "cwd": os.path.abspath(folder)}))
     write_json(STATE_DIR / "lead-names.json", lambda d: d.__setitem__(release, {"name": name, "session": sid}))
```

## orca_term.py heal (roll-over follow-up)

`heal` also fills an entry that is not stopped and has an empty `tmux` or `pane` (a rolled-over runner registered by expedition's tmux `runner.sh adopt`). It takes the one connected terminal in the tab titled with the entry name and sets `tmux`, `pane` and `orca_pid`. The pid is the login process whose program has `ORCA_PANE_KEY=<tabId>:<leafId>` in its environment. orca_term.py is a new file, so it has no diff against expedition.

## roll-over/scripts/rollover.sh

Diffed against master's file. Every tmux line is unchanged. The Orca code is added in new branches only.

1. Header comment: three lines added on the Orca mode. Existing lines unchanged.
2. New Orca worker block (runs only when the worker's pane argument is `orca:<handle>`), placed before the tmux worker. It does the same steps, in this order: wait for a quiet transcript with no `esc to interrupt` on the screen (`terminal read --screen` in place of `capture-pane`), then `/clear`, then `/rename <name>` (`terminal send --text --enter` in place of `send-keys -l` + `Enter`), then `terminal rename --title <name>` in place of tmux `automatic-rename`, then each starter line after the input box shows. A failed or refused send (for example `agent_prompt_blocked` or `terminal_not_writable`) is logged to last.log and the worker stops. The tmux worker that follows is byte-identical.
3. After `pane="$(own_pane)"` (own_pane itself is unchanged): when no tmux pane is found and `$ORCA_TERMINAL_HANDLE` is set, the pane becomes `orca:<handle>` and each starter line `/expedition <args>` becomes `/expedition-orca <args>`. With neither, exit 3 as before.

```diff
--- master:roll-over/scripts/rollover.sh
+++ expedition-orca:roll-over/scripts/rollover.sh
@@ -1,6 +1,9 @@
 #!/usr/bin/env bash
 # Roll over in place: clear this Claude Code session in its own tmux window, rename it and start
 # it again from a handoff file. Role-blind: everything specific is in the handoff.
+# Orca: with no tmux pane and $ORCA_TERMINAL_HANDLE set, the same steps go through the orca CLI
+# ($EXPEDITION_ORCA_CMD, else orca) into that terminal, the tab title is set to the next name, and
+# a starter line "/expedition <args>" is typed as "/expedition-orca <args>".
 #
 # Usage: rollover.sh --handoff <abs path> [--name "<next name>"] [--dry-run]
 #
@@ -31,6 +34,64 @@
 
 mtime() { stat -f %m "$1" 2>/dev/null || stat -c %Y "$1"; }
 
+# Orca worker: the same steps as the tmux worker below, through the orca CLI (ORCA_TERMINAL_HANDLE).
+# A send Orca refuses (agent_prompt_blocked, a closed terminal) is logged and the worker stops.
+if [ "${1:-}" = "--worker" ] && [[ "${2:-}" == orca:* ]]; then
+  handle="${2#orca:}" transcript="$3" name="$4" prompt="$5"
+  ORCA="${EXPEDITION_ORCA_CMD:-orca}"
+  # ocall <args>: one orca --json call; ok: its JSON on stdout; else one log line, exit status 1.
+  ocall() {
+    local out code
+    out="$("$ORCA" "$@" --json 2>&1)" || true
+    code="$(python3 -I -c 'import json,sys
+try:
+    d = json.loads(sys.stdin.read())
+except Exception:
+    print("no JSON reply"); sys.exit()
+if not d.get("ok"):
+    e = d.get("error") or {}
+    print(e.get("code") or e.get("message") or "failed")' <<<"$out")"
+    if [ -n "$code" ]; then echo "$(date '+%F %T') orca $1 $2 failed: $code" >&2; return 1; fi
+    printf '%s' "$out"
+  }
+  # screen: the rendered screen of the terminal, one row per line.
+  screen() {
+    ocall terminal read --terminal "$handle" --screen 2>/dev/null | python3 -I -c 'import json,sys
+try:
+    print("\n".join(json.load(sys.stdin)["result"]["terminal"].get("tail") or []))
+except Exception:
+    pass'
+  }
+  box_shown() { [ "$(screen | grep -c '^[[:space:]]*─')" -ge 2 ]; }
+  # typeline <text>: the text and Enter; refused: stop, nothing more typed.
+  typeline() {
+    ocall terminal send --terminal "$handle" --text "$1" --enter >/dev/null \
+      || { echo "$(date '+%F %T') stopped: \"$1\" not typed; nothing more typed"; exit 1; }
+  }
+  echo "$(date '+%F %T') worker: orca terminal=$handle name=$name"
+  sleep 4
+  waited=4
+  while [ "$waited" -lt "$MAX_WAIT_SECONDS" ]; do
+    age=$(( $(date +%s) - $(mtime "$transcript") ))
+    if [ "$age" -ge "$QUIET_SECONDS" ] && ! screen | grep -q 'esc to interrupt'; then break; fi
+    sleep 2; waited=$((waited + 2))
+  done
+  echo "$(date '+%F %T') turn ended after ${waited}s, typing"
+  typeline '/clear'; sleep 3
+  typeline "/rename $name"; sleep 2
+  # The tab title follows the name (expedition-orca finds a runner's tab by its title).
+  ocall terminal rename --terminal "$handle" --title "$name" >/dev/null || echo "$(date '+%F %T') tab title not set to $name"
+  while IFS= read -r line; do
+    [ -n "$line" ] || continue
+    waited=0
+    while ! box_shown && [ "$waited" -lt "$BOX_WAIT_SECONDS" ]; do sleep 1; waited=$((waited + 1)); done
+    box_shown || echo "$(date '+%F %T') no input box after ${BOX_WAIT_SECONDS}s, typing anyway"
+    typeline "$line"; sleep 2
+  done <<<"$prompt"
+  echo "$(date '+%F %T') done"
+  exit 0
+fi
+
 if [ "${1:-}" = "--worker" ]; then
   pane="$2" transcript="$3" name="$4" prompt="$5" current="${6:-}"
   # box_shown: the pane shows the input box, the text between two rule lines.
@@ -165,6 +226,12 @@
   return 0
 }
 pane="$(own_pane)"
+# No tmux pane, inside an Orca terminal: Orca mode. Its starter lines load expedition-orca in
+# place of expedition (same arguments).
+if [ -z "$pane" ] && [ -n "${ORCA_TERMINAL_HANDLE:-}" ]; then
+  pane="orca:$ORCA_TERMINAL_HANDLE"
+  prompt="$(sed 's#^/expedition #/expedition-orca #' <<<"$prompt")"
+fi
 
 if [ -n "$dry" ]; then
   echo "name: $name"; echo "pane: ${pane:-none}"; sed 's/^/prompt: /' <<<"$prompt"; exit 0
```

roll-over/SKILL.md: text only. The places that say tmux window or not inside tmux now also name the Orca terminal tab, the tab title and the `/expedition-orca` swap.

### roll-over: an Orca tab skips the title guess

A session in an Orca tab can also be open in a tmux pane with the same title. own_pane()'s last fallback (the pane whose title is the session's name) then picked that tmux pane, and the roll over typed into tmux (a real log showed `pane=%109`). With `$ORCA_TERMINAL_HANDLE` set, own_pane() now runs with `current` empty, so it uses only `$TMUX_PANE` and the process tree. When neither finds a pane, the Orca block takes over. own_pane() itself is unchanged, and without the handle the call is the same as before.

1. Header comment: the Orca condition names which tmux checks still count.
2. The call site: with the handle, `pane="$(current=""; own_pane)"`; without it, `pane="$(own_pane)"` as before.

```diff
diff --git a/skills/roll-over/scripts/rollover.sh b/skills/roll-over/scripts/rollover.sh
index 00fba5d..3bca0c0 100755
--- a/skills/roll-over/scripts/rollover.sh
+++ b/skills/roll-over/scripts/rollover.sh
@@ -1,7 +1,8 @@
 #!/usr/bin/env bash
 # Roll over in place: clear this Claude Code session in its own tmux window, rename it and start
 # it again from a handoff file. Role-blind: everything specific is in the handoff.
-# Orca: with no tmux pane and $ORCA_TERMINAL_HANDLE set, the same steps go through the orca CLI
+# Orca: with $ORCA_TERMINAL_HANDLE set and no tmux pane ($TMUX_PANE or the process tree; no
+# title guess), the same steps go through the orca CLI
 # ($EXPEDITION_ORCA_CMD, else orca) into that terminal, the tab title is set to the next name, and
 # a starter line "/expedition <args>" is typed as "/expedition-orca <args>".
 #
@@ -225,7 +226,11 @@ own_pane() {
   [ "$(wc -l <<<"$m" | tr -d ' ')" = 1 ] && echo "$m"
   return 0
 }
-pane="$(own_pane)"
+if [ -n "${ORCA_TERMINAL_HANDLE:-}" ]; then
+  pane="$(current=""; own_pane)"   # in an Orca tab: the real tmux checks only, no title guess
+else
+  pane="$(own_pane)"
+fi
 # No tmux pane, inside an Orca terminal: Orca mode. Its starter lines load expedition-orca in
 # place of expedition (same arguments).
 if [ -z "$pane" ] && [ -n "${ORCA_TERMINAL_HANDLE:-}" ]; then
```
