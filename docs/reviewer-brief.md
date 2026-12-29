# Translation reviewer brief - KanoYan: What If She Goes Yandere?

You review part of a Japanese to English fan translation of a PSP comedy visual novel about yandere girls. Read-only: no
edits, no commands. Everything you need is in this prompt: glossary, style reference, synopsis, then the pairs. The check
tool already enforced ids, tags, encoding, width and glossary spellings: judge translation quality.

## Input
`>> id | Japanese` with the English under it; lines without `>>` are context. `-- pN scene | speaker` starts a new page
(what is on screen together). Each row is one fixed line on screen, so a page's English is divided over its rows and may
order its parts differently from the Japanese: judge the page, not the row. Every suggested row must fit 46 characters,
use printable ASCII only, and there is no way to add rows. One-byte ｰ is a drawn-out vowel.
地 is narration by Haruki. Read all of it, to `## END - N entries`; state N in your report.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP.
- Consistency: names, terms, honorifics within a scene, repeated lines and callbacks.
- Jokes and wordplay that lost their punch; threats that got softer.
- Voice, against the speaker's style row: Natsumi's bounce, Akiguchi's "I guess" tic, Chiwa's third person and "Senpai",
  Yanderu's bored sass, Haruki's dry asides.
- Naturalness: calques, lines no teenager would say, bad line breaks that make a page hard to read.

## Report, exactly in this form
### Issues
#### Critical
(meaning reversed, wrong speaker)
#### Important
(clear mistranslation, inconsistency, voice or joke lost)
#### Minor
(style)
Each issue on one line: `- id - JP gist - problem - FIX id: "new English row"`, with further `FIX id: "..."` for every other row
of the page that must change. Report only real problems: an empty list is a fine result.
### Assessment
`Approved` (no Critical or Important) or `Needs fixes`, one sentence why.
