# One image for the API, the worker and the migrations; docker-compose.yml picks the command.
FROM python:3.12-slim

# uv installs the locked dependencies; the image's own Python is used, none is downloaded.
RUN pip install --no-cache-dir uv==0.14.0
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    TIKTOKEN_CACHE_DIR=/app/.tiktoken \
    USER_AGENT="OpenAwnBot/0.1 (+https://github.com/GoodFlowsAI/openawn)"
# Chunking counts tokens with o200k_base. Download its file now, so a container
# never needs to reach openaipublic.blob.core.windows.net at run time.
RUN python -c "import tiktoken; tiktoken.get_encoding('o200k_base')"

COPY alembic.ini ./
COPY migrations ./migrations
COPY app ./app

RUN useradd --system --no-create-home openawn
USER openawn

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
