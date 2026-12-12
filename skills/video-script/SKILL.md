---
name: video-script
description: Writes the script for a short promo, launch or intro video (15 to 90 s) so that it sells one idea in a voice with character. Finds the pitch in one sentence first, writes hooks for the first 3 seconds, builds the beats to a payoff, fits the words to the length, checks every claim, then writes several takes, scores them and rewrites until one passes. Use when the user asks for a video script, voiceover lines, a hook, a promo or launch script, or for new or better takes of a script. The product-video skill calls it for its script step.
argument-hint: "[product or feature] [length limit, e.g. 45s]"
---

# Video script

Arguments: `$ARGUMENTS`. The owner is the user who asked for the script. The loop:

brief and facts > pitch > hooks > takes > check > score > critique and rewrite > show > log the feedback

A script passes when it sells one idea, sounds like one person, fits the clock and holds no claim that is not checked. The owner sees a script only after it passes.

Reference files, read when the step starts:

- `reference/hooks.md`: hook formulas, the three layers, hooks that fail.
- `reference/structure-and-voice.md`: shapes, the jobs of the beats, persona, button lines, callbacks, lines that sound written by a machine.
- `reference/rubric.md`: the gates, the scores, the pass bar, the cold read, how to compare two takes.
- `reference/takes-and-rounds.md`: the script file, the facts file, the brief for a second model, the round review.
- `reference/field-patterns.md`: moves from real launch videos and creator reels: who carries the words, openings, middles, closes.
- `reference/worked-example.md`: two real scripts for one product, with the rejected lines and the reasons.
- `reference/sources.md`: where the rules come from.
- `scripts/check_script.py`: the checks by numbers. Call it as `~/.claude/skills/video-script/scripts/check_script.py`.

## Rules for the whole loop

- Pitch before lines. No line is written until the pitch is one sentence and the owner agrees with it.
- Facts before lines. Every number and claim comes from the facts file. Nothing from memory.
- Never one take. Write three or more takes that differ in idea or voice, not in wording.
- The script counts, the rubric scores, the owner judges. A pass means "good enough to show", not "good".
- When the owner writes or approves a line, it is used word for word. The owner's hook beats your alternatives.
- Every owner note goes into the feedback log in the same turn. Read the log before each round.
- No personal details in scripts, examples or demo data.

## 1. Brief and facts

- Get in one message, only what is missing: the product, the viewer, where the video runs, the hard length limit, the one action at the end, and what can be shown for real.
- Study the product before any idea: its docs for the feature, the running app, earlier videos and the feedback log. A script written from the feature list misses the pitch.
- Write `facts.md` first (template in the reference). Each fact has its value, what it counts, the words that are safe to say, the source and the date of the check.
- A fact that is not found is `[NEED: ...]` and a question to the owner. Never invent a number, a quote or a result.

## 2. Pitch

- Write the pitch as one sentence a stranger can repeat: what this is and why the viewer wants it. Example: "A library built for AI agents: you prompt, and the agent gets it right."
- The pitch is the big idea. It is not a feature and it is not a list of features.
- Take it from the owner's own words when they gave some. If you had to write it, give the owner two or three candidates in one message and wait for the choice.
- Name the thing the audience talks about now, by its name. If the hot topic is "skills", the script says "skill"; a link on screen is not enough.
- Test: read each planned beat and ask "does this prove the pitch?" A beat that proves something else goes out.

## 3. Hooks

- The hook is the pitch, turned into a question, a result or a small scene. It lands in the first 3 s.
- Write ten first lines from four or more formulas (see the reference). Cross out the first idea and any two that say the same thing. Keep three.
- Write question hooks and claim hooks ("It can now do X in Y."). Keep one of each kind in the three.
- Put proof in the first second when you have it: the end result on screen, or a true number that counts up.
- Each hook has three layers that say the same thing: the first picture, the spoken line, and 3 to 7 words on screen. It must work with the sound off.
- The hook is about the viewer. No greeting, no logo, no product name first. The name can wait for the reveal.
- The hook plants one word or idea that the close pays off.
- A hook that needs an explanation is not a hook. Clear beats clever in second 1.

## 4. Structure

- Choose a shape from the reference: big question, result first, the viewer's list of wants, problem and fix, or today and tomorrow.
- One idea per beat: one voice line, one picture. A beat with two ideas is two beats.
- The beats build. Each proof beat is bigger than the last: a bigger result, less work for the viewer, or a wider range.
- Join beats with "but" or "so". If only "and then" fits, the order is a list, not a story.
- A claim gets its proof in the next shot. No claim waits.
- When the middle is flat, add one "but" beat that names what still goes wrong without the product. It restarts attention.
- Plan one wow beat (the widest range or the largest number) and put it late. It gets no joke.
- A montage has a voice line over it, or it is a planned music moment. Say which.
- The close pays off the hook and lands the pitch. Then one action, on screen and held. Show the action being done.
- Decide who carries each line: the voice, a real typed input shown large, or a text card. A voice line that only repeats the picture goes out.
- The hook and the close are also on screen as text, so the video works with no sound.

## 5. Voice and character

