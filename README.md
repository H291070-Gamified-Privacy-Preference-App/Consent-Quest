# Consent Quest

> **New: the web version lives in [`web/`](web/README.md)** (v0.3). It plays in any browser, shares this repo's
> `content/`, `contract/` and `assets/`, writes identical contract documents, and adds the opening consent banner,
> chapter 4 (The Fine Print), settings, skip-the-night, the in-game phone, reset, and optional online data collection.
> This pygame version is kept as the v0.2 reference and still runs (it now tolerates chapter 4, without the banner).

## Consent Quest — pygame prototype (v0.2)

A pixel-art game with three modes:

| Mode | Menu item | What it is | Writes observations? |
|---|---|---|---|
| 1. Learn | **Learn** | Three visual-novel chapters at the Academy. Each one has you play the data broker first, then the user. | No (completion log only) |
| 2. Play | **Work a shift** | *The Gatekeeper*. By day you stamp apps' data requests at your phone's Data Gate. By night you walk the town, make everyday choices and run into what your stamps did. | Yes |
| 3. Calibrate | **Calibrate** | Preview only. Mode 3 will ask about whatever the model is unsure of, with scenarios generated on demand. For now it runs the old two-offer format from a hand-written bank. | Yes |

## Run

**Download (easiest):** the repo's **Releases** page has
- **Latest build (main)**: rebuilt automatically on every push to `main`
- numbered releases (e.g. `v0.2.0`): made when a version tag is pushed

| | File | First launch |
|---|---|---|
| Windows | `ConsentQuest-<version>-windows.exe` | Double-click. If SmartScreen appears: **More info → Run anyway**. Saves to `output\` next to the .exe. |
| macOS (Apple Silicon) | `ConsentQuest-<version>-macos.zip` | Unzip, move `ConsentQuest.app` to Applications, **right-click → Open** (or System Settings → Privacy & Security → **Open Anyway**). Saves to `~/Documents/ConsentQuest/`. |

The apps aren't code-signed, so Windows and macOS warn the first time.

**Build it yourself:** `build_exe.bat` (Windows, double-click) or `bash build_mac.sh` (Mac). Output goes to `dist/`.

**From source:**

```bash
pip install -r requirements.txt
python main.py
```

Controls: arrow keys / WASD to move or pick, **Z / Enter / Space** to confirm, **X** to go back, number keys pick a button directly, the mouse works everywhere. **M** mutes. **Esc** leaves the current mode (answers already given stay saved). In the booth, point at a slip line or press **Tab** for an explanation.

Options: `--seed 42` makes night option order reproducible; `--provider generated --rounds 6` changes Calibrate's source.

## Learn: the Academy

| Chapter | Broker side | User side | Teaches |
|---|---|---|---|
| 1. The Free Flashlight | Sell a flashlight's location feed | Sam answers the permission pop-up | WHAT / WHO / WHY / HOW LONG, inference, minimisation, purpose limitation |
| 2. The Loyalty Card | Design a cookie banner full of dark patterns; sell shopping profiles | Sam gets past the banner and withdraws consent | dark patterns, fair consent, purchase inference, data matching, withdrawal |
| 3. The Listening Speaker | Label voice clips at a contractor | Sam does a data access request with Grandma and cleans up her speaker | special categories, human review, processor vs third party, access, erasure, retention |

Chapters are JSON scripts in `content/education/level*.json` (node types: `say`, `choice`, `reveal`, `toggle`, `lesson`, `end`; see the docstring in `game/scenes/education.py`). A new `levelN.json` shows up in the chapter list automatically.

## Play: the Gatekeeper

Three days (Monday to Wednesday), each one a **day shift** followed by a **night in town**.

**Day: the Data Gate booth.** An app walks up and hands over a request slip: WHAT, HOW EXACT, WHO GETS IT, WHY, HOW LONG, plus the perk on offer and any smaller deals it would also accept. You stamp it:

| Stamp | Meaning | Observation |
|---|---|---|
| ALLOW | as asked | `selected`, choice `req` (origin `requested`) |
| LIMIT | pick one of the smaller deals on the slip | `selected`, choice `limit_<id>` (origin `counter`) |
| DENY | no | `rejected_all` |
| HOLD | not sure yet: the app comes back next morning, once | `unsure` |

**Night: the town.** Walk around (arrows/WASD, Z at a door). Places marked `!` have something waiting:

- **Situated choices** (required before bed): everyday situations with a fine-print card for each option, such as a loyalty card at the shop, sharing live location with a friend, cafe wifi, a council survey, a festival photo, clinic texts. These are recorded with elicitation `situated`, and the option order is shuffled and logged.
- **Consequences** of your stamps, for example a billboard that knows your heart rate, rough directions, junk mail, a news story about contractors listening to recordings, lost cashback. Every consequenced request has outcomes for both the sharing and the protecting branch, each with a gain and a cost. Some offer to **revise** the stamp; that's recorded with elicitation `revision` and `response.replaces`.

Day 1 ends with a first-read archetype; day 3 ends with the profile screen.

**No-nudge rules** (see `design_rules` in `content/shift/campaign.json`):

- All four stamps are the same size and colour, in a fixed place, with the same sound and the same neutral reply.
- No score, money or progress depends on what you stamp.
- Night option order is randomised and logged.
- Consequences exist for both branches.

The run is defined entirely in `content/shift/` (`campaign.json`, `apps.json`, `town.json`). The game checks every term against the vocabulary at start-up, so a typo can't reach the data.

## Output

```
output/
  subject_id.txt                pseudonymous player id, reused across sessions
  ses_<timestamp>_<rand>/       one Gatekeeper run
    observations.jsonl          one observation per decision (append-only)
    profile.json                tally-model profile + archetype, stamp counts, consequences seen (ext)
  cal_<timestamp>_<rand>/       one Calibrate run (same files)
  education_log.jsonl           chapter completions (not part of the contract)
  missing_assets.txt            placeholders used in the last run
