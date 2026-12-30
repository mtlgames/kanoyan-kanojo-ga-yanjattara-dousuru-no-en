# Playtest findings

`release.py` stops while a line here is unticked. Steps are in `work/playtest/<session>/`. Wording fixes are collected in
`work/review/fix_playtest.tsv` and go in together, so the QA tours run again only once.

## 2026-12-30, ISO b7e9d5e2, played from New Game

Ticked wording lines are fixed in ISO 3950c2a6.

- [x] rc_fuyuki 0031 - wording - "I meant it. So that's how you get one of her." does not parse
- [x] rc_fuyuki 0031 - wording - "Then I asked what had been on my mind a while." lacks "for"
- [x] rc_fuyuki 0020 - wording - "Fuyuki-- no, Chiwa-- gave an impish laugh.": dash spacing differs from the rest
- [x] rc_fuyuki 0108 - wording - "Beyond the fence, at the very edge of the roof / Chiwa had been crouching." needs a comma
- [x] rc_fuyuki 0099 - wording - "Farther. The Yan Zone will take you again." reads as a statement, not a warning
- [x] rc_fuyuki 0118 - wording - "Maybe that's a kind / of Yan mode, too." breaks early
- [x] rc_fuyuki 0089 - wording - "Huh? Why am I / making excuses like this?" breaks early
- [x] rc_fuyuki 0118 - wording - "headlock!?!" should be "!?"
- [x] rc_akiguchi 0117 - wording - "the talk of the day" should be "the talk of the town"
- [x] rc_akiguchi 0095 - wording - "said this:" stands alone on its page
- [x] rc_natsumi 0203 - wording - "Something hit me while I was eating lunch yesterday." reads as if an object hit him
- [x] rc_natsumi 0031 - wording - "I opened the class door." should be "classroom door"
- [x] rc_natsumi 0046 - wording - "And who was it but my little sister, Satsuki." is a broken idiom
- [x] rc_natsumi 0057 - wording - "how long has it been since going home with Natsumi even came up?" is hard to parse
- [x] rc_akiguchi 0035 - wording - the page break falls in the middle of "a good high school and a good college, and"
- [x] rc_akiguchi 0013 - wording - "mysterious nickname of 'the mysterious masked author'" repeats itself
- [x] rc_natsumi 0017, rc_akiguchi 0022 - the bad ending opens on a red/green/blue gradient (ruled: the Japanese ISO does
  the same, `work/qa/cover_jp/flow/puzzle_fail`)
- [x] rc_akiguchi 0039 - the turn count covers the middle of "CLEAR TURN" (ruled: the Japanese ISO does the same,
  `work/qa/cover_jp/flow/puzzle_win`)
- [x] SIGSEGV loop at 00000014 when playing on from a debug warp (ruled: the Japanese ISO does the same,
  `work/crash/jp_chk_a.out`; normal play does not hit it)
