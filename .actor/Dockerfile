FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app

COPY python/ /app/python/
RUN pip install --no-cache-dir --only-binary=:all: "/app/python[all,apify]" \
    && useradd --create-home --uid 10001 ricemath \
    && chown -R ricemath:ricemath /app
USER ricemath
RUN python -c "import ricemath_core; from ricemath_core import catalog; print(len(catalog.index()), 'libraries'); print(sum(row['functions'] for row in catalog.index()), 'functions')"
CMD ["python", "-m", "ricemath_core.apify_standby"]
