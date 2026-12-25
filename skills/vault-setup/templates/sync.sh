#!/bin/sh
# Runs at the end of every Claude Code session (SessionEnd hook in ~/.claude/settings.json).
# Moves new memory folders in, keeps links.txt up to date, copies the agent settings
# without their tokens, commits, and pushes only to a private GitHub repo.
# Everything except plans/ is committed. A problem is written to SYNC-PROBLEM.txt.

V="$HOME/vault"
C="$HOME/.claude"
P="$C/projects"
LINKS="$V/links.txt"
IGNORE="$V/ignore.txt"
PROBLEM="$V/SYNC-PROBLEM.txt"
# Claude Code names a project folder after its path, with every other character as "-".
prefix=$(printf '%s' "$HOME" | sed 's/[^a-zA-Z0-9]/-/g')

# A hook can run with a short PATH. These are the usual places of gh and python3.
PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin"
export PATH
# Never wait for a password: nobody sees the question.
export GIT_TERMINAL_PROMPT=0 GH_PROMPT_DISABLED=1
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE

[ -e "$V/.git" ] || { echo "$V is not a git repo" >&2; exit 1; }

problems=""
problem() {
  problems="$problems- $1
"
}

# --- links.txt: one line per link, "<place> -> <path in the vault>" ---

