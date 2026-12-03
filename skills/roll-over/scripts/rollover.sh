#!/usr/bin/env bash
# Roll over in place: clear this Claude Code session in its own tmux window, rename it and start
# it again from a handoff file. Role-blind: everything specific is in the handoff.
# Orca: with $ORCA_TERMINAL_HANDLE set and no tmux pane ($TMUX_PANE or the process tree; no
# title guess), the same steps go through the orca CLI
# ($EXPEDITION_ORCA_CMD, else orca) into that terminal, and the tab title is set to the next name.
# The terminal is found again before each typed line by its pane key ($ORCA_PANE_KEY), as its
# handle can change while the worker waits.
#
# Usage: rollover.sh --handoff <abs path> [--name "<next name>"] [--dry-run]
#
# Called by the session as the last action of its turn. It returns at once and prints one line.
# A detached worker waits for the turn to end (the transcript stays quiet and the pane shows no
# running turn), then types into this session's pane:
#   /clear
#   /rename <next name>   (a single-pane tmux window with a fixed name gets automatic-rename on)
#   <starter prompt>      (each line as its own message, after the input box shows)
# Next name: --name as given, else the first line under "## Session name" in the handoff, else
# the session's own name (the last "custom-title" record of its
# transcript, set by /rename or claude -n) with its version bumped: a default expedition name
# "<code>-<release>-L<n>" or "-R<n>" keeps its form ("Exp-2.1-L" to "Exp-2.1-L2", "Exp-2.1-L2" to
# "Exp-2.1-L3"); else a trailing V3 or v3 goes up by one, so does a trailing " 3"; no version:
# " v2" is appended. No name found: exit 4.
# Starter prompt: every non-empty line under "## Starter prompt" in the handoff, in order (for
# example a slash command such as /caveman:ultracave, then the line that starts the work), else
# "Read <handoff> and continue." When no starter line names the handoff, the last line gets that
# sentence appended. The pane is $TMUX_PANE, else the pane this process descends from, else the one
# pane whose title is this session's name. Not in a tmux pane: prints the starter prompt and exits 3.
# --dry-run: print the name and the starter prompt (one "prompt:" line per line), type nothing.
# Log of the worker: ~/.cache/roll-over/last.log
set -euo pipefail

QUIET_SECONDS=6      # transcript untouched this long means the turn's last message is written
MAX_WAIT_SECONDS=180 # give up waiting for the turn to end after this
BOX_WAIT_SECONDS=30  # a cleared session draws its input box in seconds; after this, type anyway

mtime() { stat -f %m "$1" 2>/dev/null || stat -c %Y "$1"; }

