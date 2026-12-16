# Consent Quest — web version (v0.3)

The browser build of Consent Quest. It is a port of the pygame prototype (one folder up) and
reads the **same** `content/`, `contract/` and `assets/` folders, so there is one copy of every
chapter, request, vocabulary term and picture. The documents it writes are identical to the
prototype's (same fields, same order, same tally model), and every build is checked against
`contract/validate.py`.

Play it: **https://&lt;your-github-user&gt;.github.io/&lt;repo&gt;/** once GitHub Pages is on (see below).

## What's new compared with the pygame prototype

| | |
|---|---|
| **Opening consent banner** | Before anything else, a realistic cookie banner from the fictional *Questoria Interactive* (`content/intro/banner.json`). It uses real dark patterns: a big "Accept all", a hidden "Reject all", pre-ticked boxes, "legitimate interest" switched on, closing = consent, 847 partners, and 22 sections of Terms with 9 bad clauses buried in them. It only records what the player did. |
| **Chapter 4: The Fine Print** | The plot twist (`content/education/level4.json`). It tells the player exactly which buried clauses they "agreed" to and how fast, congratulates careful players (and points out that the Terms still applied), explains every trick, and walks through six real cases (Purple's Wi-Fi toilet clause, the NameDrop first-born-child study, PC Pitstop's $1,000 EULA prize, the Brightest Flashlight FTC case, GM/OnStar driving data, and the 76-work-days study). The title screen shows "1 unread notice from Questoria Legal" once the player has finished something else. |
| **Real research consent** | A plain, separate screen (`content/intro/research_consent.json`) shown once if online collection is on. Equal buttons, nothing pre-selected. **Edit the [bracketed] parts to match your ethics approval.** |
| **Online data collection** | Optional upload to Supabase (Postgres). Insert-only for players; queued and retried offline; withdraw any time. See *Online data* below. |
| **Settings** | Master / music / effects volume, text speed, fullscreen, skip night walks, share-with-research switch, download my data, reset everything. From the title screen, the pause menu (Esc, or the MENU button on touch screens) and the phone. |
| **Skip the night** | After each day's gate log: "Walk into town tonight" or "Skip to the next shift". A Settings switch makes skipping the default. Skipped nights are listed in `profile.ext.nights_skipped`; nothing else in the output changes. |
| **In-game phone** | P or the PHONE button in the Gatekeeper. Messages (every line said by "phone", plus app notices), Calls (ad calls), Photos (the festival photo), Data Gate (your current stamps), BrightBeam flashlight (F in town, cosmetic only) and Settings. Defined in `content/shift/phone.json`; every addition has a counterpart on the other branch, so the phone does not nudge. |
| **Reset** | Settings → Reset all saved data: wipes this browser (and asks the server to delete shared data), then restarts from the banner. |
| **Mouse, touch and keyboard** | Click or tap to walk in town; MENU and PHONE buttons for touch screens. |

## Run it locally

Needs **Node.js 22.12 or newer** (the current LTS, Node 26, is best: https://nodejs.org). Check with `node --version`.

```bash
cd web
npm install
npm run dev          # http://localhost:5173  (reloads when you edit code, content or assets)
npm run build        # type-check and build to web/dist
```

URL flags (like the prototype's command line): `?seed=42`, `?provider=generated&rounds=6`, `?test` (skip the banner and consent; used by the bot), `?test&banner` (bot, but show the banner).

## Online data (Supabase)

Nothing leaves the browser unless **both** the build has a database configured **and** the player said yes on the research consent screen.

One-time setup: **follow [`supabase/SETUP.md`](supabase/SETUP.md)**, a step-by-step guide that assumes no SQL experience.
In short: create a free Supabase project, run `supabase/schema.sql` in its SQL Editor, then put the Project URL and the
**publishable key** (`sb_publishable_...`) in `web/.env.local` (local) and in the GitHub repository variables
`VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY` (published game). Legacy `anon` keys also work, but Supabase retires them at the end of 2026.

What is stored (one row per contract document, unchanged):

| Table | Row |
|---|---|
| `subjects` | random player id + hash of a secret only that browser knows (for withdrawal) |
| `observations` | one observation, exactly as in `observations.jsonl` (`doc` column) |
| `profiles` | one `profile.json` |
| `events` | chapter completions and how the player handled the opening banner |

The publishable key can only insert: no reading, changing or deleting (tested on Postgres). `delete_my_data()` removes a player's rows when the browser presents its secret (Settings → Reset).

**For the model:** `python tools/export_supabase.py --out export/` (needs `SUPABASE_URL` and the **secret key** `sb_secret_...`, which must never go in the game) rebuilds the prototype's folder layout: `export/<player>/<session>/observations.jsonl` + `profile.json`, plus `export/all_observations.jsonl`.

## Tests

```bash
pip install playwright -r ../contract/requirements.txt && python -m playwright install chromium
npm run build
python tools/autoplay.py shift --shots shots/                 # walks every night
python tools/autoplay.py shift --nights skip
python tools/autoplay.py calibrate
python tools/autoplay.py education --chapter level4.json --banner reject   # accept | reject | custom
python ../contract/validate.py test-output/*/observations.jsonl test-output/*/profile.json
```

`.github/workflows/web.yml` runs all of these on every pull request and, on `main`, publishes `web/dist` to GitHub Pages (turn on Settings → Pages → Source: **GitHub Actions** once).

## Structure

```
web/
  index.html, vite.config.ts, package.json
  src/
    main.ts            boot: fonts + art -> banner -> research consent -> title
    app.ts             canvas (640x360 scaled to fit), main loop, overlays, global keys (M, Esc, P)
    settings.ts        palette, versions, URL flags          prefs.ts   saved player settings
    ui.ts              text, boxes, buttons, Undertale-style text box (port of game/ui.py)
    engine/            assets (art + placeholders), audio (Web Audio chiptune synth), input, rng, storage, gfx
    vocab.ts records.ts shift.ts archetype.ts providers.ts      ports of the same-named Python modules
    phone.ts           phone state
    content.ts         loads ../content and ../contract
    data/              local.ts (browser "output/", zip export), remote.ts (Supabase queue), validate.ts (Ajv)
    intro/             banner.ts (the fake banner), bannerResult.ts (what was clicked -> chapter 4 variables)
    scenes/            title, chapters, education, booth, report, town, results, calibrate, consent, overlays, hud
  supabase/schema.sql  database tables, insert-only rules, delete_my_data()
  tools/               autoplay.py (bot playtest), export_supabase.py
```

## Adding art and sound

Same as the prototype (`../ASSETS.md`): drop files into `../assets/` (or `../assets_local/`, git-ignored) with the listed names and sizes. The web build picks them up on the next `npm run dev` / build. New for the web version: `sprites/questoria.png` and `faces/questoria.png` (Questoria Legal, chapter 4) and `sfx/ring.wav` (phone calls).
