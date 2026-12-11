# Script and storyboard

## Word budget

The normal and fast rows were measured on a TTS voice in the example project. The calm row is a common rule for voiceovers.

| Read | Words a second inside the lines | Words a second with the gaps | Words in 45 s |
|---|---|---|---|
| Calm (tutorial rule) | 2.2 | about 1.9 | about 85 |
| Normal | 3.0 to 3.5 | 2.5 to 2.75 | about 112 |
| Fast (voice speed 1.1) | about 3.75 | about 2.75 of video time | about 124 |

- Speech time of a line = words / rate inside the lines. Add a gap of 0.3 to 0.45 s to the next line.
- A slot is the time of the beats that the line owns. A line fits when speech time plus 0.3 s is under the slot.
- Long words cost more than the count says ("alphabetical" is five syllables). Check the tight lines by syllables.
- A pause inside a line (an ellipsis, a full stop between two phrases) costs about 0.3 s.
- Keep 1.5 s or more after the last word for the end card.
- The example: 124 words, 33.1 s of speech, a 39.9 s take, in a 44.85 s video with a 2.26 s end hold.
- A script with no spare beat is a risk: a late line moves every line after it. Say so in the notes.

## Script table

| # | Beat | Voice | On screen |
|---|---|---|---|
| 1 | Opening | "When you open a table, what do you expect to just work?" | A full table on a soft colour field. The question shows above it. |
| 4 | Sorting | "Put the names in alphabetical order." | Open the column menu, choose "Sort ascending". The names change places. |
| 9 | Density | "Too wide. Too tight. Just right." | Three density presses, one per phrase. |
| 12 | Name reveal | "That's <product>, the open-source <thing> that does it all for you." | Pull back. The name shows in the centre as it is spoken. |
| 13 | End card | "Check it out and give it a star." | The address and a star button under the name. Hold. |

Rules that came from rejected scripts:

- Give each feature its own interesting line. Do not name features one after another.
- The product name can wait for the reveal. A question or a small scene opens better than the name.
- A montage of small features needs a voice line over it. A montage with music only feels empty.
- A sentence split over two beats keeps its pause at 0.35 s or less.
- Words that sound written by a machine: "seamless", "powerful", "effortless", lists of three, "Not just X. Y.", a question the next line answers.
- Use the name of the product as the owner writes it. No version words in the voice.

## Storyboard folder

`ref/storyboard/<variant>/`:

- `storyboard.png`: all frames on one sheet, with the voice line and the beat numbers under each frame.
- `frames/`: one image per beat, plus extra frames for presses inside a beat (`t1`, `m1`).
- `notes.md`: the sections below.
- The script that captures the frames and the script that builds the sheet stay in the working folder.

## notes.md template

```markdown
# <product> intro, storyboard <variant>: <one line on the idea>

- Board, script, base version, length of the cut grid, tempo.
- Stage of this work: storyboard only, or built.

## What changed from <base>
## Length
(the grid, the measured read rates, then the table)
| # | Beat | Track beats | Time | Slot | Words | Speech at 3.5 w/s | Speech at 3.0 w/s | Fit |
## Results that land on a beat
## On-screen text
## Camera
## Background motion
## Sound plan
## Takes
(one line per take: URL options, what it records, where the cuts are)
## Checked on the real product
(each shown behaviour with the value seen and the source file and line)
## Features that are not as the script says
| Script | Fact | What the board shows |
## Review
### Round 1
| Finding | Fix |
### Round 2
| Finding | Fix |
## Not shown
## Open for the video build
## After the build
(added after the render: file, size, length, voice, music, mix numbers, differences from the board, how to fit a new track)
```

## Review checklist for the builder

Picture:

- Every frame is a real capture. No loading state where the script asks for a full page.
- One clear subject per frame, in the centre. Text is not on moving parts and not on a background it vanishes on.
- No mostly empty frame after a filter or search. No row, column or word cut by a crop or by the frame edge.
- Zoom only when a control or a result is too small to read. One framing for a run of beats is better than a push on every beat.
- Something always moves: a slow background, a slow camera drift.
- Each shot becomes the next one (a match cut, a shape that turns into the next shape). No cross dissolves.
- Words slide up in place, one after another. No bounce, no letter fades.
- The viewer can always tell which feature is on screen: a label that changes with each line.
- The frame of the video does not hide the product's own look: a theme change must be seen on the whole page.
- The end card is readable, centred and still. It carries the address and one action.

Story and sound:

- Hook in the first second. One beat per voice line. The end is a call to action.
- Each result is named with the beat it lands on.
- The sound plan names the track or says it is open, the bed level, the clicks, and what is not used.
- Every owner note in `feedback.md` is either met or listed as not met with the reason.

Truth:

- Each claim and each on-screen value is checked on the running product.
- No personal details in the demo data.
