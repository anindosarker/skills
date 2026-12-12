---
name: product-video
description: Makes a short product intro or demo video with voice and music, from script to final file. Covers the script, a storyboard, real recorded interactions, cuts on the beat of the music, a Remotion render, the sound mix, checks by numbers and fast variants. Use when the user asks for a product video, intro video, demo video, launch video or promo, or for a new version or variant of one.
argument-hint: "[product or page] [length limit, e.g. 45s]"
---

# Product video

Arguments: `$ARGUMENTS`. The owner is the user who asked for the video. The loop:

script > storyboard > capture > beat plan > render > mix > check > deliver > log the feedback > next variant

The example in this skill is a 45 s intro for a table library: 13 beats, 124 spoken words, 80 beats of music at 107 BPM, 1920x1080 at 60 fps.

Reference files, read when the step starts:

- `reference/script-and-storyboard.md`: word budget, script table, storyboard notes template, review checklist.
- `reference/sound.md`: voice, music sources, beat grid, track edits, mix targets.
- `reference/commands.md`: capture, Remotion, ffmpeg and wait commands.
- `scripts/`: `render-lock.sh`, `beat_grid.py`, `mix.py`, `check.sh`. Call them as `~/.claude/skills/product-video/scripts/<file>`.

## Rules for the whole loop

- The length limit is hard. Get it from the owner before the script. Every plan step asserts it.
- Real product only: every picture is a real state of the real UI, reached with real clicks, keys and drags. No mock UI, no faked keys, no hidden tooltips.
- Every claim in voice or text is true for the product. Check each one in the code or the running app.
- Picture first, sound last. The sound is built from the final beat plan, never placed by hand.
- Never overwrite a rendered video. A new variant gets a new name.
- One heavy render at a time on the machine, through `render-lock.sh`.
- The owner judges by eye and ear. No judge agents: they measure sound but cannot hear it, and they lack the taste.
- Every owner note goes into the feedback log in the same turn.
- Demo data has no personal details: invented names, `example.com` addresses.

## Folders

- Working folder inside the project, for example `intro-video/`: `stage/` (the page to record), `rec/` (recorder and takes), `remotion/` (render project), `music/`, and one folder per variant (`v7-1/`: plan, mix, build script, `out/`).
- Deliverables folder, where the owner looks: the mp4 files, `feedback.md`, `ref/` (scripts, storyboards), `handoffs/`.
- Working files stay in the working folder, not in a temp folder. A later session must find them.
- Secrets (the voice API key) stay in `.env`. Load it; never print it.

## 1. Script

- Write the script with the `video-script` skill (`~/.claude/skills/video-script/SKILL.md`): pitch first, hooks, several takes, fact gate, scores. The rules below are the short form.
- One table: `# | Beat | Voice | On screen`. One voice line per beat, one idea per line.
- Budget the words before the lines are written: limit in seconds x 2.5 words. A fast read stretches that to x 2.75. Example: 124 words in 44.9 s.
- Lines are short, casual and specific. A line says what the user wants ("Put the names in alphabetical order."), not the feature name ("Sorting.").
- No marketing words, no lists of three, no rhetorical setups, no counts or "by default" unless checked.
- Open with a hook in the first second. End on a call to action with a hold of 1.5 s or more after the last word.
- When the owner writes or approves the lines, they are used word for word. If they do not fit, the owner chooses: a faster read, a longer limit, or fewer words.

## 2. Storyboard

- Required before any build of a new picture. A build without a board gave the worst version of the example project.
- Not needed when only the music, the voice or the mix changes.
- One board image with one frame per beat, plus `notes.md` (template in the reference). Every frame is a real capture of the stage page.
- The notes hold the length table: beat, slot, words, speech time at two read rates, fit. Flag the tight lines.
- The builder reviews its own board against the feedback log and the checklist: two rounds, each a table of finding and fix. Then the owner gets the board.
- List every place where the script does not match the product, with what the board shows in its place.
- Several boards at once help the owner choose: give each to its own builder.

## 3. Stage and capture

- Build a clean stage page: only the product UI, no site header or sidebar, room for large text above it, realistic and colourful data.
- Drive the options by URL (features on, width, hidden parts, theme, server delay) so each take is one URL plus a list of steps.
- Record with a scripted browser recorder that writes a timeline: step times, cursor path, press times. Use trusted input events.
- Record at 2x the output size. Use one take per run of action, and short takes for montage shots.
- Find each result by frame difference in the take (the moment the picture changes or settles), not by the time of the key or click. Debounced filters and server loads land later than the input.
- Take timing changes with machine load. The plan maps takes to the grid by anchors, so a take is never timed by hand.
- Start your own dev server on its own port. Keep its PID and stop only that PID.