# Orca worker: the same steps as the tmux worker below, through the orca CLI (ORCA_TERMINAL_HANDLE).
# A send Orca refuses (agent_prompt_blocked, a closed terminal) is logged and the worker stops.
# A handle that changes: after a restart Orca can give a tab a new handle at each `orca terminal
# list` call (any process makes them; the expedition note watcher every 5 s), and the handle before
# it is then unknown (terminal_handle_stale), also the one in ORCA_TERMINAL_HANDLE. The worker
# finds its terminal at the start and right before each typed line and the tab rename: the row of
# `terminal list` whose tabId:leafId is ORCA_PANE_KEY (Orca sets it in each terminal; it does not
# change), else, with no pane key to match, the one connected terminal in a tab titled with the
# session's name. A call that Orca answers with terminal_handle_stale did nothing: the worker finds
# the terminal and tries again.
if [ "${1:-}" = "--worker" ] && [[ "${2:-}" == orca:* ]]; then
  handle="${2#orca:}" transcript="$3" name="$4" prompt="$5" current="${6:-}"
  ORCA="${EXPEDITION_ORCA_CMD:-orca}"
  # Tries of a call on a stale handle, each after a find: another process's `terminal list` call
  # between the find and the call makes the handle stale again; a call takes well under a second
  # and the note watcher lists every 5 s, so a third stale answer in a row means something lists
  # without a stop, and the call fails as a refused one.
  STALE_TRIES=3
  # ocall <args>: one orca --json call, its reply in REPLY_JSON. Status 0: ok; 2: the handle is
  # stale; 1: refused or no reply. A failure is one log line.
  ocall() {
    local code
    REPLY_JSON="$("$ORCA" "$@" --json 2>&1)" || true
    code="$(python3 -I -c 'import json,sys
try:
    d = json.loads(sys.stdin.read())
except Exception:
    print("no JSON reply"); sys.exit()
if not d.get("ok"):
    e = d.get("error") or {}
    print(e.get("code") or e.get("message") or "failed")' <<<"$REPLY_JSON")"
    [ -n "$code" ] || return 0
    echo "$(date '+%F %T') orca $1 $2 failed: $code" >&2
    [ "$code" = terminal_handle_stale ] && return 2
    return 1
  }
  # find_terminal <title> <title>: set handle to the handle of now of this session's terminal: the
  # row of `terminal list` with the pane key; with no pane key to match, the one connected
  # terminal in a tab with the first title, else with the second. Found nothing: handle stays.
  find_terminal() {
    local h
    h="$("$ORCA" terminal list --include-visual-layouts --json 2>/dev/null | python3 -I -c 'import json,sys
key, titles = sys.argv[1], [t for t in sys.argv[2:] if t]
try:
    d = json.load(sys.stdin)
except Exception:
    sys.exit()
res = (d.get("result") or {}) if isinstance(d, dict) and d.get("ok") else {}
rows = [t for t in res.get("terminals") or [] if isinstance(t, dict) and t.get("handle")]
tab, _, leaf = key.partition(":")
for t in rows:
    if tab and leaf and t.get("tabId") == tab and t.get("leafId") == leaf:
        print(t["handle"]); sys.exit()
if tab and leaf and any(t.get("tabId") and t.get("leafId") for t in rows):
    sys.exit()  # Orca lists pane keys and none is this one: no title guess into another tab
connected = {t["handle"] for t in rows if t.get("connected")}
def handles(node, out):
    if isinstance(node, dict):
        if node.get("type") == "terminal" and node.get("handle"):
            out.append(node["handle"])
        for k in ("first", "second", "panes", "children"):
            handles(node.get(k), out)
    elif isinstance(node, list):
        for x in node:
            handles(x, out)
    return out
def tabs(node, out):
    if isinstance(node, dict):
        for tab in node.get("tabs") or []:
            out.append((tab.get("title") or "", handles(tab.get("panes"), [])))
        for k, v in node.items():
            if k != "tabs":
                tabs(v, out)
    elif isinstance(node, list):
        for x in node:
            tabs(x, out)
    return out
all_tabs = tabs(res.get("visualLayouts") or [], [])
for want in titles:
    hs = [h for title, hs in all_tabs if title == want for h in hs if h in connected]
    if len(hs) == 1:
        print(hs[0]); sys.exit()' "${ORCA_PANE_KEY:-}" "$1" "$2")" || true
    if [ -n "$h" ] && [ "$h" != "$handle" ]; then
      echo "$(date '+%F %T') terminal found again: $h"
      handle="$h"
    fi
  }
  # The tab title: the old name until the worker sets it to the new one.
  titles=("$current" "$name")
  # hcall <orca subcommand> <subcommand> <args>: ocall on this terminal (--terminal after the two
  # subcommand words); a stale handle: find the terminal, try again, STALE_TRIES tries in all.
  hcall() {
    local try=1 rc
    while :; do
      ocall "$1" "$2" --terminal "$handle" "${@:3}" && return 0 || rc=$?
      [ "$rc" = 2 ] && [ "$try" -lt "$STALE_TRIES" ] || return 1
      find_terminal "${titles[@]}"; try=$((try + 1))
    done
  }
  # screen: SCREEN gets the rendered screen of the terminal, one row per line; empty when unread.
  screen() {
    SCREEN=""
    hcall terminal read --screen 2>/dev/null || return 0
    SCREEN="$(python3 -I -c 'import json,sys
try:
    print("\n".join(json.load(sys.stdin)["result"]["terminal"].get("tail") or []))
except Exception:
    pass' <<<"$REPLY_JSON")"
  }
  box_shown() { screen; [ "$(grep -c '^[[:space:]]*─' <<<"$SCREEN")" -ge 2 ]; }
  # typeline <text>: find the terminal, then the text and Enter; refused: stop, nothing more typed.
  typeline() {
    find_terminal "${titles[@]}"
    hcall terminal send --text "$1" --enter \
      || { echo "$(date '+%F %T') stopped: \"$1\" not typed; nothing more typed"; exit 1; }
  }
  find_terminal "${titles[@]}"
  echo "$(date '+%F %T') worker: orca terminal=$handle name=$name"
  sleep 4
  waited=4
  while [ "$waited" -lt "$MAX_WAIT_SECONDS" ]; do
    age=$(( $(date +%s) - $(mtime "$transcript") ))
    if [ "$age" -ge "$QUIET_SECONDS" ]; then
      screen
      grep -q 'esc to interrupt' <<<"$SCREEN" || break
    fi
    sleep 2; waited=$((waited + 2))
  done
  echo "$(date '+%F %T') turn ended after ${waited}s, typing"
  typeline '/clear'; sleep 3
  typeline "/rename $name"; sleep 2
  # The tab title follows the name (expedition finds a runner's tab by its title).
  find_terminal "${titles[@]}"
  if hcall terminal rename --title "$name"; then titles=("$name" "$current"); else echo "$(date '+%F %T') tab title not set to $name"; fi
  while IFS= read -r line; do
    [ -n "$line" ] || continue
    waited=0
    while ! box_shown && [ "$waited" -lt "$BOX_WAIT_SECONDS" ]; do sleep 1; waited=$((waited + 1)); done
    box_shown || echo "$(date '+%F %T') no input box after ${BOX_WAIT_SECONDS}s, typing anyway"
    typeline "$line"; sleep 2
  done <<<"$prompt"
  echo "$(date '+%F %T') done"
  exit 0
