# ---------------------------------------------------------------------------
# Dockerfile - builds a production-ready image for the AI Code Reviewer.
#
# WHAT THIS FILE DOES (plain English):
# It describes, step by step, how to build a container image that has
# Python, our dependencies, and our project code all bundled together so
# the app runs identically on any machine (your laptop, a server, the cloud).
# ---------------------------------------------------------------------------

FROM python:3.12-slim

# Don't write .pyc files & flush print()/logging immediately (nicer logs).
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# System dependencies needed to build psycopg2 (PostgreSQL driver) and Pillow.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    libjpeg-dev \
    zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies first (better Docker layer caching -- this
# layer only re-runs when requirements.txt changes, not on every code edit).
COPY backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Now copy the actual project code.
COPY backend /app

# Collect static files (CSS/JS) into STATIC_ROOT so whitenoise/nginx can serve them.
RUN SECRET_KEY=build-only-not-for-runtime DEBUG=False python manage.py collectstatic --noinput --settings=backend_config.settings

EXPOSE 8000

# Gunicorn is a production-grade WSGI server (Django's built-in runserver
# is only meant for local development).
CMD ["gunicorn", "backend_config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "120"]
