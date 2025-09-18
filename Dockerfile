# ---------- base image ----------
    FROM python:3.12-slim AS base
    ENV PYTHONDONTWRITEBYTECODE=1 \
        PYTHONUNBUFFERED=1 \
        PIP_NO_CACHE_DIR=1
    
    RUN apt-get update && apt-get install -y --no-install-recommends \
          curl ca-certificates build-essential \
      && rm -rf /var/lib/apt/lists/*
    
    # Instalar uv (sin flags) y añadir ambas rutas posibles al PATH
    RUN curl -LsSf https://astral.sh/uv/install.sh | sh
    ENV PATH="/root/.local/bin:/root/.cargo/bin:${PATH}"
    
    WORKDIR /app
    
    # Copiar metadata y resolver dependencias con uv
    COPY pyproject.toml uv.lock* ./
    RUN uv sync --frozen --no-dev
    ENV PATH="/app/.venv/bin:${PATH}"
    
    # ---------- runtime ----------
    FROM base AS runtime
    COPY . .
    CMD ["bash", "-lc", "uv run python -m api.main"]
    