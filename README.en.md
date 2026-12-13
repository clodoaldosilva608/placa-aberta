# PlacaAberta 🚗

**Open-source, local-first license-plate reading and traffic analysis with
ordinary cameras — built in Brazil, for Brazilian plates (legacy and
Mercosur formats).**

> ⚠️ **Current state: Phase 0 (foundation).** There is no installable app
> yet. This repository holds the architecture, license audit, contracts and
> a verifiable plan. Nothing here is a finished feature.

Two modules: a native **Android** app that reads plates on-device with
temporal voting, local history, user watchlists and an offline queue; and a
**Studio** (FastAPI + React) for fixed cameras with zone counting and
calibrated speed *estimation* (not certified radar, never for fines).

Principles: local-first, no account, no telemetry, uncertain reads never
become facts, external vehicle lookup only via the user's own provider key
(BYOK), no scraping of government sites, audited model/dataset licenses,
and no fake functionality presented as real.

Documentation is primarily in Portuguese: start at
[`docs/README.md`](docs/README.md). License: [Apache-2.0](LICENSE).
