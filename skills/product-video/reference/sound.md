# Sound: voice, music, beat grid, mix

## Voice

- Provider in the example: ElevenLabs text to speech, API key in `.env`. A free plan has a small quota and asks for a credit in the video description.
- Generate the whole script as one take, so the tone is the same in every line. Generate again only when the words or the speed change.
- Speed: the provider's speed setting (1.0 to 1.2). 1.1 gave about 3.75 words a second inside the lines. Do not time-stretch a take.
- TTS text: one line per phrase. Spell a name by sound when the voice says it wrong ("Shad C N table"). Avoid word pairs the voice blurs ("star it" was heard as "start"; "give it a star" worked).
- Align the take to words (whisperX or a similar tool), then cut it into phrase clips in the middle of the quiet part between two phrases. Keep the word times of each clip: the plan uses them to land a result on a word.
- Split a line into two or three clips when each phrase has its own press ("Too wide." / "Too tight." / "Just right.").
- Proof: transcribe the voice stem of the final mix and compare it with the script. All phrases complete, words unchanged.
- Never fake a voice and never ship a different voice without telling the owner.

## Music sources

- A track from the owner, a generated track (Suno in the example), or a no-copyright track. Check the licence and note the credit.
- Reference songs from the owner are for analysis only (tempo, key, energy curve). They are never used in the video.
- What the video needs from a track:
  - groove from the first second, no intro;
  - instrumental;
  - length a few seconds over the video;
  - one clear lift near the montage or the reveal;
  - a clean end.
- Generated music: set the duration by hand to about the video length. An automatic duration gave 3 minute tracks with long intros.
- Write the mood the owner asks for into the prompt in plain words ("upbeat, not sleepy"). Example prompt shape: "instrumental, no vocals, 108 BPM, <genre>, upbeat and driving from the very first second, no intro, <drums>, <bass>, <chords>, short catchy lead, one-bar drum fill around 0:30 into the biggest section, ends with a hard stop on the last downbeat".
- Each track gets its own beat plan. Do not put a new track under a plan made for another tempo.

## Music from a screen recording

Use this when the owner cannot download the track and records the player.

- Extract: `ffmpeg -i <recording> -vn -ac 2 -ar 48000 -c:a pcm_s24le <track>-raw.wav`.
- Find the start and the end of the music: `ffmpeg -i <track>-raw.wav -af silencedetect=noise=-45dB:d=0.3 -f null -`. Trim to them.
- Check for UI noise: a click at the start (the play press), a notification sound, a second of another tab. Look at the level per 0.1 s in the first 3 s and the last 3 s, and at short high-band spikes that are not on the beat grid.
- Tell the owner what was trimmed.

## Beat grid

`python beat_grid.py <track> [--bpm <guess>] [--out tempo.json]` prints and writes:

- `beat`: one beat in seconds, from a straight-line fit through the tracked beats. A constant tempo is assumed.
- `first`: time of the first beat.
- `phase`: which of four beats carries the low hit of the bar.
- Level per second: shows the intro, the lifts and the breaks. Level per 0.1 s of the last second: shows if the end is clean.

Checks:

- "More than 40 ms off the grid" must be 0 or close to it. If not, the tempo is not constant or the tracker took the half or double tempo: give `--bpm`.
- Confirm the bar phase by the drums when the four low-hit values are close. Set it by hand in `tempo.json` if needed.

Using the grid in the plan:

- Video 0 is the last bar line at or before the first beat. If that is before the file start, add a few ms of silence.
- Beats per section = ceil(time the section needs / beat). The need is the voice line plus its gap, or the action if that is longer.
- Give spare beats in a fixed order (montage, end, opening) while the total stays 0.1 s under the limit. Assert the limit in the script.
- Results land on beats or half beats. Two presses that each carry a phrase are a whole number of half beats apart.
- A slower track gives fewer beats in the same time. Check the total after every refit.

## A track that is too short

- Find the bars: beat `first + n * beat`, bar lines every four beats from the phase.
- Compare the bars by their notes (chroma per half bar). Repeat a block of bars that ends where the same harmony starts again, an even number of bars if the harmony alternates.
- Join just before the kick of the bar line: align the two pieces on the kick with a low-band cross-correlation (search about 12 ms each way), then crossfade about 12 ms, ending about 6 ms before the kick.
- Plan the repeats so the lift and the ending hit of the track fall on the montage, the reveal and the last beat.
- Print each seam (time, shift in ms, match value) and listen for it in the first build. A match value near 1 is a clean seam.
- Never stretch or slow the track to fill the time.

## Mix

`python mix.py <plan.json> <out.wav> [--under 19] [--lufs -16] [--peak -2]`. The plan format is at the top of the script.

| Part | Target | Why |
|---|---|---|
| Whole mix | -16 LUFS integrated, true peak under -2 dBFS | Web and social players; headroom for the AAC encode |
| Voice | One gain for all phrases, 12 ms fades on each clip | The clips are cuts of one take |
| Music bed | 18 to 20 dB under the voice for every phrase, default 19 | A common rule is 8 to 10 dB; the owner found that "too much" |
| Bed level steps | Evened out by a slow gain, each change over about 0.5 s; no ramp shorter than 150 ms | A quiet intro and a loud drop both stay in range; no pumping |
| Word ducks | None | One steady level; ducks can pump |
| End | Bed fades over the last 1.3 s | Clean end on a track that runs on |
| Ticks | One for each real click, peak about -32 dBFS | Felt, not heard |
| Typing, theme or key presses | Silent | Typing sounds distract; hits on presses were rejected |
| Montage and reveal | At most 3 LU over the voice parts | No jump in loudness |
| Risers, whooshes, hits, air beds | None | Rejected as bad sound design |

- The mix script prints: loudness, true peak, voice level, bed level under the words, bed level under each phrase with the range, tick count and peak, hold after the last word, loudness per section.
- A change in the mix that the numbers call a fix can sound worse. Send the new version to the owner; do not argue from the numbers.
- When the owner sets a new level ("tone the music down"), change `--under` by 2 to 3 dB, build a new variant and log the new target.
