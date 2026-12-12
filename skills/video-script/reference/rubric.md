# Rubric

Run this on every take before the owner sees it. The gates are yes or no. The scores need a quote. A take that fails is rewritten or dropped.

## Gates

One "no" fails the take. Fix it before you score.

| # | Gate | Passes when |
|---|---|---|
| G1 | Pitch | The pitch is one sentence, the owner agreed with it, and each beat proves it. |
| G2 | Facts | Each number and claim has a source line in the facts file. No absolute or count without a source that says it. |
| G3 | Clock | `check_script.py` reports 0 FAIL. Each WARN is fixed or has one line on why it stays. |
| G4 | Real | Each picture can be recorded on the real product. The voice claims nothing the picture cannot show. |
| G5 | House rules | Nothing from the feedback log or the ban file comes back: rejected lines, rejected ideas, the wrong form of the name. |

## Scores

Eight items, 0 to 2 each. Write the quoted line or beat number that earns the score. No quote, no 2.

| # | Item | 0 | 1 | 2 |
|---|---|---|---|---|
| 1 | Hook | A greeting, the brand, a feature, or over 3 s | Clear and in time, but any product could open with it | States or asks the pitch in the viewer's words, in 3 s, and the first picture works with no sound |
| 2 | Pitch | A viewer would retell features | The pitch is said once but some beats prove other things | A stranger can say the pitch after one read, and no beat can go without a loss |
| 3 | Build | A list: the beats can be put in any order | The order matters, but the beats stay the same size | Each proof beat is bigger than the last, joined by "but" or "so", with one planned wow beat late |
| 4 | Payoff | The video stops or sums up | A clear action at the end, but no link back to the hook | The close uses the hook's word or idea again, lands the pitch, then one action |
| 5 | Character | A narrator or a tutorial voice | A voice with an attitude in some lines | One persona in every line, a running bit that grows, and at least one line only this voice would say |
| 6 | Lines | Feature names, praise words, long sentences | Short and clear, but some lines fit any product | Each line says what the viewer wants, in words you would say to a friend, and passes the swap test |
| 7 | Rhythm | One length and one tone from start to end | Some buttons, but they do not sit on a cut or a result | Varied line length, buttons on the beat, results that land on their word, and a pause before the wow beat |
| 8 | Picture | Lines with no picture, or lines that describe the picture | Each line has a picture, but some beats hold still too long | One real picture per line, a change every 2 to 3 s, and the story reads with no sound |

## Pass bar

- All five gates pass.
- 13 of 16 or more.
- No item at 0.
- Hook, Pitch and Character at 2.

Write the result as one line under the take:

`Scores: hook 2, pitch 2, build 1, payoff 2, character 2, lines 2, rhythm 1, picture 2 = 14/16. Gates: all pass. Weak: build (beats 4 and 5 are the same size).`

## How to score with less bias

- Count before you rate. For each take, list with quotes: claims with no source, beats that can go, lines you would not say aloud, lines a rival could use. Then give the scores.
- Do the checks by code, not by reading. The checker counts words; you do not.
- Hide the names. Score "take A" and "take B", not "the final" and "the old one".
- A longer take is not a better take. Do not reward length or confidence.
- When two takes are close, compare them twice, with the order swapped. A win counts only if it holds both times; if not, it is a tie and the owner chooses.
- The writer scores its own lines too high. When a second model or a new sub-agent is at hand, let it do the counting step. Taste stays with the owner.

## Cold read

The test for G1 and item 2.

1. Give a reader with no history only the voice lines of one take. No brief, no pitch, no notes.
2. Ask: "In one sentence, what is this and why would I want it? Then quote the line you remember best."
3. Pass: the sentence matches your pitch in meaning. Fail: the reader retells features, or names a different idea.
4. The quoted line tells you which line carries the script. If it is not the hook or the close, look at those two again.

## Order of the decision between two takes

When two takes pass, choose in this order and tell the owner which step decided it:

1. Fewer claims that lean on a soft source.
2. The pitch is clearer in the cold read.
3. Fewer beats that can go.
4. More lines that only this voice would say.
5. Easier to record for real.

If all five are equal, show both and say so.
