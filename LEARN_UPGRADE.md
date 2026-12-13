# Pratica Learn — v2.4.0

Release ID: `learn-20261213.1`. Cumulative release based on Journey. It preserves the unified React workspace, document/photo intake, Autopilot, preparation graph, local services, journey planning and reviewer collaboration. No new dependencies, configuration keys or database schema changes.

## Upgrade and run

Stop Uvicorn or Docker, back up your project and local database, extract the archive to Downloads, then run these commands from the existing repository root. Do not copy private documents or real identity data into this demonstration.

```bash
rsync -av ~/Downloads/pratica-learn/ ./
uv sync --locked
uv run python -m pytest -q
npm --prefix frontend run build
uv run uvicorn backend.main:app --reload
```

If the frontend dependencies are missing, run `npm --prefix frontend ci` before building. Keep your existing `.env` and signing secret. Use `DEMO_MODE=true` and `DEMO_SECURE_COOKIE=false` only for local HTTP; set secure cookies on hosted HTTPS. The archive excludes `.env`, databases, dependency directories, compiled frontend files and Git history. Do not use `rsync --delete`.

Open http://127.0.0.1:8000. The header should say **v2.4.0 · Learn**. The footer displays the complete release identifier. The backend health endpoint reports the same release:

```bash
curl -s http://127.0.0.1:8000/api/health
```

Expected fields: `status: ok`, `version: 2.4.0`, `release: Learn`, `release_id: learn-20261213.1`. `frontend_build` is a short SHA-256 fingerprint of the current production `index.html`, or null if absent. This identifies the HTML asset manifest, not a cryptographic attestation of the entire application. A visible old release label means the frontend bundle is old; rebuild, restart and hard refresh. The package-manager version remains unchanged to preserve the existing lock files.

## Learn in context, not in a separate portal

Open any supported procedure and use the guidance selector above the workspace.

- **Quick:** existing action and next buttons remain prominent; explanations are available through a disclosure.
- **Guided (default):** one brief explanation is added to each relevant action. Deeper detail stays collapsed.
- **Learn:** deeper contextual explanations open by default. These show decision factors from the current answers, which modeled preparation tasks are waiting or could be unblocked, a common mistake to avoid, relevant administrative vocabulary and source links. Individual disclosures can be collapsed.

The preference is stored in browser localStorage if available. Only the non-sensitive depth preference is stored there. The same choice applies across Navigator workspaces. No mandatory educational tasks, quizzes, extra text inputs or changes to preparation status.

The educational catalog covers 12 starter step identifiers, 14 evidence identifiers, 4 clarification identifiers, 11 service categories and 22 vocabulary entries. The API returns only the nodes, services and terms relevant to the active graph. Reviewed document requests get a generic evidence-review explanation, not a fabricated legal rule. The document preparation panel explains common exact Italian field labels when Guided or Learn is selected. It never uses the explanation to change a field or decide who should sign. Always verify suggested values, particularly ambiguous labels such as Comune.

For example, the renewal route explains why the permit category influences the submission channel, what Sportello Amico and Questura mean, and why the postal receipt is not a decision. A hospitality route distinguishes host from guest and the competent office from the nearest police office. Residence change explains the relationship between ANPR and the responsible municipality. The Services view explains why a provider category was suggested and what to verify before going. The bottom of the workspace contains a collapsed, route-specific glossary.

## AI language assistance

Select **Why this step? → Explain in another language**, select a language and click Translate explanation. Seven optional target languages are offered: Italian, Spanish, French, Ukrainian, Russian, Arabic and German. The current two curated explanatory strings are sent to Gemini using the existing shared gateway; case facts, municipality, document text, identifiers, sources and dependencies are not sent in this request. A typed two-field output is validated. The original explanation and official reference links remain available; the AI translation is explicitly labeled and can be wrong. This is not a full multilingual UI or verified legal translation. No extra inference occurs when starting a route, switching depth, reading the glossary or navigating the existing learning cards. The translation button is an explicit opt-in and one request counts against the existing demo inference limit. Successful translations are reused in memory while the card stays mounted. No API key is required to use the educational catalog. Missing AI configuration, exhausted quota and request errors do not block preparation.

## Architecture

- `backend/education/knowledge.py`: curated vocabulary, action/evidence/clarification/service explanations and contextual decision factors. Derived from the active plan and graph; no database writes, external calls or new preparation requirements.
- `backend/education/explain.py`: constrained translation using the shared Gemini gateway and structured output. Only fixed catalog strings are transmitted.
- `backend/navigator/workspace.py`: attaches `learning` to existing workspace responses; `POST /api/navigator/workspaces/{case_id}/learn` is session-scoped, same-origin, opt-in and read-only with respect to the case.
- `frontend/src/components/education/`: shared learning depth, explanation cards, glossary and field help. Integrated in the Route Engine, full route, Documents, Places and Get help views.
- `backend/core/release.py`, `frontend/src/release.ts`: matching release identity and visible version labels.

## Source basis and limitations

The new educational descriptions use the curated Journey routes and official search-indexed reference descriptions consulted on 2026-12-13. Examples:

- Portale Immigrazione, procedure: https://www.portaleimmigrazione.it/ITA/nuovaProcedura.html
- Portale Immigrazione, eligible services: https://www.portaleimmigrazione.it/ImmigrazioneNET/ITA/index.html
- Polizia di Stato, Article 7 host responsibilities: https://questure.poliziadistato.it/it/Napoli/articolo/3009697b64849dec9744394210
- Polizia di Stato, Turin local instructions: https://questure.poliziadistato.it/it/Torino/articolo/5730dcf12580c200733160
- Ministero dell’Interno, ANPR online residence change: https://www.interno.gov.it/it/notizie/attivo-servizio-line-cambio-residenza-sul-portale-anagrafe-nazionale-popolazione-residente
- Ministero del Lavoro, patronati: https://lavoro.gov.it/temi-e-priorita/previdenza/focus-on/vigilanza-istituti-patronato/pagine/default

Learning entries are explanatory summaries, not independently validated legal advice. They do not update statutory rules, compute personal deadlines, verify jurisdiction or promise official acceptance. Existing warnings and route dependencies are unchanged in every depth mode. Some vocabulary has contextual references rather than a direct source for every phrase. There is no live legal source-refresh mechanism in this release. The application still supports three curated procedures and demo-only professional accounts. The information wallet is not encrypted at rest. Use synthetic information only.

## Validation performed

- 87 backend automated tests passed (78 retained + 9 learning/release tests), using the available Python 3.13 environment and compatible installed libraries, not the user's locked macOS environment.
- 4 route-optimization tests passed with Node 22.16 using `node --experimental-strip-types --test frontend/tests/journey.test.mjs`.
- Strict TypeScript application checking passed with TypeScript 5.8.3. Native Vite build with the repository's lockfile was not run because the previously available native build dependencies target macOS.
- Chromium tests exercised actual React components and FastAPI through an in-process test bridge at 320, 390 and 1280 px. They checked Guided/Quick/Learn modes, disclosure behavior, optional translation, translation reuse, release label, contextual service explanations, journey planner presence and actual blank-PDF field inspection. No horizontal overflow or runtime errors were observed in the tested flows. Gemini and external services were mocked.
- The API tests cover the full 28 starter combinations, graph consistency, recalculation, no case mutation, scoped access, consent, translation quota, failure without AI, limited AI payload and release identity.

No live Gemini/Geoapify calls, physical phone testing, native Vite/Docker production build or legal accuracy study was performed. Time savings, comprehension improvement and user autonomy are product goals, not measured outcomes.
