# The pick of the terminal tool (D62), for run/runner.sh and run/nudge-watch.sh, which load this
# file. It holds two rules and the call of a step of the other tool, and no step:
# - the tool of the caller: Orca when the variable named in orca/caller.var is set (Orca sets it in
#   each of its terminals), else tmux, also outside tmux. The steps of that tool
#   (<tool>/steps.sh) are loaded into the shell of the script, so a step is a shell function.
# - the tool of a handle: a handle that starts with "term_" is of Orca; every other handle
#   ("<session>:@<n>", "%<n>") is of tmux; an empty handle, or "-" (the empty field in a line of
#   runner.sh reg all), has the tool of the caller.
# on_handle runs a step with the tool of a handle: the function already loaded for a handle of the
# tool of the caller; the function of the same name of the other tool's steps.sh in a bash of its
# own for any other handle, so the two sets of names never meet. each_tool runs a step for the
# tool of the caller, and for the other tool too when the registry holds an entry of it: with a
# registry of one tool, no file of the other tool is loaded and no command of it starts.
# There is no flag and no variable to choose the tool by hand.

TRANSPORT_DIR="${BASH_SOURCE[0]%/*}"
TERM_TOOL=tmux
while IFS= read -r term_var; do
  case "$term_var" in
    ""|"#"*) ;;
    *) [ -z "${!term_var:-}" ] || TERM_TOOL=orca ;;
  esac
done < "$TRANSPORT_DIR/orca/caller.var"
unset term_var
. "$TRANSPORT_DIR/$TERM_TOOL/steps.sh"

# in_tool <tool> <step> [args]: the step of that tool, in a bash of its own with the options of
# the scripts; the registry path goes with it (the Orca steps read the pid of an entry there).
in_tool() {
  local tool="$1"; shift
  REGISTRY="${REGISTRY:-}" bash -c 'set -euo pipefail; . "$1"; shift; "$@"' in_tool "$TRANSPORT_DIR/$tool/steps.sh" "$@"
}

# on_handle <handle> <step> [args]: the step with the tool of the handle.
on_handle() {
  local tool="$TERM_TOOL"
  case "$1" in
    term_*) tool=orca ;;
    ""|-) ;;
    *) tool=tmux ;;
  esac
  shift
  if [ "$tool" = "$TERM_TOOL" ]; then "$@"; else in_tool "$tool" "$@"; fi
}

# each_tool <registry> <step> [args]: the step for the tool of the caller, then for the other
# tool when the registry holds an entry of it: an entry other than "lead" that is not stopped and
# whose window field has a handle of the other tool. A stopped entry stays in the registry for
# good and no step reads it, so it does not count.
each_tool() {
  local registry="$1" other
  shift
  "$@"
  [ -f "$registry" ] || return 0
  other=tmux
  [ "$TERM_TOOL" = orca ] || other=orca
  python3 -I -c 'import json, sys
d = json.load(open(sys.argv[1]))
sys.exit(0 if any(n != "lead" and isinstance(e, dict) and e.get("state") != "stopped" and e.get("tmux")
                  and str(e.get("tmux")).startswith("term_") == (sys.argv[2] == "orca")
                  for n, e in d.items()) else 1)' "$registry" "$other" 2>/dev/null || return 0
  in_tool "$other" "$@"
}