## 4. Beat plan

- Choose the track, then run `beat_grid.py <track>`: tempo, time of the first beat, bar phase, level per second.
- One plan script writes two JSON files: one for the picture and one for the sound. A new track or a new voice take is one more run of it.
- The number of beats per section comes from the length of its voice line plus its action. Spare beats go to the montage and the end card while the total stays under the limit.
- Video time 0 is a bar line of the track.
- The result lands on a beat or half beat, not the click: sorted rows, the dropped column, the theme flip, the name.
- Speed ramps go through cursor travel. Results play at real speed.
- Put the lifts of the track on the big moments (montage start, name reveal) where the track allows it.

## 5. Render

- A Remotion composition reads the plan JSON. Each variant has its own entry file, its own plan file and its own output folder.
- Render the picture alone (h264, CRF 16), then mux the mix with ffmpeg. Commands in the reference.
- Every heavy command goes through the lock: `render-lock.sh npx remotion render ... --concurrency=3`.
- Before the full render, render a few single frames at the risky times and look at them.
- A fix for a short part: render only those frames and splice them in. Do not render the whole video again.

## 6. Voice and mix

- Voice: one TTS take of the whole script (ElevenLabs in the example), cut into phrase clips in the middle of the pauses. The same voice for all variants.
- To read faster, use the speed setting of the voice (1.1 in the example). Do not time-stretch.
- If voice generation is blocked, report at once. Never fake the voice.
- `mix.py <plan.json> <out.wav>` builds the mix and prints the numbers. Targets:
  - mix at -16 LUFS, true peak under -2 dBFS;
  - music 18 to 20 dB under the voice for every phrase (default 19), no word ducks, fade out over the last 1.3 s;
  - one quiet tick for each real click (peak about -32 dBFS), none on typing;
  - no risers, whooshes, hits or air sounds unless the owner asks.

## 7. Check by numbers

Run `check.sh <video> <limit>` and read the output of `mix.py`. A video goes to the owner only when all of these hold:

- length under the limit, frame count equal to the plan, audio stream present;
- loudness -16 LUFS within 0.5, true peak under the ceiling;
- music 18 to 20 dB under the voice for every phrase;
- hold after the last word 1.5 s or more; no pause over 0.35 s inside one sentence;
- the voice stem, transcribed, equals the script word for word;
- a contact sheet of the key moments shows no empty frame, no cut text and no overlap.

Report each number as measured. If a check was skipped, say so.

## 8. Deliver and log

- Send the owner a `file://` link the moment a video passes the checks, with two or three bullets: length, levels, what is not done. Do not wait for the other variants.
- The owner's reply is the review. Append it to `feedback.md` in the same turn: date, version, the owner's words, the action taken.
- `feedback.md` is the checklist for every later build. Each builder reads it first.
- After the build, add an "After the build" section to the storyboard notes: file, length, read speed, levels, differences from the board.

## 9. Variants and parallel builders

- Name: `<product>-intro-v<major>-<n>[-<suffix>].mp4`. New picture: new number. Same picture with a change: a suffix (`-r2`, `-<track>`).
- The build script stops if the output file exists. Use `ffmpeg -n`, never `-y`, for the final file.
- Independent variants (same picture with three tracks, or two boards) go to parallel builders: one builder, one folder, one composition entry and one output name each.
- Collect the owner's notes for a round, then send each builder one message.
- Stop a builder when the owner moves on from its version.

## Machine load

- All builders share one lock: `render-lock.sh <command>` waits its turn and runs the command at nice 15.
- Remotion at `--concurrency=3`. Capture, render and encode all count as heavy.
- Check `uptime` before a render. If the load is high, wait.
- Tell every builder these rules in its brief. A render that started before the rule keeps its old settings.

## Gotchas

- Duplicate renders: a retried or restarted command can write the same output file as a render that still runs. Look for a running render of that file first, and give each run its own output and log.
- Background monitors do not always fire. Make the render command write its exit code to a log, and wait on that line in a loop. Then count the frames of the output.
- A message reaches a busy builder only after its turn ends.
- A late fix in the base composition does not reach the copies made before it, and a fix in a shared file changes every variant that imports it on its next render. Port or announce the fix, then render only the changed frames again and splice.
- Music from a screen recording: extract the audio with ffmpeg, trim the silence, and check for UI sounds before the fit.
- A track shorter than the video: repeat whole bars and join on the kick (see the sound reference). Never stretch the track.
- TTS says the product name wrong: spell it by sound in the TTS text. Transcribe the take to prove the words.
- A measured mix can still sound bad. When the owner's ear and the numbers disagree, the ear wins; write the new target into the feedback log.
