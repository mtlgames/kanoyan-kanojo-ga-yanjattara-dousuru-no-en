# Playtest findings

`release.py` stops while a line here is unticked. Steps are in `work/playtest/<session>/`. Wording fixes are collected in
`work/review/fix_playtest.tsv` and go in together, so the QA tours run again only once.

## 2026-12-30, ISO b7e9d5e2, played from New Game

- [ ] rc_fuyuki 0031 - wording - "I meant it. So that's how you get one of her." does not parse
- [ ] rc_fuyuki 0031 - wording - "Then I asked what had been on my mind a while." lacks "for"
- [ ] rc_fuyuki 0020 - wording - "Fuyuki-- no, Chiwa-- gave an impish laugh.": dash spacing differs from the rest
- [ ] rc_natsumi 0031 - wording - "I opened the class door." should be "classroom door"
- [ ] rc_akiguchi 0035 - wording - the page break falls in the middle of "a good high school and a good college, and"
- [ ] rc_akiguchi 0013 - wording - "mysterious nickname of 'the mysterious masked author'" repeats itself
- [x] rc_natsumi 0017, rc_akiguchi 0022 - the bad ending opens on a red/green/blue gradient (ruled: the Japanese ISO does
  the same, `work/qa/cover_jp/flow/puzzle_fail`)
- [x] rc_akiguchi 0039 - the turn count covers the middle of "CLEAR TURN" (ruled: the Japanese ISO does the same,
  `work/qa/cover_jp/flow/puzzle_win`)
- [x] SIGSEGV loop at 00000014 when playing on from a debug warp (ruled: the Japanese ISO does the same,
  `work/crash/jp_chk_a.out`; normal play does not hit it)
