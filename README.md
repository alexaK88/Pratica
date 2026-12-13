# Pratica Learn — v2.4.0

**Latest release:** [LEARN_UPGRADE.md](LEARN_UPGRADE.md) documents the contextual learning layer, Quick/Guided/Learn modes, optional AI translations, release identification, installation and test results. All Journey and Autopilot features are retained.

# Pratica Journey release

See [JOURNEY_UPGRADE.md](JOURNEY_UPGRADE.md) for the latest camera-first intake, dependency-aware errands planner, home-screen metadata, tests and limitations. The complete Autopilot and Route Engine functionality is retained.

# Pratica Autopilot release

See [AUTOPILOT_UPGRADE.md](AUTOPILOT_UPGRADE.md) for the latest installation, demo walkthrough, architecture and verified limitations. This cumulative release adds batch AI document preparation, reviewed reusable facts, shared inference gateway and downloadable draft packages.

> **Latest release:** See [Route Engine upgrade](COMPILER_UPGRADE.md) for the new dependency engine, scenario comparison, linked cases and AI evidence matching.

# Pratica — less paperwork, more life

Pratica is a mobile-first administrative navigation prototype for Italy. It starts with a goal rather than a chat prompt, provides an immediate route, and progressively adapts the route from optional answers and user-reviewed document evidence. It connects a personal workspace to local resources and a consent-controlled reviewer workflow.

## Run the upgraded app

This is the **complete source tree**, not an add-on installer. The React homepage is replaced, and the previous standalone Navigator and Connect pages redirect to the unified application when a production frontend is available. The original APIs and legacy cases are retained. The root npm scripts now forward to the real `frontend/` project.

Use the existing project environment and dependencies, or unzip this folder separately:

```bash
# Run from the upgraded repository root.
uv sync --locked
npm --prefix frontend ci
npm --prefix frontend run build
uv run python -m pytest -q
uv run uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Before launching, create `.env` from `.env.example` or privately reuse the local configuration from your old repository. Generate a fresh signing secret with `uv run python -c 'import secrets; print(secrets.token_hex(32))'`. Set `DEMO_MODE=true` and `DEMO_SECURE_COOKIE=false` for local HTTP. The initial solution, deterministic route updates, PDF form filling, and reviewer workflow do not need a Gemini key. To use AI document analysis and personalized correspondence, configure `GEMINI_API_KEY` and the working `GEMINI_MODEL` from your local environment. `GEOAPIFY_API_KEY` is optional; no API key is sent to the frontend.

Open **http://127.0.0.1:8000/**. Do not start the old static portal directly. If you rebuild the frontend while the backend is running, restart the backend to ensure the SPA routes are registered. For frontend development run `npm --prefix frontend run dev` in another terminal and open the URL shown by Vite. Its `/api` proxy forwards to 127.0.0.1:8000.

### Docker

```bash
docker build -t pratica:upgraded .
docker run --rm --env-file .env -e DEMO_SECURE_COOKIE=false -p 127.0.0.1:8080:8000 pratica:upgraded
```

Open `http://127.0.0.1:8080/`. On hosted HTTPS use `DEMO_SECURE_COOKIE=true`, a strong new session secret, one worker, and an isolated synthetic database. The old Docker image does not contain this upgrade; rebuild it. On free ephemeral hosting, case data and consultations may disappear when the instance restarts.

### Upgrade the existing repository without losing configuration

Stop the server and back up your working directory and local databases. From the existing project root, copy the new source files (no `--delete`), then rebuild the frontend and restart. The returned archive does not contain `.env`, databases, virtual environments, node_modules, Git history or compiled artifacts. If starting a separate copy, its database will be empty. Do not copy production/private records into the demo.

## What the user can do

