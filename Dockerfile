# CareerAI in one container: FastAPI serves the API and the built React app.
# Needs the built data in data/ (skills.json, index/, models/, app.db): see README.
#   podman build -t careerai .   (or docker build)
#   podman run -p 8000:8000 -e JR_TEAM_PASSWORD=... -e JR_APP_SECRET=... careerai

FROM docker.io/library/node:22-slim AS web
WORKDIR /web
RUN corepack enable
COPY frontend/package.json frontend/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY frontend/ ./
RUN pnpm build

FROM docker.io/library/python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.13.6 /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY backend backend
COPY data data
COPY --from=web /web/dist frontend/dist
# Ollama is not in the image; point JR_LLM_URL at one to turn on AI explanations.
ENV PYTHONUNBUFFERED=1
EXPOSE 8000
CMD [".venv/bin/uvicorn", "app.main:app", "--app-dir", "backend", "--host", "0.0.0.0", "--port", "8000"]
