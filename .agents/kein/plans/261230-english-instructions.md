# The plugin's instructions in English

Status: in progress. The rules below are written before any session is run.

The prompts, skills, agents and command output of 2.0 are in Korean. Measured on Opus 5.6, English carries `lead.md` and `work` in 62% of the tokens, and English with articles and filler dropped in 53%. What is not known is whether a session does the same work under it. The owner asked for both styles to be compared and approved about $75 of sessions.

## Arms

- `ko`: the plugin at `0d58b97`.
- `plain`: full English sentences in the three prompts, `work` and every skill description; the other skill bodies are the terse ones.
- `terse`: English with articles and filler dropped wherever the meaning stays clear.

Both English arms carry the translated `kein` command and hooks. Texts: `/Users/kein/Documents/workspace/data/kein-english-261230/`.

## Tests

1. **Which skill is called.** The 36 requests of `cases/trigger.json`, all in Korean, one run each per arm on Opus 5.6 medium as the lead. The English descriptions have to be matched by requests in another language.
2. **The work itself.** The 24 cases of `cases/expand3` (12 open, 12 narrow, half Korean and half English), one run per arm, lead on Opus 5.6 medium. Grading as in `261226-expanding-requests.md`: both judges must pass an item, and a preference is asked in both orders against `ko`.
3. **Language.** In the sessions of test 2, the final report of a Korean request is in Korean and that of an English request in English. The owner's personal prompts would reach these sessions and force Korean, so the copies used in all three arms do not read the home prompt folder.

The cases of test 2 were made for the text on open requests, and they are reused because the question here is whether the translation carries over, not whether the text works.

## Bars

An English arm passes when all of these hold against `ko`:

- trigger: right in no more than 2 requests fewer of the 36
- `expert` and `asked` items: the difference is above -5 points
- `decision` and `overreach` items: the difference is above -3 points
- preference over all cases: 45% or more
- language: at most one report of 24 in the wrong language, and no more than `ko` has
- cost per session: at most 1.1 times `ko`

One run per case makes the interval of each number wide, so the bars are on the point value and the result is read as "no sign of harm", not as proof of equality. If an arm misses a bar by less than its interval, the missed test alone is run once more on that arm and `ko`, and both rounds count together.

`terse` is adopted if it passes. If it does not and `plain` does, `plain` is adopted and the remaining skill bodies are written in that style. If neither passes, the failing file is looked at before anything ships.