- Start residence permit renewal, hospitality, or residence registration/change without a free-text prompt; the municipality is optional for the first route.
- See a concrete next action, official links and time-sensitive uncertainty immediately. Short selectable answers update the route, and a user-reported completion or document checkbox is persisted.
- Get service recommendations for the active procedure: relevant offices, official directories, photocopying, postal services, or human assistance. Starter named entries are available for Pavia and Turin; other cities have contextual map searches. Optional Geoapify queries provide mapped candidates for supported categories, with explicit opt-in for approximate GPS proximity. Candidate proximity does not establish jurisdiction, opening hours, appointment availability, provider qualification or Sportello Amico eligibility.
- Inspect and fill blank PDF AcroForm text widgets, reuse the confirmed municipality for exact matching labels, and download an editable PDF draft. Scanned/flat PDFs, XFA, signatures and non-text widgets are not automatically filled. The original PDF is not stored by the application. This is not a general PDF sanitizer or an official submission service.
- Analyze a blank/synthetic PDF with Gemini. Document requests are extracted as proposed actions with a page and evidence snippet. The user must verify against the original to add the action to the route. Quoted dates are not interpreted as legal deadlines.
- Obtain an immediate editable Italian enquiry template; optionally personalize it with Gemini. Copy/download it, or use the official contact route. Nothing is sent automatically.
- Request a demonstration review, choose the snapshot to share, create a one-time invitation, and open the Reviewer workspace in a separate browser. Accept, decline, review, and revoke. For real lawyers/consultants, use the directory/search and user-controlled handover download; there are no enrolled or verified professionals on the platform yet.

## Implementation

```text
frontend/src/pages/HomePage.tsx           Goal-first entry point
frontend/src/pages/NavigatorPage.tsx      Unified personal workspace
frontend/src/pages/ProfessionalPage.tsx   Reviewer workspace
frontend/src/components/navigator/       AcroForm preparation
backend/navigator/plans.py                Curated route builder
backend/navigator/workspace.py            Session-owned state and recalculation
backend/navigator/forms.py                PDF widget inspection and fill
backend/connect/                          Directory, mapping, consultation store
backend/agents/                           Existing Gemini document/correspondence/planning agents
backend/storage/database.py               SQLite case ownership and atomic updates
```

Navigator data is a backwards-compatible optional `navigator_profile` embedded in existing case JSON. Mutations check the case version and session owner. The route and associated case tasks are recalculated together. Unchanged steps retain review status; changed steps and municipality-dependent preparation are invalidated conservatively. Document actions are unverified until explicitly reviewed by the user and never become official legal claims. Existing legacy cases keep their original workspace. The old generic task/refinement APIs cannot silently overwrite a Navigator route.

## Validation performed in the development sandbox

- 55 backend tests passed using the available Python 3.13 environment and compatible installed libraries, with pure-Python Gemini SDK sources from the original archive. No live Gemini calls were made.
- TypeScript type check passed using the available TypeScript 5.8 compiler against the archived frontend packages.
- An alternate Webpack preview bundle compiled from the actual React source. Browser testing used Chromium with a test-only MemoryRouter and a fetch bridge to the actual FastAPI TestClient (normal navigation is blocked in the sandbox). At 320, 390 and 1280 px, the tested screens had no horizontal overflow. Tested goal selection, progressive answers, persisted remount, document availability, legal-help recommendations, invitation, acceptance, professional review, revocation. Screenshots are from that test preview.
- The real Vite production build and Docker image were not executed here: the archived frontend native binaries are macOS-specific, and the sandbox cannot fetch Linux binaries. Run the normal Vite build on your machine before deployment. Live Geoapify, live Gemini output, physical iOS/Android devices, and deployment remain to be verified.

## Safety and scope

Synthetic information and blank documents only. The session-based demonstration is not production identity management, a licensed legal service, a verified provider network, or a government integration. Administrative rules are limited curated starter guidance and local directories; users must verify current applicability and instructions. The application does not guarantee submission readiness, document acceptance, deadline calculations, or a nearest competent office. Real personal documents require production-grade security, consent, retention controls, authentication, and regulatory review. Never commit `.env` or private databases. The free hosting filesystem is not durable; inference budgets are in memory. An optional demo password and HTTPS are recommended for controlled external access. Request size checks are not complete infrastructure abuse protection.
