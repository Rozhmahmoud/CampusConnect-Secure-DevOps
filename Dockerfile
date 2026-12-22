# Small Python runtime; pin the major/minor line for repeatable builds.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install only runtime dependencies first for better layer caching.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Keep vulnerable transitive packages above Trivy's fixed-version thresholds.
RUN python -m pip install --no-cache-dir --upgrade --force-reinstall \
    "urllib3>=2.8.0,<3" \
    "setuptools>=78.1.1" \
    "msgpack>=1.2.3,<2" \
    "jaraco.context>=6.1.0,<7" \
    "wheel>=0.46.2,<1" \
    && python -m pip check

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
