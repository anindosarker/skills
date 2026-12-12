# Takes and rounds

## Files

Keep these together in the working folder of the video, in a `script/` folder:

- `facts.md`: the only source of numbers and claims.
- `brief-r<n>.md`: the brief of round n, for you or for a second model.
- `takes-r<n>.md`: all takes of round n.
- `review-r<n>.md`: the round review.
- `ban.txt`: rejected words and phrases, one per line, for `--ban`.
- `feedback.md` is the log of the owner's notes. If the project has one for its videos, use that one.

## facts.md

Write it before the first line. Check each fact on the code, the running product or the live site on the day.

```markdown
# Facts for <video> (checked <date>, at <commit or URL>)

| # | Fact | Value | What it counts | Safe to say | Do not say | Source |
|---|---|---|---|---|---|---|
| 1 | Examples in the docs | 665 | Example pages on the site | "almost 700 examples" | "700 examples", "every example" | <file:line>, <URL> |
| 2 | Examples with a one-click install | 118 | Items in the registry | "over a hundred you can install" | as the total | <URL> |

## Needs an answer
- [NEED: ...]
```

- "What it counts" stops the most common error: a true number used for the wrong thing.
- "Safe to say" holds the spoken form. The checker looks for the number of the spoken line in this file.
- A condition stays with its fact. "Up to", "on these pages", "with this setup" are part of the claim.
- What a fact implies is not a fact. "Runs a check" does not give you "gets it right".
- A claim the owner wants but the facts do not hold: do not write it and do not drop it in silence. Name it, give the nearest true line, and say what proof would allow the first one.

## Script file

One file can hold several takes. Each take:

```markdown
## Take B. My part

Voice: A developer talks to a developer. Dry and clipped. Claims the key press as "my part".
length: 45s
rate: 2.5
line rate: 3.7
facts: facts.md

### Voice lines

What if the library you're installing had a skill?
...

### Table

| # | Time | Beat | Voice | On screen |
|---|---|---|---|---|
| 1 | 0:00-0:04 | Hook | "What if the library you're installing had a skill?" | The agent's input box. The question types in above it. |
| 7 | 0:31-0:37 | Range | Music only. | Five features, one per cut. |

Words: 110. Speech: about 30 s at 3.7 words a second.

### Fact check

- Beat 6: "almost seven hundred examples" = fact 1.

Scores: ...
```

- `Voice` holds only what is spoken. A beat with no voice says "Music only.".
- `On screen` holds the picture and the text, with what happens on which word.
- The checker reads `length`, `rate`, `line rate`, `max line` and `facts` from lines like these. One set per file; flags win.
- `product-video` uses the same table without the Time column. Drop the column when the beats are timed later by the music.

## Brief for a round

A brief is short, and it is the same for you, a sub-agent and a second model.

```markdown
# Brief r<n>: <video>, <what this round is about>

## Pitch
<the one sentence the owner agreed with>

## Structure (keep this order)
1. Hook: <the owner's line, or "open">
2. ...

## Read first
- facts.md (only these facts and numbers)
- feedback.md (owner notes, newest last)
- review-r<n-1>.md
- <the liked earlier script>

## This round
<for example: "voice and rhythm on a fixed structure", or "A: persona of take 1 with the rhythm of take 4; B: ...; C: a new idea that beats both">

## Limits
- <length> hard. <rate> words a second, <min> to <max> words, end card for the last 2 s.
- Real interactions only. Each claim is true and can be shown.
- No sentence over 12 words. No praise words, no exclamation marks, no em dashes.
- No "every", "always", "zero", "first try" unless facts.md says so.

## Deliver
Write takes-r<n>.md: <k> takes, each with a different voice. Each: voice in one line, the voice lines, the table, the word count, the fact check. Then rank them in one line each and name the best single line. Do not edit other files.
```

Run it with a second model for variety, for example:

```sh
codex exec "Read script/brief-r2.md and do what it says."
```

- The second model writes takes. You run the checker and the rubric on them; its own ranking is only a hint.
- A new sub-agent with no history also works. Do not give it your favourite take.
- Rounds alternate: one model writes, the other reviews, then swap.

## Kinds of round

| Round | Goal | Ask for |
|---|---|---|
| Idea | Find the angle | 3 or 4 takes with different shapes and hooks |
| Character | Give a correct script a voice | 4 takes on one fixed structure, each with a different persona |
| Parts | Join the best parts | A: persona of X with rhythm of Y. B: the same with a stronger close. C: a new idea that beats both. Plus 6 hooks and 6 closes. |
| Final | Polish | 2 finals, no sentence over 12 words, full table, fact check per line |

Skip a kind when the takes already pass it. Go back to "Idea" when the owner says the pitch is missed.

## Round review

```markdown
# Review of round <n>

Good: <the strongest idea, in one or two lines, with the line quoted>

Picks:
- Best persona: <take>, because <reason>.
- Best rhythm: <take> ("<line>").
- Best line: "<line>".

Fix in the next round:
- <problem, with the line quoted, and what to do>

Ask:
- <the takes and the parts to deliver>
```

Things the review looks for every time:

- Does the close pay off the hook and sell the product? A funny last line that does not sell is not a close.
- Does each joke work for any viewer on the first listen?
- Does the range beat feel big, and is it free of jokes?
- How many seconds have voice? Fill the gap or name the music moment.
- Is every number still the right number for the thing it is said about?

## Feedback log

Append in the same turn as the owner's reply:

```markdown
- <date>, round <n>: "<the owner's words>". Action: <what changed>.
```

- A rejected idea is a rule for all later rounds, not only the next one.
- An approved line is fixed. Later rounds write around it.
- When the owner writes a script or a line, keep it word for word. If it does not fit the clock, the owner chooses: a faster read, a longer limit or fewer words.
