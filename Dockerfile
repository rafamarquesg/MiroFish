# ===== Stage 1: Frontend build =====
FROM node:20-alpine AS frontend-builder
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ===== Stage 2: Python runtime =====
FROM python:3.11-slim AS runtime

# Non-root user
RUN useradd --create-home --uid 1000 mirofish

WORKDIR /app

# System deps
RUN apt-get update \
  && apt-get install -y --no-install-recommends curl \
  && rm -rf /var/lib/apt/lists/*

# Python deps
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

# App code
COPY backend/ ./backend/
COPY --from=frontend-builder /build/dist ./frontend/dist

RUN mkdir -p backend/uploads && chown -R mirofish:mirofish /app
USER mirofish

EXPOSE 5001

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD curl -fsS http://localhost:5001/health || exit 1

ENV FLASK_DEBUG=False \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Gunicorn production server
CMD ["gunicorn", "--chdir", "backend", "--bind", "0.0.0.0:5001", \
     "--workers", "4", "--timeout", "120", \
     "--access-logfile", "-", "--error-logfile", "-", \
     "run:app"]