fi

if [ "${1:-}" = "--worker" ]; then
  pane="$2" transcript="$3" name="$4" prompt="$5" current="${6:-}"
  # box_shown: the pane shows the input box, the text between two rule lines.
  box_shown() { [ "$(tmux capture-pane -p -t "$pane" 2>/dev/null | grep -c '^[[:space:]]*─')" -ge 2 ]; }
  echo "$(date '+%F %T') worker: pane=$pane name=$name"
  sleep 4
  waited=4
  while [ "$waited" -lt "$MAX_WAIT_SECONDS" ]; do
    age=$(( $(date +%s) - $(mtime "$transcript") ))
    if [ "$age" -ge "$QUIET_SECONDS" ] && ! tmux capture-pane -p -t "$pane" | grep -q 'esc to interrupt'; then break; fi
    sleep 2; waited=$((waited + 2))
  done
  echo "$(date '+%F %T') turn ended after ${waited}s, typing"
  tmux send-keys -t "$pane" -l '/clear'; tmux send-keys -t "$pane" Enter; sleep 3
  tmux send-keys -t "$pane" -l "/rename $name"; tmux send-keys -t "$pane" Enter; sleep 2
  # tmux names a window from the pane title (the session name) when automatic-rename is on. A
  # window opened with a fixed name has it off: switch it back on so the window follows the name.
  if [ "$(tmux display-message -p -t "$pane" '#{automatic-rename}')" = 0 ] && [ "$(tmux display-message -p -t "$pane" '#{window_panes}')" = 1 ]; then
    tmux set-window-option -t "$pane" automatic-rename on
  fi
  # One starter line per message, in order; each waits for the input box.
  while IFS= read -r line; do
    [ -n "$line" ] || continue
    waited=0
    while ! box_shown && [ "$waited" -lt "$BOX_WAIT_SECONDS" ]; do sleep 1; waited=$((waited + 1)); done
    box_shown || echo "$(date '+%F %T') no input box after ${BOX_WAIT_SECONDS}s, typing anyway"
    tmux send-keys -t "$pane" -l "$line"; tmux send-keys -t "$pane" Enter; sleep 2
  done <<<"$prompt"
  echo "$(date '+%F %T') done"
  exit 0
fi

usage() { echo 'usage: rollover.sh --handoff <abs path> [--name "<next name>"] [--dry-run]' >&2; exit 2; }
handoff="" name="" dry=""
while [ $# -gt 0 ]; do
  case "$1" in
    --handoff) [ $# -ge 2 ] || usage; handoff="$2"; shift 2 ;;
    --name) [ $# -ge 2 ] || usage; name="$2"; shift 2 ;;
    --dry-run) dry=1; shift ;;
    *) usage ;;
  esac
done
[ -n "$handoff" ] || usage
[ -f "$handoff" ] || { echo "error: --handoff not a file: $handoff" >&2; exit 1; }
handoff="$(cd "$(dirname "$handoff")" && pwd)/$(basename "$handoff")"

sid="${CLAUDE_CODE_SESSION_ID:-}"
transcript=""
[ -z "$sid" ] || transcript="$(ls "${ROLLOVER_PROJECTS:-$HOME/.claude/projects}"/*/"$sid".jsonl 2>/dev/null | head -1)"

current="" bumped=""
if [ -n "$transcript" ]; then
  titles="$(python3 -I - "$transcript" <<'PY' 2>/dev/null || true
import json, re, sys
title = ""
for line in open(sys.argv[1], encoding="utf-8", errors="replace"):
    if '"custom-title"' not in line:
        continue
    try:
        t = json.loads(line).get("customTitle", "")
    except Exception:
        continue
    if t.strip():
        title = t.strip()
