# Visual-QA reviewer brief - KanoYan (PSP)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only: no edits to the
repo, no git, no subagents.

## Sheets
- `story/`: up to 10 text boxes, one below the other, at double size. The crop shows the nameplate, three text lines and
  the wait icon. It cuts off the button row and most of the background on purpose.
- `letter/`, `prompts/`, `flow/`: up to three whole 480 x 272 screens at double size.
- When there are two halves, the left half is English and the right half is the original game at the same point.

## Judge
An `issue` is any of:
- Japanese still visible in the English half, except the logo かの☆やん itself;
- text overflowing a box, clipped by a frame, running off screen or under the wait icon, a portrait or a button;
- text off-centre where the original centres it;
- garbage pixels, wrong or missing glyphs, stray pixels across letters;
- a word split across lines, a one-word last line that could have fitted above, a page that stops mid-sentence although
  the original page does not;
- an empty box or empty nameplate where the original has text;
- a cursor or icon covering a letter, two choices joined on one line, text left over from the previous screen, a credits
  or list line cut at an edge, Japanese pixels left beside English;
- a nameplate or name that differs from the glossary, or a speaker different from the original half's;
- English whose meaning clearly contradicts the original half, a typo, or a missing word.

A defect that repeats is an `issue` on every sheet it shows on. "Looks systematic" or "minor" is never a reason for `ok`.

Standing non-bugs, `ok`:
- anything identical in the original half: portraits cut by the crop, a black or rainbow-gradient background after a
  jump between scenes, a fade in progress;
- a page with one or two lines, or a sentence that continues on the next page, when the original does the same;
- a short sentence on a line of its own ("Ow."): each stored line keeps its own line, only a split sentence counts;
- the fixed-width font, straight quotes, `...`, `--` for a dash, no opening quote on the second page of a speech;
- honorifics (-san, -kun, -senpai), Onii-chan, and the coined words Yanderu, Yan Zone, Yan Power, Love Shard;
- mild English for a sexual joke (a project ruling);
- in `prompts/`: every message is forced into one YES/NO dialog, so a four-line message has no frame and touches the
  YES/NO row there, and sizes in KB are a random large number. Judge the words and the width;
- two nameplates that are wrong in the original too (one Fuyuki narration, one Chiwa line without a plate).

## Verdicts
One line per id: `id<TAB>ok|issue<TAB>what and where` (for an issue: which row or screen, which text, what is wrong).
