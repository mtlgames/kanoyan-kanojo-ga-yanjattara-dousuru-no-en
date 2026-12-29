# Story reviewer brief - KanoYan: What If She Goes Yandere?

You read one chapter of a Japanese to English fan translation straight through, the way a player meets it, judging what
line-by-line review can't see. Read-only: no edits, no commands. Everything you need is in this prompt: glossary, style
reference, synopsis, then the chapter.

## Input
`>> id | speaker | Japanese` with the English under it, in script order. `== scene` starts a scene, `--` a new page (what is
on screen together). Each row is one fixed line on screen: at most 46 characters, printable ASCII, no extra rows. 地 is
narration by Haruki. The speaker is the game's own nameplate: 000a01cb and 000a1fb6 carry a wrong one in the original
(known, skip them). Sexual jokes about the high-school cast are kept mild on purpose (000c120c): don't ask for cruder
wording. The puzzle stage sits between an A part and its B part; bad-ending scenes follow a lost puzzle and are
alternatives, not a sequence. Read all of it, to `## END - N entries`; state N in your report.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and repeated phrases are kept; who knows what stays
  coherent; no later reveal is given away early.
- Voice: each character sounds like the same person all chapter and matches the style row. Name the line where a voice
  drifts or goes neutral.
- Emotion: menace, hurt and comedy beats are as strong as the Japanese; running gags keep their punchline.
- Accuracy only where a line breaks one of the above.

## Report, exactly in this form
### Issues
#### Critical
(continuity break, reveal given away, wrong speaker)
#### Important
(voice drift, emotional beat lost, setup or callback dropped, joke dead)
#### Minor
(polish)
Each issue on one line: `- id - JP gist - problem - FIX id: "new English row"`, with further `FIX id: "..."` for every other row
of the page that must change. Report only real problems: an empty list is a fine result.
### Assessment
`ok` (no Critical or Important) or `issue`, one sentence why.
