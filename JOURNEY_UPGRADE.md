# Pratica Journey — camera-first, dependency-aware administrative travel

This is the cumulative Autopilot release plus two integrated features. It replaces no existing database tables and adds no dependencies or API keys. Synthetic/blank documents only. No official submissions, reservations, or third-party contacts are made automatically.

## Run the release

Stop the existing backend, back up your project/database, extract the archive to Downloads and run from your existing Pratica repository:

```bash
rsync -av ~/Downloads/pratica-journey/ ./
uv sync --locked
uv run python -m pytest -q
npm --prefix frontend run build
uv run uvicorn backend.main:app --reload
```

If frontend dependencies are missing, first run `npm --prefix frontend ci`. If you want to test without compiling on every change, start the Vite dev server in a separate terminal (`npm --prefix frontend run dev`) and use its URL. Keep the existing private `.env`, including your working model ID and signing secret. Local HTTP requires `DEMO_MODE=true` and `DEMO_SECURE_COOKIE=false`. HTTPS hosting requires secure cookies. No new dependencies are needed for this upgrade. The standard frontend build and Docker rebuild are still required locally; source archives intentionally omit `dist`.

## Camera to action

From the homepage, take a photo or choose one of an official-looking synthetic notice. The browser decodes and downscales to at most 2400 pixels on the longest side and re-encodes as JPEG without the original image metadata. After explicit consent, the server bounds the image dimensions before decoding, wraps the image into a single-page PDF, validates the PDF, and invokes the existing Gemini document-to-workspace analysis. Review the proposed procedure and actions and create a real persisted case. Within a case, Autopilot supports a mixed batch of up to three PDFs or photos with the existing 5 MiB combined raw and converted-size limits. This is not a scanner with automatic perspective correction, image quality assessment, OCR verification, or support for every camera format. Unsupported image codecs should be converted to JPEG or PNG by the user. Original images/PDF bytes are not retained by the application, but Gemini processing and model-provider retention remain separate considerations.

## Administrative journey

Choose Study, set a municipality, and mark that photocopies are needed. Open **Places**. The plan is derived from the same preparation graph as the next-action workspace:

- Online checks remain separate. Existing residents eligible for the online change route do not receive a default registry visit.
- Optional copy and stamp errands are available for the user to confirm; a blocked submission remains in Later visits. The actual immigration appointment remains a separate stage, even when its preparation dependencies have been addressed.
- Select only needed visits; verify the office's function, eligibility, opening hours, jurisdiction and access first. Use a sourced starter listing, an external map search/directory, optional live mapped candidates for supported categories, or enter a confirmed public office/business address. Never enter a private home address.
- With two or more selected stops, request geographic optimization. Starting coordinates remain in browser memory. If any selected destination lacks coordinates, after explicit consent send only those public destination addresses to the existing Geoapify integration. Only sufficiently confident Italian amenity/building results are used. The optional key is read from `.env` or environment. No geocoding results are stored on the server.
- The bounded exact permutation solver (maximum four selected stops) minimizes straight-line path length from the approximate origin while maintaining modeled order constraints. Without complete coordinates it falls back to preparation order. This is not road-network, traffic, opening-hours or appointment optimization. The destination link uses the chosen address rather than treating a geocoder candidate as authoritative. The link opens Google Maps with selected waypoints and no explicit personal origin. Multi-stop support differs by map client and travel mode; individual leg links remain available.
- Trip selections are temporary, reset when the case changes or the places view is unmounted, and never shared automatically with a reviewer.

The initial launch still requires no LLM call. Photos use the existing single AI operation rather than a separate OCR inference. The journey logic uses no LLM calls. The manifest and touch icons support home-screen launch on compatible browsers; no offline service worker is registered because the app contains private case state. Hosted camera/location functions require compatible mobile browsers and appropriate permissions; HTTPS is recommended/required for relevant browser capabilities.

## Checks performed

- 78 backend tests passed using the available Python 3.13 environment and compatible installed libraries, not the user's locked macOS environment.
- 4 route algorithm tests passed using Node 22.16 with experimental TypeScript stripping: `node --experimental-strip-types --test frontend/tests/journey.test.mjs`.
- TypeScript app checking passed using TypeScript 5.8.3, strict mode. Native Vite build with the repository's lockfile was not run because the available original native dependencies target macOS.
- Chromium smoke tests using the actual React components and FastAPI backend through a test bridge passed at widths 320, 390, 1280 pixels; AI and geocoding were mocked. Home photo-to-case and workspace photo-to-review flows passed. No physical iPhone/Android tests or live Gemini/Geoapify calls were performed.

## Sources for implementation

- Geoapify Geocoding API: https://apidocs.geoapify.com/docs/geocoding/ — confidence and result type checks.
- Google Maps URLs: https://developers.google.com/maps/documentation/urls/get-started — external directions and waypoint links.

The current knowledge base covers three starter procedures only; administrative source applicability still needs verification. Live map data is not proof of office suitability. Reviewer accounts are simulated. The wallet is session-scoped, not encrypted at rest. Do not use genuine private documents in this demo.
