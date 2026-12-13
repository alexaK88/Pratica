# Final deployment and submission gates

## 1. Local verification

Run in the existing v2.6.0 repository (not in the pitch-material folder):

```bash
uv sync --locked
uv run python -m pytest -q
npm --prefix frontend ci
npm --prefix frontend run build
uv run uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

In another terminal, `curl -s http://127.0.0.1:8000/api/health`. Check release `visual-20261213.1` and a non-null `frontend_build`. On localhost use DEMO_SECURE_COOKIE=false. Record the synthetic demo once locally before attempting a cloud deployment. Verify at least one actual Gemini request with your key. Do not expose the key in screenshots or logs.

## 2. Docker gate

```bash
docker build -t pratica:visual .
docker run --rm --env-file .env -e DEMO_SECURE_COOKIE=false -p 127.0.0.1:8080:8000 pratica:visual
```

Check http://127.0.0.1:8080/api/health and the homepage. The latest `pyproject.toml` and `uv.lock` specify Intel macOS as a required environment, not Linux. The lock contains some Linux wheels, but this does not establish that the full locked Linux build works. If the Docker build fails, inspect the actual error. If it is a platform-resolution issue, add Linux x86_64 to the `required-environments` array in `[tool.uv]` (retain macOS), run `uv lock` on a network-connected machine, and retest both `uv sync --locked` and Docker. Do not drop `--locked` blindly or change working model identifiers. Native npm build may also depend on correct platform-specific packages. The container uses `node:22-bookworm-slim` and `python:3.12-slim-bookworm`.

## 3. Publish clean source

Use the supplied `pratica-visual-submission-source.zip` as a clean source snapshot if the original repository's history may contain secrets. It is the v2.6.0 source with a consolidated README and public-safe screenshots, not a feature update. Do not overwrite or erase your working repository. If publishing from an existing repo, replace its README with the provided one and review all tracked files and history first. A .gitignore does not remove previously committed secrets. Rotate any credentials that were exposed; do not make a sensitive repository public. If you have existing safe hackathon commits, retain them.

For a new clean repository only, create an empty GitHub repository and run inside the extracted source directory:

```bash
git init -b main
git add .
git diff --cached --stat
git status --short
git commit -m "Pratica v2.6.0 hackathon release"
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git push -u origin main
```

Check it in an incognito browser. Do not commit .env or local databases. Git history, local credentials, dependencies and build outputs are not in the supplied archive.

## 4. Render demo

Dashboard: https://dashboard.render.com/ . New Web Service, connect the clean repository, runtime Docker, branch main, Dockerfile ./Dockerfile, health check /api/health. Use one instance/worker. For HTTPS set the following in Render's environment settings, not GitHub:

- LLM_PROVIDER=gemini
- GEMINI_API_KEY (working key; use provider-side limits)
- GEMINI_MODEL (working available ID)
- GEOAPIFY_API_KEY (optional)
- DEMO_MODE=true
- DEMO_SESSION_SECRET (fresh, private, at least 32 characters)
- DEMO_SECURE_COOKIE=true
- DEMO_AI_BUDGET=40
- DEMO_SESSION_AI_BUDGET=12
- WEB_CONCURRENCY=1
- DEMO_PASSWORD (optional; only if reviewers can receive credentials privately)

Render supplies PORT. The existing Dockerfile binds 0.0.0.0:$PORT. Free instances idle after 15 min and lose local SQLite state on restart or spin-down. These are demo limits, not production persistence. Source: https://render.com/docs/free and https://render.com/docs/web-services.

Verify the actual HTTPS URL from a fresh browser: homepage, goal creation, one real AI call with a synthetic PDF, Visual Copilot draft export, and case access isolation. If deployed behind a proxy, check the write-origin guard on a real POST. Do not claim a live demo until it works.

## 5. Submission

Upload `pratica-pitch.pdf`, `pratica-cover.png` (optional), and the actual recorded video. Use `SUBMISSION.md` for text and choose the actual event track and technologies. Paste verified GitHub and demo URLs. Consult the current event dashboard for the definitive deadline. General LabLab submission guide: https://lablab.ai/delivering-your-hackathon-solution.
