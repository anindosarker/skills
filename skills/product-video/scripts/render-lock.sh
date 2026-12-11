#!/bin/sh
# Usage: render-lock.sh <command...>
# Runs one heavy render at a time on this machine, at low priority. Waits for the lock.
#   RENDER_LOCK  lock folder, the same for every agent (default /tmp/product-video-render.lock)
#   RENDER_NICE  priority of the command (default 15)
L=${RENDER_LOCK:-/tmp/product-video-render.lock}
[ $# -gt 0 ] || { echo "usage: render-lock.sh <command...>" >&2; exit 2; }
told=
until mkdir "$L" 2>/dev/null; do
  pid=$(cat "$L/pid" 2>/dev/null)
  # the holder is gone (killed, crashed): take the lock over
  if [ -n "$pid" ] && ! kill -0 "$pid" 2>/dev/null; then
    [ "$(cat "$L/pid" 2>/dev/null)" = "$pid" ] && rm -rf "$L"
    continue
  fi
  [ -n "$told" ] || { echo "render-lock: waiting, held by pid ${pid:-?}" >&2; told=1; }
  sleep 10
done
echo $$ > "$L/pid"
trap 'rm -rf "$L"' EXIT
trap 'exit 130' INT TERM
nice -n "${RENDER_NICE:-15}" "$@"
