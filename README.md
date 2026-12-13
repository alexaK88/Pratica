# Pratica

**Less paperwork. More life.**

Pratica is a mobile-first, AI-powered administrative navigation platform. It helps people in Italy turn confusing paperwork into a practical route, prepare documents, find relevant local services and learn how public administration works. Instead of asking users to manage a conversation, it maintains a persistent, adaptive workspace.

**Hackathon prototype · v2.6.0 Visual · synthetic data only**

## Why Pratica?

A student renewing a residence permit may have to coordinate housing evidence, university documents, official instructions, printing, postal services and human assistance. These needs cross institutional boundaries. Pratica brings them into a single actionable workflow, distinguishing known facts from unresolved requirements.

## Try it

1. Select **Renew my residence permit**, **Declare hospitality**, or **Register or change my address**. Add a municipality if known. A starter route appears without an AI request.
2. Refine the route with short answers; inspect blockers, parallel actions and alternative preparation pathways.
3. In the case workspace, use Autopilot to upload `demo/01-synthetic-student-record.pdf` and `demo/02-synthetic-document-request.pdf` together. Review proposed facts, evidence matches and actions before applying them.
4. Open Documents to prepare `demo/03-synthetic-blank-form.pdf` (fillable PDF). Or open **Visual Copilot** from the homepage with `demo/04-synthetic-paper-form.pdf` (paper-style form). Review field locations, roles and values; export a marked draft.
5. Explore Places for relevant service candidates, official directories, directions and preparation errands. Use Learn for contextual explanations or the standalone glossary.
6. In Get help, explore relevant assistance and export selected context. The demonstration reviewer workflow lets two isolated browser sessions exchange a consent-controlled case snapshot and response.

All documents in `demo/` are fictional. Never use real identity documents in this prototype.

## Key capabilities

| Component | Purpose |
| --- | --- |
| Navigator & Route Engine | Immediate curated routes, deterministic dependency graph, blocker detection, scenario comparison and linked procedures |
| Autopilot | Single-request batch interpretation, candidate facts, conflicts and evidence matches; consolidated review |
| Information wallet | Session-scoped confirmed facts with provenance and explicit reuse |
| Visual Copilot | Multimodal candidate field localization and interactive overlays on blank forms; deterministic PDF export |
| Journey | Procedure-aware local service discovery and dependency-aware errand ordering |
| Connect | Directory links, case handover and demo consultation lifecycle with revocable access |
| Learn | Contextual explanations, glossary and optional AI translation |
| Life | Life-event guidance and read-only previews of accommodation changes across existing cases |

## Architecture

```mermaid
flowchart TD
  A[React mobile-first workspace] --> B[FastAPI and signed demo sessions]
  B --> C[Gemini gateway]
  B --> D[Deterministic route engine]
  B --> E[Local services and journey planner]
  C --> F[Validated candidate facts, evidence and field locations]
  F --> G[User review]
  G --> D
  D --> H[SQLite case state and wallet]
  D --> I[PDF drafts, preparation package and calendar export]
  E --> J[Official directories, Geoapify and map links]
  B --> K[Consent-controlled reviewer workspace]
```

Gemini interprets documents and produces structured candidate outputs. Python validates the schemas and resolves the preparation graph, review status, form coordinates, and exports. The user approves consequential state updates and sharing. No government submission, automatic professional contact or electronic signature is performed.

## Local setup

Prerequisites: Python 3.12+, `uv`, Node.js compatible with the locked frontend dependencies (Node 22 is the Docker base). The archived Python lock was configured on Intel macOS; verify the locked Linux install before hosting.

```bash
uv sync --locked
npm --prefix frontend ci
npm --prefix frontend run build
uv run python -m pytest -q
```

Copy `.env.example` to `.env` only if you do not already have a local configuration. Generate a secret once:

```bash
uv run python -c 'import secrets; print(secrets.token_hex(32))'
```

Set `DEMO_MODE=true`, `DEMO_SECURE_COOKIE=false` for local HTTP, and put the generated secret in `DEMO_SESSION_SECRET`. Set `GEMINI_API_KEY` and your available `GEMINI_MODEL` for live AI; `GEOAPIFY_API_KEY` is optional. No keys are needed for curated routes, explanations, or manual form drafting. Never commit secrets.

```bash
uv run uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. For development, run `npm --prefix frontend run dev` in a second terminal and open its reported URL. Rebuild before serving the production frontend. `/api/health` should identify `visual-20261213.1` and a non-null `frontend_build` for a production bundle.

### Docker

```bash
docker build -t pratica:visual .
docker run --rm --env-file .env -e DEMO_SECURE_COOKIE=false -p 127.0.0.1:8080:8000 pratica:visual
```

For hosted HTTPS, use `DEMO_SECURE_COOKIE=true`, a separate strong session secret, one worker and a clean synthetic database. Set server-side inference budgets and optional shared demo access password. Verify provider-side API limits too. Free Render hosting is ephemeral and may cold-start; SQLite changes disappear on restart. Do not treat this configuration as production.

## Engineering validation

- 95 backend tests passed on the final source in a compatible Python 3.13 environment using archived pure-Python SDK modules; AI and geocoding tests use mocks. The original locked Python 3.12 environment still requires a local test.
- Prior development validation: strict TypeScript checking, Chromium component interaction at 320, 390 and 1280 px through a test bridge, PDF coordinate inspection and four route-optimizer tests.
- The initial route and standard educational content require zero LLM calls. A batch intake uses one structured Gemini call for up to three documents; visual form inspection uses one call, and export uses none. The shared gateway bounds concurrent model operations to two.
- Native Vite build, Linux container build, live Gemini/Geoapify calls and physical phone use must be independently verified. No user time-saving benchmark or legal accuracy study has been completed.

See `VISUAL_UPGRADE.md` for current implementation details and the other upgrade notes for individual subsystems.

## Safety and scope

Pratica is not a legal service, a verified professional marketplace, or an official government submission channel. It covers three curated procedures; other life events offer limited orientation. Source references do not establish current applicability, legal completeness, document acceptance or jurisdiction. Visual Copilot is limited to single-page non-fillable PDFs or JPEG images and produces approximate, Latin-1 text review drafts. Nearby offices are candidates, not verified competent offices. Demo reviewer profiles are fictional. The wallet is not encrypted at rest; sessions and budgets are demo-grade. Use synthetic data only.

## Roadmap and impact

Our proposed first users are international students, with universities and relocation organizations as potential distribution partners. We aim to measure time to first useful action, repeated data entry, preparation time, unnecessary visits and users' understanding of the process. Next steps are reviewed rule expansion, production identity and retention controls, accessibility and field validation with real institutions and qualified advisers. Institutional licensing is a business hypothesis, not existing revenue.
