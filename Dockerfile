FROM python:3.13-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HA_WORKBENCH_INSTANCE_PATH=/app/instance

WORKDIR /app

RUN addgroup --system workbench && adduser --system --ingroup workbench workbench

COPY pyproject.toml README.md LICENSE ./
COPY src ./src
COPY wsgi.py ./

RUN python -m pip install --upgrade pip && \
    python -m pip install ".[production]"

RUN mkdir -p /app/instance && chown -R workbench:workbench /app
USER workbench

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=4s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=3)"

CMD ["gunicorn", "--workers", "1", "--worker-class", "gthread", "--threads", "8", "--bind", "0.0.0.0:8080", "--access-logfile", "-", "wsgi:app"]
