# Changelog

All changes to the contract. The newest version is at the top.

To make a new version, follow the steps in `README.md`.

## [0.2.0] - 2026-10-29

- New optional field `scenario.elicitation` in `observation`: `direct`, `situated` or `revision`. It tells the model how a choice was asked. If the field is not there, the value is `direct`.
- New optional field `origin` on each alternative in `observation`: `requested`, `counter` or `option`. It shows if the requester asked for the alternative, or if the player made it smaller (for example the LIMIT stamp in the game).
- A revision uses the existing `response.replaces` field. It points to the observation that it updates.
- New vocabulary terms: `media`, `media.photo` (data) and `contacts` (recipient: people the user knows). Vocabulary version is now 0.2.0.
- Label change only: retention `session` is now "Only while you use it". The code did not change.
- New examples: `observation.counter.json`, `observation.situated.json`, `observation.revision.json`.
- The release workflow now also opens an "Update contract" pull request in the game repo (`Consent-Quest`, folder `contract/`).
- All changes are additive. Documents that are valid in 0.1.x are also valid in 0.2.0.

## [0.1.1] - 2026-10-28

- README rewritten in ASD-STE100 style, with a table of document types and the release steps. No change to the schemas, the vocabulary or the validator.
- The release workflow now opens an "Update contract" pull request in each consumer repo.

## [0.1.0] - 2026-10-15

- First version: schemas for observation, scenario-request, detection, decision and profile; vocabulary mapped to W3C DPV v2.0; one example per document type; `validate.py`.