- Write the persona in one line before the lines: who speaks, to whom, with what attitude. Example: "A developer who talks to another developer. Dry, sure, a little cheeky." A narrator or a tutorial voice has no character.
- Give the voice one running bit that grows through the script. Example: the speaker's own share of the work gets smaller in every beat.
- End a section on a button: one to four words that land on a beat or a cut ("There it is." "Just right." "That's my research.").
- Say what the user wants, not the name of the feature: "Put the names in alphabetical order.", not "Sorting.".
- Quote what the user says or types ("Install it in my app."). Short quoted asks also read well on screen.
- A joke must work for every viewer on the first listen. An insider joke or a mild joke goes out.
- Most lines are plain and specific. Too many punch lines make none of them land.
- Swap test: if a rival's video could say the line unchanged, write it again from a fact.
- Read every line aloud at speed. Cut what you would not say to a friend.

## 6. Word budget

Set the budget before the lines are written. Words = limit in seconds x rate.

| Length | Normal read, 2.5 words a second | Fast read, 2.75 | Beats |
|---|---|---|---|
| 15 s | 37 | 41 | 3 to 4 |
| 30 s | 75 | 82 | 5 to 8 |
| 45 s | 112 | 124 | 7 to 13 |
| 60 s | 150 | 165 | 9 to 15 |

- These rates are for video time. Inside a line a voice runs at 3.0 to 3.5 words a second, about 3.75 at voice speed 1.1.
- A creator reel with a face talks wall to wall at 3.6 to 4.1 words a second. A product video does not: the product must be watched.
- A video with no voice is a valid choice. Its text cards need 0.33 s a word or more.
- Measure the real voice when you can: one take, words divided by seconds. Put the rate in the script file.
- Go 10 to 25% under the budget when the picture needs time to be watched.
- No sentence over 12 words. The hook is about 10 words: it must be said in 3 s.
- Keep 1.5 s or more after the last word for the end card.
- If the voice fills less than 60% of the video, add lines or mark the music-only beats as planned.
- Write numbers as they are said ("almost seven hundred"), so the count is true.

## 7. Write the takes

- Three or four takes on the same pitch and facts. Each has a different persona, hook or shape. Give each a name and its voice in one line.
- Each take in the script file format (see the reference): the voice lines first, as the viewer hears them, then the table `# | Time | Beat | Voice | On screen`, then the word count and the fact list.
- A second model gives real variety. Write a brief file (template in the reference) and run it, for example `codex exec "Read <brief.md> and do what it says."`, or use a new sub-agent with no history. The brief names the files to read, the fixed structure, the limits and the output file.
- Do not average the takes. Keep each one sharp so the review can pick parts.

## 8. Check and score

- Run `check_script.py <file> --length <s> --facts facts.md`. Fix every FAIL. Read every WARN and either fix it or write one line on why it stays.
- Fact gate: under each take, list each claim with its source line in `facts.md`. A claim with no source is cut, or changed to the nearest true claim.
- No "every", "always", "never", "zero", "first try", "by default" or a count ("one prompt") unless a source says exactly that. Keep the condition of a fact with the fact.
- Know what each number counts. Two true numbers for two different things are easy to swap.
- Score each take with `reference/rubric.md`: five gates, then eight scores of 0 to 2, each with the quoted line that earns it.
- Pass bar: all gates pass, 13 of 16 or more, no 0, and 2 for the hook, the pitch and the character.
- Cold read: a reader with no history reads the take once and writes the pitch in one sentence. If it does not match yours, the take fails.

## 9. Critique and rewrite

- Write a short round review (template in the reference): the best persona, the best rhythm, the best single line, and what fails in each take, with the lines quoted.
- Build the next round from parts: the persona of one take with the rhythm of another. Name the parts in the brief.
- Fix the lowest score first. Change a line because a check, a score or the owner named a problem, not because it is different.
- Ask for alternatives of the weak parts only: six hooks, six closes. Keep the parts that already work.
- Stop when two takes pass. After four rounds with no pass, show the best take with its scores and say what blocks it.

## 10. Show and log

- Show two finals. For each: the name and voice in one line, the voice lines as heard, the table, words and read time, the fact list, the scores, and two spare hooks.
- Say what is not checked or not decided. Do not say that a take is great.
- Wait for the owner's yes before any voice, storyboard or build starts.
- Append the owner's reply to `feedback.md` in the same turn: date, round, the owner's words, the action taken.
- A rejected line or idea becomes a rule for all later rounds. Put rejected words in a ban file and pass it with `--ban`.

## Gotchas

- The script that explains the features is correct and flat. Rounds that start from the feature list fail on "missed the pitch"; go back to step 2.
- A good button line can still fail as the close. The last spoken line sells the product, not the joke.
- A script with no spare time is a risk: one slow line moves every line after it. Say so in the notes.
- A sentence split over two beats needs a pause of 0.35 s or less between the halves.
- The same model scores its own lines too high. Use the quoted proof, the cold read and the checker, then let the owner judge.
- A second model does not know the facts. Its brief names the facts file as the only source, and its output goes through the same gate.
- The product name is written as the owner writes it. No version words in the voice.
