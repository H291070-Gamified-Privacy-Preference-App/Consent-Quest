# Assets

Everything below is a generated placeholder until you add a file. The game checks **`assets_local/` first, then `assets/`**, using the same sub-paths. `assets_local/` is git-ignored: put art you can't publish there (for example Undertale/Deltarune rips for personal testing), and put art you own or that has an open licence in `assets/`.

After each run, `output/missing_assets.txt` lists every placeholder that was drawn or played.

## Style

The game draws on a **640×360 canvas** and scales it up 2× with nearest-neighbour filtering, so art should be pixel art at canvas size (one art pixel = one canvas pixel). PNGs with transparency for everything except backgrounds. A file at the wrong size is scaled to fit, but that blurs pixel art, so match the sizes below.

## Backgrounds — `backgrounds/<name>.png`, 640×360

The bottom 90 px sits behind the text box in story scenes.

| Name | Where |
|---|---|
| `title` | Title screen |
| `academy` | Education hub + chapter openings |
| `broker_office` | Ch.1 broker side (Shadowmart) |
| `map_city` | Ch.1 location-ping reveal |
| `bedroom` | Ch.1 user side, power cut |
| `map_receipts` | Ch.2 receipt reveal (a pile of receipts / basket) |
| `market` | Ch.2 user side (Cartly app / shop) |
| `voxlab` | Ch.3 broker side (voice-labelling office) |
| `living_room` | Ch.3 Grandma's living room |
| `booth` | Day shift: inside the Data Gate booth (the window, slip and stamps are drawn on top at fixed spots, so keep it plain) |
| `town_night` | Night town. **Must match the building rectangles in `content/shift/town.json`** (buildings drawn by code are hidden once this file exists; labels are still drawn) |
| `results` | Results screen |
| `bazaar`, `cafe`, `cafe_night`, `city_street`, `clinic`, `gym`, `rooftop`, `street_night`, … | Calibrate preview, one per scenario (`background` field in `content/calibration/scenarios.json`) |

## Sprites — `sprites/<name>.png`, 96×96

Standing characters. Apps appear in the booth window; story characters stand bottom-left in education scenes.

- Story: `kit`, `vex`, `sam`, `grandma`, `brightbeam`, `cartly`, `hearth`
- Apps at the gate: `waypoint`, `pulse`, `skyline`, `dailybyte`, `brightbeam`, `chatter`, `cartly`, `hearth`, `spark`, `pixelquest`, `vaultly`, `medibook`, `zoomride`, `snapfilter`
- Player in the town: `player` — drawn at **24×32**, facing right (flipped for left). Without it a small placeholder person is drawn.

## Faces — `faces/<name>.png`, 48×48

Portrait inside the text box (Undertale-style). One per speaker: every sprite name above, plus `you`, `phone`, `juno`, `mo`, `barista`, `surveyor`, `host`, `reception`. Apps also use their face at 32×32 on the ID card.

## Icons — `icons/<name>.png`, 16×16

- Slip rows: `dim_data`, `dim_precision`, `dim_recipient`, `dim_purpose`, `dim_retention`
- Archetype badges (drawn at 64×64, so 64×64 source art is best): `arch_vault_guardian`, `arch_context_keeper`, `arch_negotiator`, `arch_pragmatist`, `arch_open_book`

## Music — `bgm/<name>.ogg` (or `.wav` / `.mp3`), looping

`title`, `school` (Academy, user-side scenes, Calibrate), `shady` (broker scenes), `day` (gate shift), `night` (town), `report` (gate log, results). Placeholders are synthesized chiptune, generated once and cached in `.cache/audio/`.

## Sound effects — `sfx/<name>.wav` (or `.ogg`)

| Name | When |
|---|---|
| `blip` | Text typing. Played at a different pitch for each speaker (`voice` in the content files) |
| `move` | Menu cursor moves |
| `select` | Button pressed |
| `cancel` | Back out of a menu |
| `stamp` | Any stamp, and Calibrate answers. **Keep one sound for all four stamps** so no answer feels better than another |
| `slide` | An app walks up to the window |
| `reveal` | Reveal item opened, lesson card |
| `buzz` | Phone notification at night |
| `door` | Entering a building, going to bed |

## Fonts — `fonts/`

`body.ttf` (VT323) and `title.ttf` (Press Start 2P), both under the SIL Open Font License (licence files next to them), so they can stay in the repo. Swap in your own the same way.
