# Commands

`S=~/.claude/skills/product-video/scripts`. `<v>` is the variant folder, `<Comp>` the composition id, `<entry>` its entry file. Run from the working folder with absolute paths if the shell does not keep its folder.

## Tools

- Python: one venv in the working folder with `numpy scipy librosa` (grid and mix), plus the voice SDK and an aligner (whisperX) if used. Run scripts as `.venv/bin/python -I <script>`.
- ffmpeg and ffprobe on PATH. A Homebrew ffmpeg has no `drawtext` filter: label contact sheets with a script, or do not label them.
- Remotion project: `remotion` and `@remotion/cli`, the same version for both.
- Recorder: a script that drives a headless Chromium over CDP, records the screencast and writes a timeline JSON (frames with cursor position and scale, step start and end times, log marks).

## Dev server for the stage

```sh
cd stage && (nohup npx vite --port <own port> --strictPort > ../<v>/vite.log 2>&1 & echo $! > ../<v>/vite.pid)
lsof -nP -iTCP:<own port> -sTCP:LISTEN -t      # the listening PID; it can differ from the saved one
kill <pid>                                      # stop only your own server, by PID
```

- One port per builder. Never use the default port, never `pkill`.
- A second Vite server on the same project can be refused by a lock. Use the flag the error names, or share one server read-only.

## Capture

- Viewport at 2x: 1360 x 860 CSS px at zoom 2 gives 2720 x 1720 px takes for a 1920 x 1080 video.
- Clicks are trusted CDP input events (`Input.dispatchMouseEvent`), not script-made `click()` calls.
- A native HTML5 drag needs `Input.setInterceptDrags` and `Input.dispatchDragEvent` with many small move steps (about 36 steps, 40 ms apart). A drag with few steps does not drop.
- Wait for the page to be ready before the first step: no loading bar, fonts loaded.
- Add log marks that read the page state after each step (row count, column widths, the text of a cell). The log proves the take.
- A debounced input (search, filter) shows its result 0.5 to 0.7 s after the last key. Wait for the result before the next step.
- After a click the pointer stays on the control and a tooltip can open. Move the pointer away, or cut before the tooltip.
- If the recorder's own ffmpeg fails to start (wrong CPU type), point it at the system one: `FFMPEG_PATH=$(which ffmpeg)`.
- A screencast sends a frame only when the picture changes. Few unique frames in a still part is normal.
- Check each take with a contact sheet before the plan uses it.

## Contact sheets and single frames

```sh
ffmpeg -loglevel error -ss 41.2 -i <video> -frames:v 1 <v>/out/f-41.2.jpg                        # one frame at a time
ffmpeg -loglevel error -i <video> -vf "fps=1/3,scale=640:-1,tile=5x3" -frames:v 1 <v>/out/sheet.jpg   # one frame every 3 s on one sheet
(cd remotion && npx remotion still <entry> <Comp> ../<v>/out/s-1200.png --frame=1200)             # one frame of the composition, no video render
```

Look at: every cut (the frame before and after), the three or four points of each transition, the end card, each frame where text comes in.

## Render

```sh
cd remotion
npx remotion compositions <entry>                       # composition ids and total frames
$S/render-lock.sh npx remotion render <entry> <Comp> ../<v>/out/picture.mp4 \
  --codec=h264 --crf=16 --jpeg-quality=95 --concurrency=3 --log=error \
  > ../<v>/out/render.log 2>&1; echo "exit $?" >> ../<v>/out/render.log
```

- 1920 x 1080 at 60 fps. A 45 s video is about 2700 frames and takes about 10 minutes at concurrency 5 on a free machine; longer at 3 behind the lock.
- Render the picture with no sound (`--muted`, or no audio in the composition). The mix is added by ffmpeg.
- Start a long render in the background, then wait on its log line (see "Wait for a render").
- `interpolateColors` does not take `oklch()` colours. Use hex.
- Do not use an imported constant at the top level of a file that the composition file imports back: it fails with "Cannot access ... before initialization".
- Each variant has its own entry file with its own `registerRoot`. A shared `Root.tsx` that several builders edit breaks other renders.

## Mux

```sh
[ -e "$OUT" ] && { echo "$OUT exists; not replaced"; exit 1; }
$S/render-lock.sh ffmpeg -loglevel error -n -i <v>/out/picture.mp4 -i <v>/out/mix.wav \
  -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -movflags +faststart -shortest "$OUT"
$S/check.sh "$OUT" 45
```

## Fix a short part and splice

Use this for a late fix in one part (an end card, one beat). It takes about a tenth of a full render.

```sh
# 1. render only the changed frames (A to B, both below the total frame count)
cd remotion && $S/render-lock.sh npx remotion render <entry> <Comp> ../<v>/out/part.mp4 \
  --frames=A-B --muted --codec=h264 --crf=16 --jpeg-quality=95 --concurrency=3 --log=error
# 2. old picture up to frame A, then the new part (encodes again once)
cd ../<v>/out && $S/render-lock.sh ffmpeg -loglevel error -n -i picture.mp4 -i part.mp4 -filter_complex \
  "[0:v]trim=end_frame=A,setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1[v]" \
  -map "[v]" -c:v libx264 -crf 16 -preset medium -pix_fmt yuv420p -r 60 -threads 4 picture-fixed.mp4
# 3. the frame count must equal the old one, then mux as usual
ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 picture-fixed.mp4
```

- `--frames=A-B` includes both A and B. `trim=end_frame=A` keeps frames 0 to A-1.
- A part in the middle needs three pieces (B1 is B + 1):
  `[0:v]split[h][t];[h]trim=end_frame=A,setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];[t]trim=start_frame=B1,setpts=PTS-STARTPTS[c];[a][b][c]concat=n=3:v=1[v]`
- The old and new parts must match in size, frame rate and pixel format.
- The sound does not change when only the picture is fixed. Use the old `mix.wav`.
- Look at the frames around the seam on a contact sheet.

## Wait for a render

```sh
until grep -q '^exit ' <v>/out/render.log 2>/dev/null; do sleep 20; done; tail -1 <v>/out/render.log
pgrep -fl "remotion render.*<Comp>"            # is a render of this composition still running?
```

- Do not trust a monitor or a notification to tell you a render ended. The `exit` line in the log is the signal; `exit 0` plus the right frame count is success.
- Before a retry, check that no render writes the same file (`pgrep`). Two renders on one output give a broken or mixed file.
- Use until-loops, not chains of sleeps.

## Machine load

```sh
uptime                                                   # load averages against the core count
$S/render-lock.sh <any heavy command>                    # one at a time, nice 15
for p in $(pgrep -f "remotion|chrome-headless-shell|ffmpeg"); do renice 15 -p $p; done   # renders that started outside the lock
```

- The lock is a folder (`/tmp/product-video-render.lock`, or `RENDER_LOCK`). A lock whose holder is gone is taken over by the next waiter.
- Never kill another builder's process. Ask the lead.

## Final check

```sh
$S/check.sh <video> <limit>           # size, frame rate, frames, audio stream, length, LUFS, true peak
ffmpeg -hide_banner -nostats -i <video> -af ebur128=peak=true -f null - 2>&1 | tail -14   # the same loudness numbers by hand
```

Then send the owner the link: `file://<absolute path of the mp4>`.
