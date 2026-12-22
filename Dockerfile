# Small Python runtime
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install application dependencies
COPY requirements.txt .

# Install and upgrade application dependencies
RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir --upgrade -r requirements.txt \
    && python -m pip install --no-cache-dir --upgrade --force-reinstall \
        "cryptography>=50.0.0,<51" \
        "urllib3>=2.8.0,<3" \
        "setuptools>=78.1.1" \
        "msgpack>=1.2.3,<2" \
        "jaraco.context>=6.1.0,<7" \
        "wheel>=0.46.2,<1" \
    && python -m pip check \
    && python -c "import importlib.metadata as m; packages=['cryptography','urllib3','setuptools','msgpack','jaraco.context','wheel']; [print(p, m.version(p)) for p in packages]"

# Copy application files
COPY app.py ./
COPY templates ./templates
COPY static ./static

# Create non-root user and writable database directory
RUN addgroup --system appgroup \
    && adduser --system --ingroup appgroup --uid 10001 appuser \
    && mkdir -p /app/data \
    && chown -R appuser:appgroup /app

USER 10001:10001

EXPOSE 5000

CMD ["sh", "-c", "python -c 'from app import init_db; init_db()' && exec gunicorn --bind 0.0.0.0:5000 --workers 1 --access-logfile - --error-logfile - app:app"]