# The place as it is written in links.txt. "~" is the home folder. "{home}" is the
# home folder inside a project folder name, so the line works for any user name.
# shellcheck disable=SC2088  # "~" is meant as a plain sign here
place_of() {
  case "$1" in
    "$P/$prefix"/* | "$P/$prefix"-*) printf '~/.claude/projects/{home}%s' "${1#"$P/$prefix"}" ;;
    "$HOME"/*) printf '~/%s' "${1#"$HOME"/}" ;;
    *) printf '%s' "$1" ;;
  esac
}

# The vault path that links.txt has for a place.
listed() {
  [ -f "$LINKS" ] || return 0
  PLACE="$1 -> " awk 'index($0, ENVIRON["PLACE"]) == 1 { print substr($0, length(ENVIRON["PLACE"]) + 1); exit }' "$LINKS"
}

# True when links.txt uses this vault path for some place.
used() {
  [ -f "$LINKS" ] || return 1
  TARGET=" -> $1" awk '{ t = ENVIRON["TARGET"]; n = length($0) - length(t) }
    n > 0 && substr($0, n + 1) == t { found = 1 } END { exit !found }' "$LINKS"
}

# Write the link at $1 to links.txt when it points into the vault.
register() {
  [ -L "$1" ] || return 0
  to=$(readlink "$1")
  case "$to" in "$V"/?*) to=${to#"$V"/}; to=${to%/} ;; *) return 0 ;; esac
  place=$(place_of "$1")
  [ "$(listed "$place")" = "$to" ] && return 0
  tmp="$V/.links.tmp"
  {
    if [ -f "$LINKS" ]; then
      PLACE="$place -> " awk 'index($0, ENVIRON["PLACE"]) != 1' "$LINKS"
    else
      echo "# One link per line: <place> -> <path in the vault>. sync.sh adds lines, /vault-setup reads them."
    fi
    printf '%s -> %s\n' "$place" "$to"
  } > "$tmp" && mv "$tmp" "$LINKS"
}

ignored() {
  [ -f "$IGNORE" ] || return 1
  while IFS= read -r pattern || [ -n "$pattern" ]; do
    case "$pattern" in '' | '#'*) continue ;; esac
    # shellcheck disable=SC2254  # the line is a pattern
    case "$1" in $pattern) return 0 ;; esac
  done < "$IGNORE"
  return 1
}

# Links that exist already: memory, everything under ~/.claude, and the folder of this session.
for l in "$P"/*/memory "$C"/* "$C"/skills/* "$C"/agents/* "$C"/commands/*; do
  register "$l"
done
for d in "$PWD" "${CLAUDE_PROJECT_DIR:-$PWD}"; do
  for f in .ai/plans CLAUDE.md AGENTS.md; do
    register "$d/$f"
  done
done

# --- new memory folders move in ---

mkdir -p "$V/memory"
for m in "$P/$prefix"/memory "$P/$prefix"-*/memory; do
  [ -d "$m" ] && [ ! -L "$m" ] && [ -n "$(ls -A "$m")" ] || continue
  slug=$(basename "$(dirname "$m")")
  ignored "$slug" && continue
  to=$(listed "$(place_of "$m")")
  if [ -n "$to" ]; then
    problem "Two memory folders for one workspace: $m and $V/$to. Merge them by hand, then run /vault-setup."
    continue
  fi
  name=$(printf '%s' "${slug#"$prefix"}" | sed 's/^-*//')
  name=${name:-home}
  # Two paths can give one name (~/a.b and ~/a-b): count up.
  base=$name
  n=2
  while used "memory/$name"; do
    name="$base-$n"
    n=$((n + 1))
  done
  if [ -e "$V/memory/$name" ]; then
    problem "$m did not move: $V/memory/$name exists and links.txt does not list it."
    continue
  fi
  if mv "$m" "$V/memory/$name"; then
    if ln -s "$V/memory/$name" "$m"; then
      register "$m"
    else
      mv "$V/memory/$name" "$m"
      problem "$m did not move: the link could not be made."
    fi
  else
    problem "$m did not move."
  fi
done

# --- settings copies, without tokens ---

copy_settings() {
  [ -f "$1" ] || return 0
  mkdir -p "$(dirname "$2")"
  err=$(python3 "$V/redact.py" "$1" "$2" 2>&1) ||
    problem "No new copy of $1: its tokens could not be removed ($err)."
}
copy_settings "$C/settings.json" "$V/settings/claude/settings.json"
copy_settings "$C/keybindings.json" "$V/settings/claude/keybindings.json"
copy_settings "$HOME/.codex/hooks.json" "$V/settings/codex/hooks.json"
copy_settings "$HOME/.codex/config.toml" "$V/settings/codex/config.toml"

# --- commit ---

# These two are never committed, also in a vault whose .gitignore does not name them.
exclude=$(cd "$V" && git rev-parse --git-path info/exclude)
case "$exclude" in /*) ;; *) exclude="$V/$exclude" ;; esac
grep -qx 'SYNC-PROBLEM.txt' "$exclude" 2>/dev/null || {
  mkdir -p "$(dirname "$exclude")"
  printf 'SYNC-PROBLEM.txt\n.links.tmp\n' >> "$exclude"
}

set -- .
# git stops when an ignored folder is named, so plans/ is named only when it is not ignored.
git -C "$V" check-ignore -q plans || set -- "$@" ':!plans'
if git -C "$V" add -A -- "$@"; then
  git -C "$V" diff --cached --quiet -- "$@" ||
    git -C "$V" commit -qm "chore: sync" -- "$@" ||
    problem "The commit failed. Run: git -C ~/vault status"
else
  problem "git add failed. Run: git -C ~/vault status"
fi

# --- push, only to a private repo ---

# owner/name of a github.com address, or nothing.
github_repo() {
  printf '%s\n' "$1" | sed -nE \
    -e 's#^(https|ssh|git)://([^/@]*@)?github\.com(:[0-9]+)?/([^/]+/[^/]+)$#\4#p' \
    -e 's#^([^/@]*@)?github\.com:/?([^/]+/[^/]+)$#\2#p' | sed 's/\.git$//'
}

# Every address that a push goes to must be private.
is_private() {
  urls=$(git -C "$V" config --get-all remote.origin.pushurl || git -C "$V" config --get-all remote.origin.url)
  if [ -z "$urls" ]; then
    problem "Not pushed: the vault has no remote named origin."
    return 1
  fi
  while IFS= read -r url; do
    repo=$(github_repo "$url")
    if [ -z "$repo" ]; then
      problem "Not pushed: the remote is not a github.com repo, so it cannot be checked that it is private."
      return 1
    fi
    seen=$(gh repo view "github.com/$repo" --json visibility --jq .visibility 2>/dev/null </dev/null)
    case "$seen" in
      PRIVATE) ;;
      '')
        problem "Not pushed: gh could not confirm that $repo is private. Check the network and: gh auth status"
        return 1
        ;;
      *)
        problem "Not pushed: $repo is $seen on GitHub. Make it private, then run: sh ~/vault/sync.sh"
        return 1
        ;;
    esac
  done <<EOF
$urls
EOF
}

push() {
  if ! branch=$(git -C "$V" symbolic-ref -q --short HEAD); then
    problem "Not pushed: the vault is on no branch."
    return
  fi
  git -C "$V" rev-parse -q --verify HEAD >/dev/null || return
  ahead=$(git -C "$V" rev-list --count "refs/remotes/origin/$branch..HEAD" 2>/dev/null)
  [ "$ahead" = 0 ] && return
  is_private || return
  git -C "$V" push -q -u origin "HEAD:refs/heads/$branch" ||
    problem "The push failed. If another machine pushed first, run: git -C ~/vault pull --rebase --autostash"
}
push

if [ -n "$problems" ]; then
  {
    echo "The last sync of the vault had a problem ($(date '+%Y-%m-%d %H:%M')). This file goes away after a good sync."
    echo
    printf '%s' "$problems"
  } > "$PROBLEM"
  cat "$PROBLEM" >&2
  exit 1
fi
rm -f "$PROBLEM"
