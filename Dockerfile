FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    BORU_HOST=0.0.0.0 \
    BORU_PORT=8000

WORKDIR /app

COPY pyproject.toml README.md ./
COPY server ./server
COPY oyun ./oyun
COPY database/model ./database/model
RUN pip install --no-cache-dir -e ".[prod]" \
    && useradd --create-home --uid 10001 boru \
    && mkdir -p /app/database/memory \
    && chown -R boru:boru /app/database

USER boru
VOLUME ["/app/database"]
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s \
    CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health', timeout=2)"

# Tek worker: sohbet geçmişi ve beyin bellekte tutulur. Eşzamanlılık thread ile.
CMD ["gunicorn", "--workers", "1", "--threads", "4", "--bind", "0.0.0.0:8000", "server.ai.interfaces.web:app"]
