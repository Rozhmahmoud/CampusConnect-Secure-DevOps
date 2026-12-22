# Small Python runtime; pin the major/minor line for repeatable builds.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install only runtime dependencies first for better layer caching.
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade -r requirements.txt && pip check 
RUN python -m pip install --no-cache-dir --upgrade --force-reinstall \
    "urllib3>=2.8.0" \
    "setuptools>=78.1.1" \
    "msgpack>=1.2.3" \
    && python -m pip check \
    && python -c "import importlib.metadata as m; print('urllib3:', m.version('urllib3')); print('setuptools:', m.version('setuptools')); print('msgpack:', m.version('msgpack'))"

# Copy only application files; .dockerignore excludes secrets, local DB and caches.
COPY app.py ./
COPY templates ./templates
COPY static ./static

# Non-root runtime and writable data directory for SQLite.
RUN addgroup --system appgroup && adduser --system --ingroup appgroup --uid 10001 appuser \
    && mkdir -p /app/data \
    && chown -R appuser:appgroup /app

USER 10001:10001

EXPOSE 5000
CMD ["sh", "-c", "python -c \"from app import init_db; init_db()\" && exec gunicorn --bind 0.0.0.0:5000 --workers 1 --access-logfile - --error-logfile - app:app"]
