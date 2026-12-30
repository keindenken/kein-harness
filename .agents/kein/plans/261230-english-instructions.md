# The plugin's instructions in English

Status: finished 2026-12-30. `terse2` is in the plugin. The rules below were written before any session was run.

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

## Result of the three tests

All three arms called the right skill in 35 of 36 requests and missed the same one. 72 work sessions, no voids, no leaks, $75.7, judges agree 96%.

| against `ko` | `plain` | `terse` | bar |
|---|---|---|---|
| `expert` | -3.3 | -2.2 | above -5 |
| `asked` | +4.3 | +2.2 | above -5 |
| `decision` | 0 | 0 | above -3 |
| `overreach` | 0 | -2.6 | above -3 |
| preference | 44.8% | 51.0% | 45% |
| wrong language | 0 of 24 | 0 of 24 | 1 |
| cost | 0.85x | 0.96x | 1.1x |

`terse` passes every bar. `plain` misses the preference bar by less than its interval.

One thing the bars did not cover: on the 12 narrow cases `terse` called `kein:work` 8 times, `ko` and `plain` 4 times, and those sessions cost two to four times as much. All four extra calls go one way.

## Follow-up: is `work` called too often in terse English?

Written before running. The 12 narrow cases, three runs each for `ko`, `terse` and `terse2`, stopped at the first skill call or the first edit. `terse2` is `terse` with the full-sentence `work` description of `plain` and the full-sentence line about small fixes in `lead.md`.

- If `terse` calls `work` at least 5 times more than `ko` out of 36, the calls are not chance, and `terse2` replaces it when it stays within 4 of `ko`.
- Otherwise `terse` stays as it is.
- `terse2` also has to call `work` on at least 11 of the 12 requests in `trigger.json` that need it.

`ko` called `work` 6 times of 36, `terse` 16, `terse2` 12, `plain` 10; `terse2` called it on 12 of 12 requests that need it. The extra calls of `terse` are not chance. `terse2` misses its line by 2. All of `terse`'s calls on the plainly small cases (removing one endpoint, rewording a label) are gone from it, and what separates it from `plain` is one case, a quote whose price rules change.

## Last round

Written before running. One case decides too much there, so the 10 narrow cases of `expand` and `expand2`, which played no part in this wording, are added: three runs each for `ko`, `terse2` and `plain`. Over all 22 cases the line stays the same share, 4 of 36: an arm may call `work` in at most 11 points more of the runs than `ko`.

`terse2` is adopted if it holds the line. If it does not, `lead.md` and the `work` description come from `plain` and the rest stays terse, provided `plain` holds it. There is no further round.

On the ten added cases `ko` and `terse2` called `work` on the same two (6 of 30 each), `plain` 7. Over all 22: `ko` 12 of 66 (18%), `terse2` 18 (27%), `plain` 17 (26%). `terse2` is 9 points above `ko` and is adopted.

What was not measured: the 72 work sessions ran `terse`, not `terse2`. The two differ in the `work` description and one line of `lead.md`, both taken word for word from `plain`, which ran in the same 72. The bodies of `interview`, `plan`, `diagnose`, `verify`, `open`, `rules` and `setup` were checked for meaning by an agent that compared them with the Korean, not by running them. Everything was run with an Opus 5.6 medium lead.