```

`output/` is git-ignored (every playthrough would change it). A sample v0.2 Gatekeeper session is kept in `examples/sample_session/`.

```bash
python tools/validate.py                                   # latest session
python contract/validate.py output/ses_*/observations.jsonl  # the contract's own validator
```

`observations.jsonl` is the source of truth. `profile.json` comes from a simple tally (`tally_baseline`) so the game has something to show; when a revision replaces a stamp, only the latest answer counts.

## Contract

`contract/` is a copy of the [privacy-contract](https://github.com/H291070-Gamified-Privacy-Preference-App/privacy-contract) release (currently **v0.2.0**: adds `scenario.elicitation`, alternative `origin`, and the terms `contacts` and `media.photo`). Don't edit it here. Change the contract repo, and its release workflow opens an "Update contract" PR in this repo.

## Assets

Placeholders everywhere: pixel art, chiptune music and sound effects. See **`ASSETS.md`** for every file name and size. `assets_local/` overrides `assets/` and is git-ignored.

## CI/CD (GitHub Actions, `.github/workflows/build.yml`)

| Trigger | Test (bot plays every mode, output validated) | Build Windows + macOS, smoke-test, artifact | Publish |
|---|---|---|---|
| Pull request | yes | yes | no |
| Push to `main` | yes | yes | replaces the **Latest build** pre-release |
| Tag `vX.Y.Z` | yes | yes | release `vX.Y.Z` (tag must equal `GAME_VERSION` in `game/settings.py`) |
| Manual (Actions tab → Build → Run workflow) | yes | yes | no |

To ship a version: bump `GAME_VERSION`, merge to `main`, then `git tag v0.2.0 && git push origin v0.2.0`.

## Tests

```bash
python tools/autoplay.py shift --shots shots/                         # bot plays all 3 days, saves screenshots
python tools/autoplay.py education --chapter level2.json --shots shots/
python tools/autoplay.py calibrate
python main.py --smoke-test        # opens every mode briefly; writes output/smoke_test.txt (also works on the .exe)
```

## Structure

```
main.py                    entry point, flags, --smoke-test
ConsentQuest.spec          PyInstaller build: .exe on Windows, .app on macOS
build_exe.bat, build_mac.sh  local builds
.github/workflows/build.yml  CI/CD: test, build Windows + macOS, publish releases
game/
  app.py                   window, 640x360 canvas scaled 2x, main loop
  settings.py              canvas size, palette, versions
  assets.py                images/fonts with pixel placeholders, assets_local override
  audio.py                 music + SFX, synthesized placeholders (cached in .cache/)
  ui.py                    text, boxes, keyboard/mouse button groups, Undertale-style text box
  vocab.py                 plain-language labels and help text from contract/vocabulary.json
  shift.py                 Gatekeeper run state: stamps, night choices, revisions -> observations
  records.py               observation/profile writer, tally model
  archetype.py             day-1 first-read archetype
  providers.py             scenario sources for Calibrate / future Mode 3 (bank, generated, LLM stub)
  scenes/                  title, chapters, education, booth, report, town, results, calibrate
content/
  education/level1-3.json  Academy chapters
  shift/                   campaign.json, apps.json, town.json
  calibration/             scenarios.json (Calibrate bank)
contract/                  privacy-contract v0.2.0 export
tools/                     validate.py, autoplay.py
examples/sample_session/   one Gatekeeper run (observations + profile)
```
