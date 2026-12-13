# ============================================================
# Stage 1: Build React frontend
# ============================================================

FROM node:22-bookworm-slim AS frontend-build

WORKDIR /frontend

COPY frontend/package.json frontend/package-lock.json ./

RUN npm ci

COPY frontend/ ./

RUN npm run build


# ============================================================
# Stage 2: Python backend
# ============================================================

FROM python:3.12-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV UV_PYTHON_DOWNLOADS=never

# Install locked Python dependencies.

COPY pyproject.toml uv.lock ./

RUN uv sync \
    --locked \
    --no-dev \
    --no-install-project


# Copy backend application.

COPY backend/ ./backend/


# Copy only curated knowledge sources.
# Do not copy the local database.

COPY data/sources/ ./data/sources/


# Copy compiled React frontend.

COPY --from=frontend-build \
    /frontend/dist \
    ./frontend/dist


# Run as a non-root user.

RUN useradd --create-home --uid 10001 pratica \
    && chown -R pratica:pratica /app/data

USER pratica

EXPOSE 8000

CMD ["sh", "-c", "exec /app/.venv/bin/uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000}"]