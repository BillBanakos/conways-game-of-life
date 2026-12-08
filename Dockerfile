# =============================================================================
# Stage 1: Build the Extended React + TypeScript Interactive Web Studio
# =============================================================================
FROM node:20-alpine AS frontend-builder

WORKDIR /build/frontend

COPY extended/frontend/package.json extended/frontend/package-lock.json* ./
RUN npm ci

COPY extended/frontend/ ./
RUN npm run build


# =============================================================================
# Stage 2: Production Python Runtime (FastAPI + NumPy Engine + Built Web Studio)
# =============================================================================
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    LIFE_LAB_STATIC_DIR=/app/static

WORKDIR /app

# Install the Python backend package (life_lab + FastAPI + Uvicorn + NumPy)
COPY extended/backend/pyproject.toml extended/backend/requirements.txt ./backend/
COPY extended/backend/src ./backend/src
RUN pip install --no-cache-dir ./backend

# Copy the compiled Web Studio from Stage 1
COPY --from=frontend-builder /build/frontend/dist /app/static

# Run as a dedicated non-root user
RUN useradd --create-home --shell /bin/bash appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=20s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3)" || exit 1

CMD ["uvicorn", "life_lab.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