print(title)
if title:
    # A default expedition name "<code>-<release>-L" or "-R" (D28): the number after the role
    # letter goes up, no number counts as 1 ("Exp-2.1-L" to "Exp-2.1-L2", "wt-0.2-R12" to "-R13").
    d = re.fullmatch(r"(\S+-\d+(?:\.\d+)*-[LR])(\d*)", title)
    m = re.search(r"([vV])(\d+)$", title) or re.search(r"(?<=\S)( )(\d+)$", title)
    if d:
        print(d.group(1) + str(int(d.group(2) or 1) + 1))
    else:
        print(title[: m.start(2)] + str(int(m.group(2)) + 1) if m else title + " v2")
PY
)"
  current="$(sed -n 1p <<<"$titles")"
  bumped="$(sed -n 2p <<<"$titles")"
fi
# section <title> [all]: the first non-empty line under "## <title>" in the handoff, list marker
# and backticks stripped; with "all", every such line of the section, one per line (code fence
# lines skipped); empty when the handoff has no such section.
section() {
  python3 -I - "$handoff" "$1" "${2:-}" <<'PY'
import re, sys
want, every, lines, inside = sys.argv[2].lower(), sys.argv[3] == "all", [], False
for raw in open(sys.argv[1], encoding="utf-8", errors="replace"):
    m = re.match(r"^#{1,6}\s+(.*?)\s*$", raw)
    if m:
        if inside and lines:
            break
        inside = m.group(1).lower() == want
        continue
    if inside and raw.strip() and not (every and raw.strip().startswith(chr(96) * 3)):
        lines.append(re.sub(r"^[-*]\s+", "", raw.strip()).strip(chr(96)).strip())
        if not every:
            break
print("\n".join(lines))
PY
}

[ -n "$name" ] || name="$(section "session name")"
[ -n "$name" ] || name="$bumped"
if [ -z "$name" ]; then
  echo "error: this session has no name in its transcript; pass --name" >&2
  exit 4
fi

default_prompt="Read $handoff and continue."
prompt="$(section "starter prompt" all)"
if [ -z "$prompt" ]; then
  prompt="$default_prompt"
elif [[ "$prompt" != *"$handoff"* ]]; then
  prompt="$prompt $default_prompt"
fi

own_pane() {
  if [ -n "${TMUX_PANE:-}" ]; then echo "$TMUX_PANE"; return; fi
  command -v tmux >/dev/null 2>&1 || return 0
  local pid=$$ panes m
  panes="$(tmux list-panes -a -F '#{pane_pid} #{pane_id}' 2>/dev/null)" || return 0
  while [ -n "$pid" ] && [ "$pid" -gt 1 ]; do
    m="$(awk -v p="$pid" '$1 == p { print $2 }' <<<"$panes")"
    if [ -n "$m" ]; then echo "$m"; return; fi
    pid="$(ps -o ppid= -p "$pid" 2>/dev/null | tr -d ' ')"
  done
  # A session attached from a pane (claude --resume of a background session) is not a child of
  # that pane: take the one pane whose title is this session's name.
  [ -n "$current" ] || return 0
  m="$(tmux list-panes -a -F '#{pane_id}	#{pane_title}' | awk -F '\t' -v t="$current" '{ x = $2; sub(/^[^A-Za-z0-9]+/, "", x); if (x == t) print $1 }')"
  [ "$(wc -l <<<"$m" | tr -d ' ')" = 1 ] && echo "$m"
  return 0
}
if [ -n "${ORCA_TERMINAL_HANDLE:-}" ]; then
  pane="$(current=""; own_pane)"   # in an Orca tab: the real tmux checks only, no title guess
else
  pane="$(own_pane)"
fi
# No tmux pane, inside an Orca terminal: Orca mode.
if [ -z "$pane" ] && [ -n "${ORCA_TERMINAL_HANDLE:-}" ]; then
  pane="orca:$ORCA_TERMINAL_HANDLE"
fi

if [ -n "$dry" ]; then
  echo "name: $name"; echo "pane: ${pane:-none}"; sed 's/^/prompt: /' <<<"$prompt"; exit 0
fi
if [ -z "$pane" ] || [ -z "$transcript" ]; then
  echo "Not inside a tmux pane: nothing typed. Type /clear, then paste: $(sed -n 1p <<<"$prompt")"
  sed -n '2,$s/^/Then paste: /p' <<<"$prompt"
  exit 3
fi

mkdir -p "$HOME/.cache/roll-over"
nohup "$0" --worker "$pane" "$transcript" "$name" "$prompt" "$current" </dev/null >"$HOME/.cache/roll-over/last.log" 2>&1 &
disown || true
echo "Rolling over to \"$name\": this window clears when this turn ends."
