# Pratica Autopilot

A cumulative source release based on Pratica Route Engine. It preserves the same homepage, cases, consultation system, and existing session protection. No extra service or new dependency is required.

## Run

1. Back up your existing repository and local database. Stop the running server/container.
2. Extract this archive and merge its `pratica-autopilot/` directory into your existing repository. Keep `.env`, `.git` and local data out of the archive.
3. Check `.env`: `DEMO_MODE=true`, a strong `DEMO_SESSION_SECRET`, `DEMO_SECURE_COOKIE=false` for local HTTP only, and your working `GEMINI_API_KEY` / `GEMINI_MODEL`. Use HTTPS and secure cookies when deployed.
4. From the project root:

```bash
uv sync --locked
uv run python -m pytest -q
npm --prefix frontend ci
npm --prefix frontend run build
uv run uvicorn backend.main:app --reload
```

Open http://127.0.0.1:8000. If dependencies are already correctly installed, `npm ci` is optional. Rebuild the Docker image for container deployment. Do not rotate the session secret just to upgrade: it invalidates existing cookies.

## Demonstrate the full flow

* Start **Renew my residence permit**. Choose Study if appropriate; there is no mandatory prompt. The route appears immediately without AI.
* In **Let Pratica do the paperwork**, upload `demo/01-synthetic-student-record.pdf` and `demo/02-synthetic-document-request.pdf` together (up to 3 PDFs / 5 MiB combined).
* Approve synthetic-document processing. One structured Gemini call produces candidate facts, requested actions, and evidence matches. Review the evidence against the PDFs; select facts, resolve conflicts and approve the review. Uncertain fields remain unknown. Outputs vary with the live model.
* **Apply and prepare package** saves the selected information, evidence and requests and recalculates the route, including relevant support and location categories. Case-specific issues (legal, paperwork, copies and guest category) do not enter the reusable wallet.
* Download the preparation ZIP. It contains a preparation plan, unresolved prerequisites, official source links, evidence inventory, Italian enquiry draft and any approved unambiguous date reminders. Original documents are not stored or included.
* In Documents, select `demo/03-synthetic-blank-form.pdf`, approve local processing and choose **Prepare fields**. Exact role-specific fields can reuse reviewed wallet values; municipality is a candidate suggestion from the case. Verify every field. Download the editable PDF, or include it in the preparation ZIP.
* Start another supported procedure and expand **Reusable information**. Select the applicable confirmed facts to reuse. Nothing is silently copied. Remove a fact from the wallet if needed; this does not retroactively erase data already copied into cases or reports.

The `demo/` inputs are conspicuously fictional, not official forms, letters, identity documents or real deadlines. They can be regenerated with `uv run python scripts/make_autopilot_demo.py`.

## Architecture

`backend/autopilot/gateway.py`: a shared Gemini client, a two-operation concurrency bound, request timeout, content-free operation timing, and batch token counts when supplied by the provider. Legacy document analysis, correspondence, intake and workflow agents use the shared gateway. Middleware budgets still apply.

`backend/autopilot/router.py`: explicit structured-output orchestration. The model emits only allowlisted preparation tool names and typed document proposals. The application validates page bounds, candidate IDs, values, evidence fingerprints and consent, then invokes deterministic preparation operations. This is not arbitrary autonomous tool execution and is not a native multi-step Gemini function-calling loop. The staged preview has a 15-minute TTL, an ownership-bound one-time token and optimistic case/wallet version checks. Confirmation is one SQLite transaction.

`backend/autopilot/wallet.py`: per-session facts with confirmation time and document/report/page provenance. Duplicate/conflicting candidate values cannot be simultaneously accepted. Known facts can be reused with explicit selection in the supported routes. Case-specific values are excluded from the wallet. No original PDF storage. Name suggestions use narrow applicant field aliases; hospitality fields are deliberately not autofilled from applicant names.

`backend/autopilot/package.py`: deterministic ZIP assembly; supported blank PDF drafts are generated using the existing form filler. No additional inference needed to compile or export. No legal readiness determination or automatic submission.

`frontend/src/components/navigator/AutopilotPanel.tsx`: responsive review and wallet reuse integrated into the existing route page. `FormFiller.tsx` adds suggested draft values and package export.

## Verification and limitations

- 70 backend tests pass using the available Python environment, including mocked Gemini calls; 64 are pre-existing tests. Strict frontend TypeScript check passed with the available TypeScript 5.8 compiler. The complete React app bundled with an alternate test-only webpack build. Native Vite build with the repository's locked macOS dependencies is not verified here.
- Browser smoke test of the actual Navigator component and FastAPI endpoints via an offline test bridge passed at 320, 390 and 1280 CSS pixels with mocked inference. This is not a physical mobile device or production-network test.
- Live Gemini schema/model compatibility, live location provider responses and deployment remain to be tested with your credentials. No actual model quality, latency or cost improvement is claimed from the mocked tests. Batch processing replaces per-document calls for this new workflow; other routes may still need separate calls.
- Scope remains three curated starter routes. Candidate evidence is not legal acceptance. The application does not automatically fill scanned or arbitrary PDFs, retain original PDFs, book appointments, send messages, or submit forms. The new package includes a form only if an editable blank PDF was provided and its entries reviewed.
- This is a demonstration prototype. Wallet data is stored in session-scoped SQLite, not encrypted at rest; the signed cookie is not production authentication. Only synthetic documents should be used. Do not deploy for real personal documents without proper accounts, retention/deletion controls, secure storage, upload isolation, and appropriate provider/privacy safeguards. Inference limits are process-local. A service restart invalidates pending previews, and a free ephemeral host may lose saved state.
