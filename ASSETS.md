# Assets needed

Every image below is currently a generated placeholder. Drop a PNG at the listed path and it replaces the placeholder automatically (it is scaled to the listed size if it differs). After each run, `output/missing_assets.txt` lists the placeholders that were actually drawn.

## Backgrounds — `assets/backgrounds/<name>.png`, 1280×720

The bottom ~210 px sits behind the dialogue box or answer buttons, so keep important detail in the upper part.

| Name | Used in | What it should show |
|---|---|---|
| `title` | Title screen | Key art for the game |
| `academy` | Education intro | Kit's classroom / training hall |
| `broker_office` | Education, broker half | Shadowmart Data Co. — shady data-trading office, screens of maps and numbers |
| `map_city` | Education, inference reveal | City map with location pings (home, office, clinic, place of worship, flat) |
| `bedroom` | Education, user half | Dark bedroom during a power cut, phone glow |
| `bazaar` | Extraction intro, archetype, results | The Data Bazaar: a market street where each stall is an app |
| `city_street` | Waypoint (navigation) | Unfamiliar city street at dusk |
| `gym` | Pulse (fitness) | Gym / running track |
| `market` | Cartly (shopping) | Supermarket or market aisle |
| `plaza` | Chatter (social) | Busy public square |
| `living_room` | Hearth (smart speaker) | Living room with a smart speaker |
| `cafe` | Daily Byte (news) | Daytime café |
| `rooftop` | Skyline (weather) | Rooftop with storm clouds |
| `cafe_night` | Spark (dating) | Evening café / bar |
| `bank` | Vaultly (banking) | Bank interior |
| `arcade` | PixelQuest (gaming) | Arcade / game room |
| `clinic` | MediBook (health) | Clinic waiting room |
| `street_night` | Zoom Ride (transport) | Street at night, cars passing |

## Portraits — `assets/portraits/<name>.png`, 360×480, transparent background

Character portraits are drawn bottom-left above the dialogue box; app mascots are drawn small (105×140) next to the deal header, so they should read at that size.

| Name | Role |
|---|---|
| `kit` | Guide character in both modes (friendly mentor) |
| `vex` | Shadowmart's data-broker boss (charming villain) |
| `sam` | The everyday user the player plays in the second half |
| `brightbeam` | The flashlight app's permission pop-up (could be a phone screen) |
| `waypoint`, `pulse`, `cartly`, `chatter`, `hearth`, `dailybyte`, `skyline`, `spark`, `vaultly`, `pixelquest`, `medibook`, `zoomride` | Stall-keeper mascots for each app in the Bazaar |

## Icons — `assets/icons/<name>.png`, 48×48 (drawn at 28×28 on cards, 120×120 for archetypes)

| Name | Meaning |
|---|---|
| `dim_data` | WHAT (data type) |
| `dim_precision` | HOW EXACT |
| `dim_recipient` | WHO gets it |
| `dim_purpose` | WHY |
| `dim_retention` | HOW LONG |
| `arch_vault_guardian`, `arch_context_keeper`, `arch_pragmatist`, `arch_open_book` | Archetype badges (bigger source art, e.g. 256×256, recommended) |

## Fonts — `assets/fonts/`

`body.ttf` (dialogue, cards, buttons) and `title.ttf` (headings). Without them pygame's default font is used.

## Sound effects — `assets/sfx/<name>.wav` (optional)

`click` (any button), `confirm` (answer locked in), `reveal` (reveal item opened).
