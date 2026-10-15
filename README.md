# Consent Quest — pygame prototype

Two modes, one game:

- **Learn (education mode)** — a visual-novel level, *The Free Flashlight*. The player first works undercover for a data broker (Vex at Shadowmart Data Co.) and decides how to profit from a flashlight app's location feed, then switches sides to play Sam, the user who installed it. Teaches WHAT / WHO / WHY / HOW LONG, inference, data minimisation and purpose limitation. Fixed, hand-written content.
- **Play (preference game)** — the Data Bazaar. Five quick-fire deals give a first-read archetype, then 12 two-offer deals. Every answer is written straight to `observations.jsonl` in the v0.1.0 contract, and a `profile.json` is written at the end.

## Run

```bash
pip install -r requirements.txt
python main.py
python main.py --rounds 6 --seed 42        # shorter, reproducible session
python main.py --provider generated        # template-generated deals instead of the bank
```

Controls: mouse, or number keys for answers; Space / Enter / click to advance dialogue; Esc returns to the menu (answers already given stay saved).

## Output

```
output/
  subject_id.txt                 pseudonymous player id, reused across sessions
  ses_<timestamp>_<rand>/
    observations.jsonl           one observation per answered deal (append-only)
    profile.json                 tally-model profile + archetype (in ext)
  education_log.jsonl            level completions and scores (not part of the contract)
  missing_assets.txt             placeholders drawn in the last run
```

Check a session against the schemas:

```bash
python tools/validate.py            # latest session
```

How answers map to the contract:

| Button | `response.outcome` | `response.choice` |
|---|---|---|
| Take Deal A / Take Deal B / Allow | `selected` | that alternative's `id` |
| Neither / Decline | `rejected_all` | — |
| Not sure | `unsure` | — |

`scenario.ext` records `phase` (sorting / main), `display_order` (which offer was shown on the left) and `provider`. Presentation-only fields (pitch, intro, art) are stripped before writing; an alternative's `ext.incentive` is kept so incentive effects can be studied.

## No-nudge rules in the preference game

Per the guardrails in the Consent Boundaries paper, all four answers are one click, same size and colour, in fixed positions; offer order is randomised per round and logged; there is no "correct answer" feedback; differences between offers are marked on both cards equally.

## Structure

```
main.py                     entry point and CLI flags
game/
  app.py                    window and main loop
  settings.py               sizes, colours, rounds, text speed
  assets.py                 image/font/sound loading with automatic placeholders
  ui.py                     buttons, panels, typewriter dialogue box
  vocab.py                  plain-language labels from contract/vocabulary.json
  records.py                writes observations + profile (tally_baseline model)
  archetype.py              5-question cold-start archetype
  providers.py              where deals come from: bank, generated, LLM stub
  scenes/                   title, education, extraction, results
content/
  education/level1.json     education level script (node list)
  extraction/sorting_quiz.json
  extraction/scenarios.json 12 hand-written pairwise deals
contract/                   v0.1.0 schemas + vocabulary (copied from the schema package)
tools/validate.py           schema validation + vocabulary lint
tools/autoplay.py           headless bot that plays a mode end to end (smoke test)
```

## Adding content

**A new deal:** add an object to `content/extraction/scenarios.json`. Use vocabulary codes for `data`, `recipient`, `purpose`, `retention` (and optionally `precision`); the game refuses to start if a code is unknown, so typos can't reach the data.

**A new education level:** copy `level1.json`. Node types: `say`, `choice` (options with `feedback`, `set`, `next`), `reveal` (click-to-reveal items), `toggle` (pick exactly `max` options), `lesson` (summary card), `end`. Any node can set `bg`, `hud` and `set`; text can use `{var}`. Add a menu button for it in `game/scenes/title.py`.

## Future AI generation

The extraction scene only calls `provider.next_scenario(history, request)`. `LLMProvider` in `game/providers.py` is the slot for it: build a prompt from the model's `scenario_request` and the vocabulary, ask for the same content-scenario JSON, run `validate_scenario()`, and fall back to the bank if it fails. `--provider generated` already exercises this path with a template generator that varies one or two dimensions at a time.

## Porting to Unity

The content files, contract and output format are engine-independent. A Unity build can read the same `level1.json`, `scenarios.json` and `vocabulary.json`, and must write the same `observations.jsonl`; `tools/validate.py` then checks both builds the same way.
