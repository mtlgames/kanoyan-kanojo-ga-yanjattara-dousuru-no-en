# Playtester brief - KanoYan: Kanojo ga Yanjattara Dousuru no?

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test), a session dir of your own, and a goal ("play until the first puzzle ends"). Optional:
  `--sav` (a stage save; preferred, it survives rebuilds) or `--state` to start near the scene. A savestate from an
  older build can show stale or garbled text: when the first screens of a `--state` start look wrong, say so
  instead of filing them. Never start from a debug-warp state (`tools/debug/warp.py` says why): it crashes at the scene's end.
- Turn budget (default 80 calls). Stop at the goal or the budget, whichever comes first.
- Genre notes from this file's last section, and `glossary.md` for names.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
Start a session with `play.py`, then play with `live.py`, which keeps one emulator open instead of waiting for a shared
emulator slot on every call. From the repo root, one call at a time:
```
python -X utf8 tools/skill.py play.py SESSION --rom build/kanoyan_en.iso --wait 600        # cold boot, step 0000
python -X utf8 tools/skill.py play.py SESSION --rom build/kanoyan_en.iso --state STATE.ppst --wait 30
python -X utf8 tools/debug/live.py SESSION --story 36        # read on: one finished page per shot, 12 shots per sheet;
                                                             # stops at a puzzle, choice, credits or game over
python -X utf8 tools/debug/live.py SESSION circle            # press circle, wait 60 frames
python -X utf8 tools/debug/live.py SESSION up up right --gap 40 --every 40                 # several presses, sheets
python -X utf8 tools/debug/live.py SESSION --back 2          # undo 2 steps (wrong choice, stuck)
python -X utf8 tools/debug/live.py SESSION --quit            # at the end of your run
```
Exit 3 means it still waits for a slot: call again. "did not start" with "debugger port never opened": call again. Exit 4
or `CRASH`: stop, and report the step and presses as a blocker. Don't wrap calls in `timeout`; give the shell call 10 minutes.
Each call prints one PNG path (or sheet PNGs with `--every`). Read those PNGs, then decide the next press. Never read a
PNG in the same batch of tool calls as the command that makes it. Buttons for PSP: `up`, `down`, `left`, `right`,
`circle`, `cross`, `square`, `triangle`, `ltrigger`, `rtrigger`, `start`, `select`.
- One to four presses per call. Batch presses only on a screen you understand (advancing dialogue or moving along a
  corridor); on a new screen or menu, press once and look.
- Typed text: if a box is still filling, call again with `--wait 60`. A press while text types completes the page
  instead of advancing; check the next shot before pressing again.
- Long dialogue and cutscenes: set Message Speed to 100% (side menu > OPTION; `cross` asks to apply, choose YES), then
  `--story`. Read every sheet it prints.
- `--back` then a replay reuses the step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try `cross`, `start`, then `--back` and take another
  path. Note it in the report if a real player would get stuck too.

## Watch for (each shot)
- Japanese left on screen (standing exception: the main logo `かの☆やん` itself stays Japanese with the English subtitle
  "What If She Goes Yandere?" underneath); garbage or missing glyphs; text clipped by or spilling out of its box; a line
  cut mid-word, a page ending mid-sentence where it shouldn't, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from `glossary.md` (Natsumi Osanai, Chiwa Fuyuki, Kazuha
  Akiguchi, Haruki Sakura, Yanderu, Satsuki, Yuji Tomoda), a menu label that doesn't say what the option does (check by
  choosing it), a choice whose answer doesn't match the question.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.
- Known original quirks (do not file): two lines have a wrong nameplate in the Japanese game too (one narration under
  Fuyuki in Chiwa's route, one Chiwa line with no plate); after a lost puzzle the bad ending opens on a red/green/blue
  gradient; the turn count covers the middle of "CLEAR TURN". Honorifics (`-san`, `-kun`, `-senpai`), `Onii-chan` / `Big Bro`,
  straight quotes, `--` dashes, and the coined terms `Yanderu`, `Yan Zone`, `Yan Power`, `Love Shard` are intentional.

## Genre notes (KanoYan, PSP)
KanoYan is a Japanese visual novel combined with turn-based stealth grid puzzles (Yan Zones).
- **Confirm / Cancel:** `circle` confirms and advances dialogue; `cross` cancels / backs out of menus.
- **Boot & Title:** On a fresh memstick, cold boot shows a disclaimer, then three autosave notices (press `circle`
  after ~150 frames each to clear them), then the title screen (`start` opens the main menu: STORY MODE, PUZZLE MODE,
  TUTORIAL, OPTION).
- **Story / Visual Novel controls:**
  - `circle`: complete typing / advance to next page.
  - `triangle`: open Side Menu (SAVE, LOAD, DELETE, OPTION, TITLE; does nothing while a page is typing — navigate with `left`/`right`, confirm `circle`,
    close `cross`).
  - `square`: open Backlog (`up`/`down` scroll, `cross` close).
  - `ltrigger`: Quick Save prompt (`left`/`right` to select YES/NO, `circle` confirm).
  - `rtrigger`: Quick Load prompt.
  - `select`: toggle Auto mode.
- **Yan Zone Puzzle controls:**
  - `up`/`down`/`left`/`right`: move Haruki 1 tile per turn. The yandere enemy moves each turn too; avoid her vision
    cone (white/red tiles) and reach the green `EXIT` tile (or grab the Love Shard in story puzzles).
  - `circle`: Wait 1 turn in place.
  - `ltrigger` / `rtrigger`: check Enemy Sight.
  - `triangle`: Shortest Route hint. A tap flashes only the NEXT tile, for about 12 frames; held (`"triangle*30"`), it blinks. On Haruki's own tile it
    means wait (`circle`), on a wall it means walk into the wall to break it. It is not always safe: if she catches you,
    `--back` and add a wait. Fast way: `triangle` + move pairs with `--gap 14 --every 40` shows one hint per turn.
  - `start`: Retry prompt.
  - `select`: Return to menu / pause prompt (in Puzzle Mode).
- **Menus:** Once per new menu (Title, Options, Tutorial, Puzzle Mode, Side Menu, Save/Load, Backlog), open each
  interesting entry and back out to verify all labels, help bars, and prompts make sense.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.ppst`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading).
### Notes
Controls and screens learned (which button confirms, how puzzles behaved), for the next playtester.
