# Translator brief - KanoYan: What If She Goes Yandere? (PSP, 2012)

You translate part of the Japanese script of KanoYan into English for a fan patch. It is a comedy visual novel with
puzzle stages: high-schooler Haruki gets doused in "Yan Power" by a careless angel, and the girl he is close to keeps
snapping into a yandere, chasing him through a "Yan Zone" (the puzzle) and coming back to normal with no memory of it.
Tone: fast banter and dry narration, with real menace when a girl snaps.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself; do not dispatch subagents. Read files in parts (Read with offset/limit, up to 300
lines): a whole-file read comes back cut.

## Read first
1. `docs/style-reference.md` - character voices, example pairs, layout rule. Match this voice.
2. `build/terms_<batch>.txt` - glossary rows for this batch. `glossary.md` has the rulings and the full table.
3. The first three lines of `docs/synopsis.md` for the shared setup, and for tone the English in `work/tl/b003.out.tsv`.
4. **All** your batches' Japanese, start to end, before you translate the first line: they are one whole route, with
   promises, lies and running jokes that pay off late.

## Input: `work/tl/<batch>.tsv`
`id<TAB>page<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`. Rows with the same `pN` are on screen together: translate the
page as one utterance, then divide it over the rows. The page's first row also names the scene when a new one starts.
One-byte kana (ｰ) is a drawn-out vowel. Scene names with Aパート / _A come before the puzzle, Bパート / _B after it.
- The limit is hard: characters per row (46 for normal lines). Every row needs text; no row may be blank.
- "used on N pages": the same stored line is drawn elsewhere too, so its English must also read well alone.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Printable ASCII only: straight quotes, `...`, `--`.
Copy tags such as `<fs 75>` and `</fs>` exactly where they stand.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
"(page)" problems are about the whole page. Test one line with `python -X utf8 tools/batches.py fit "text" --id ID`.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes). Don't soften the threats or the crude jokes.
- Keep the speaker audible. JP register markers carry voice and must turn into English devices, not vanish. A line any
  speaker could have said is a mistake.
- Use names and terms exactly as in the glossary. Never abbreviate a name or term to fit; reword the page instead. If
  it still can't fit without losing meaning, keep the meaning and report `LONG: id`.
- Honorifics stay (-san, -kun, -chan, Senpai, -sensei). Western name order.
- Punctuation: 「」 -> "...", 『』 -> '...', …… -> `...`, ！？ -> `!?`, ♪/～ -> `~`. A quote opens and closes on the same rows as
  the JP 「 and 」. A reading in brackets after a name (おさない なつみ) is dropped.
- Break lines at phrases, not after "the", "a", "to" or "of" when another break fits.
- Do not write that a girl "is a yandere" unless the JP says so; the word for the state is "Yan" (Yan mode, Yan Zone).

## Consistency
Never edit `glossary.md`, `tools/` or `script/`. For a recurring name or term not in the glossary, pick a form, use it
consistently, and report it.

## Synopsis (route translators only)
After your last batch write `work/tl/synopsis_<route>.md` (natsumi, chiwa or akiguchi), 25-50 lines in English: what
happens in each numbered episode, promises and lies that pay off later, how the girl's Yan state shows, the ending and
the bad ending.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
