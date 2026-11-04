# Privacy preference contract

This contract defines the JSON documents that the game and the privacy decision layer send to each other. Both projects must use the same version of this contract.

- The current version is in `VERSION`.
- The list of changes is in `CHANGELOG.md`.

## Contents

| Path | Description |
|---|---|
| `schemas/` | The JSON Schemas (draft 2020-12). There is one schema for each document type. `common.schema.json` has the parts that the other schemas use. |
| `vocabulary.json` | The short codes for each privacy dimension. Each code has a W3C DPV v2.0 term (`dpv:`, `pd:`) or a project term (`ppx:`). This file also has the Tracker Radar category mapping. |
| `examples/` | One valid example for each document type. `invalid.observation.json` is not valid: validation of this file must fail. |
| `validate.py` | The validator. It checks each document against its schema. It also checks the terms against the vocabulary. An unknown term gives a warning, not an error. |

## Document types

| Document | From → to | Content |
|---|---|---|
| `observation` | game → model | One choice that the user made. The game writes one observation for each round. The enforcement dashboard writes an observation when the user corrects a decision. |
| `scenario-request` | model → game | The part of the user profile that is not certain, and the subject that the next scenario must test. The game selects how to show the scenario. |
| `detection` | detector → model | One outgoing web request, with the same privacy dimensions as a game scenario. It has the names of the parameters that carried data. It does not have their values. |
| `decision` | model → enforcer, dashboard | The action for one request: `allow`, `minimise`, `block` or `ask`, with a confidence. |
| `profile` | model | A snapshot of the fitted model for one user. You can always make it again from the observations. |

## How the game sends choices

An `observation` can come from different parts of the game. Use `scenario.elicitation` to tell them apart:

| `elicitation` | Meaning | Example in the game |
|---|---|---|
| `direct` | The user answers a permission request. This is the default. | A stamp on a request slip in the day shift. |
| `situated` | The user makes a choice inside a story situation. | A loyalty card at the shop at night. |
| `revision` | The user changes an earlier answer after they see a result of it. `response.replaces` has the ID of the earlier observation. | After an advert shows the user's heart rate, the user changes the Pulse permission. |

Each alternative can have an `origin`:

- `requested`: the requester asked for this alternative.
- `counter`: a smaller deal that the user selected instead (for example less exact data or a shorter time).
- `option`: one of some equal options that the scenario gives. This is the default.

A model must use only the newest observation in a chain of `replaces`.

## Validate documents

1. Install the dependencies:

   ```
   pip install -r requirements.txt
   ```

2. Run the validator on one or more files (`.json` or `.jsonl`):

   ```
   python validate.py examples/*.json observations.jsonl
   ```

3. Read the result. The validator shows `ok` or `FAIL` for each document, and the errors and warnings below it.

The exit code is `0` when all documents are valid. The exit code is `1` when one or more documents are not valid.

## Rules

- Do not change an observation after you write it. Add new observations to the end of `observations.jsonl`.
- Each document must have a `schema_version`.
- Put experimental fields in `ext`.
- Put new terms in `vocabulary.json`. Do not put new terms in the schemas.

## Versions

The version has the format MAJOR.MINOR.PATCH.

- Before version 1.0.0, a MINOR change can break compatibility.
- A change that removes or renames a field, a term or a schema is a breaking change.

## Change the contract

1. Make a new branch.
2. Make the change.
3. If you change `schemas/`, `vocabulary.json` or `validate.py`, increase the version in `VERSION`. If you do not, the CI check fails.
4. Add a section for the new version at the top of `CHANGELOG.md`.
5. If the change is a breaking change, start the changelog entry with **Breaking:**.
6. Open a pull request.
7. Get an approval from the other team.
8. Merge the pull request.
When `VERSION` changes on `main`, the release workflow starts. It does these steps:

1. It validates the contract.
2. It publishes a release with the tag `v<VERSION>` and a zip file of the contract.
3. It opens an "Update contract" pull request in each repo that uses the contract.

Do not make tags or releases by hand.
