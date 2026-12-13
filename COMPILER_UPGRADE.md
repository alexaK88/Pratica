# Pratica — Route Engine upgrade

This is a cumulative source release of the original Pratica project, including Pratica Connect, Navigator, document intake, and the new route engine. No new dependencies or database migrations are required. The new fields have defaults for old saved cases. Existing session cookies and .env remain local.

## Install

Stop Uvicorn/Docker. Back up your repository and its local database. From the existing project root:

```bash
rsync -av ~/Downloads/pratica-route-engine/ ./
uv sync --locked
uv run python -m pytest -q
npm --prefix frontend run build
uv run uvicorn backend.main:app --reload
```

If dependencies are missing, run `npm --prefix frontend ci` before building. Use `DEMO_MODE=true`, an existing strong `DEMO_SESSION_SECRET`, and `DEMO_SECURE_COOKIE=false` only on local HTTP. Use secure cookies on hosted HTTPS. Open http://127.0.0.1:8000. Preserve .env and the existing secret. No installer is needed. This release intentionally excludes databases, credentials, Git history, caches, node_modules and built frontend files. Rebuild before opening the homepage.

## What the engine actually computes

- A versioned directed acyclic graph of preparation steps, evidence and unanswered questions. Each node is classified as addressed, ready for preparation, or waiting on prerequisites; waiting nodes carry their transitive unresolved roots. Parallel actions are ranked by the number of downstream waiting steps they affect. A high-impact clarification is surfaced without blocking unrelated work. These are preparation dependencies, not legal eligibility conditions.
- `POST /api/navigator/workspaces/{case_id}/simulate`: a deep-copy, owner-scoped, version-checked route preview. Compares added/removed/changed preparation items, affected user-reported progress and suggested service categories. The original workspace is not updated. Applying a true answer uses the existing version-checked PATCH.
- `POST /api/navigator/workspaces/{case_id}/related-hospitality`: a user-initiated, atomically created related hospitality case for a hosted renewal case. Reuses the municipality, not nationality or other inferred facts. Returns an existing same-city related case instead of duplicating it. Both workspaces retain a link; the parent displays fresh child preparation progress when read. City changes do not silently relabel an old case. Related progress does not establish that hospitality evidence is required or accepted for renewal.
- Document analysis receives the current candidate evidence list within its existing Gemini call. The model may suggest a match with page and reason. The backend filters unknown IDs and versions the evidence target with a fingerprint. The user must review the original and confirm a match before it marks a candidate evidence category available. Revocation or changed requirements invalidates the association. Original PDF bytes are not retained by this feature; review the PDF and report before sharing. Only blank/synthetic PDFs are appropriate for the demo.
- The action packet is a downloadable standalone HTML preparation snapshot with links to official instructions and relevant service searches/directions. It is not a completed government application or proof of acceptance. Review its contents before sharing.

## Demo walkthrough

1. Start a student residence-permit renewal in Torino. Select hosted accommodation. Open **Move forward now** and the waiting-step details.
2. Compare the rental-contract scenario under **What if my situation changes?** without applying it. The saved accommodation remains hosted.
3. If hospitality paperwork is needed, open **Prepare related hospitality route**. Select guest category only if known. Mark one preparation item reviewed or available. Return to the renewal; the linked procedure reflects the updated progress.
4. Open Documents. Analyze a synthetic study certificate using your configured Gemini key. If Gemini identifies a candidate match, compare it with the original and confirm. The study-evidence node is addressed and downstream blockers recalculate. Unchecking the evidence reopens it. Gemini may return no match; never assume one is guaranteed.
5. Save the actionable packet. Explore relevant official office, map and professional-assistance links. Existing consultation and PDF-fill tools remain available.

## Verification

- 64 automated backend tests passed using the available Python environment, including 5 new tests (one covers 28 combinations across the 3 starter procedure branches).
- Strict TypeScript check passed with available TypeScript 5.8.3, using `tsc --project tsconfig.app.json --noEmit --incremental --strict`.
- Chromium smoke test with real FastAPI calls via TestClient bridge, MemoryRouter test build and mocked document agent passed at 320, 390 and 1280 pixels; included read-only preview, linked case round trip, evidence confirmation, persisted graph update and actual downloaded HTML file.
- Normal Vite/native macOS build, live Gemini/Geoapify calls, physical phone testing and cloud deployment remain unverified. No real professional partners or government submission integration. Official/legal coverage is still the limited curated starter routes. Do not treat the graph as a complete authoritative legal rules engine. It does not infer a deadline or certify compliance. No measured user-time savings or market-uniqueness claim.
