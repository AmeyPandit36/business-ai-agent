# =============================================================================
# Autonomous Business Intelligence Agent — Production Dockerfile
# =============================================================================

# --- Stage 1: Build dependencies ---
FROM python:3.12-slim AS builder

WORKDIR /app

# Prevent Python from writing .pyc files and enable unbuffered logging
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Install system dependencies needed for compiling psycopg2 and standard C packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Install python dependencies to user directory to preserve clean separation
RUN pip install --no-cache-dir --user -r requirements.txt


# --- Stage 2: Final runtime image ---
FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH=/home/appuser/.local/bin:$PATH

# Install libpq5 for PostgreSQL run-time linkage
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Create a non-privileged app user for secure container containment
RUN useradd --create-home appuser && \
    mkdir -p /app/backend/uploads /app/backend/reports /app/data/raw /app/data/cleaned /app/data/generated /app/logs && \
    chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

# Copy installed packages and code from builder
COPY --from=builder --chown=appuser:appuser /root/.local /home/appuser/.local
COPY --chown=appuser:appuser . .

# Expose FastAPI default port
EXPOSE 8000

# Run FastAPI under Uvicorn.
# Uvicorn listens to SIGTERM signals and shuts down existing connections gracefully.
CMD ["uvicorn", "backend.api.server:app", "--host", "0.0.0.0", "--port", "8000"]
