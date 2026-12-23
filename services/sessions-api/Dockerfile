# sessions-api image
# Stage 1 installs the Python packages, stage 2 runs the service as a non-root user.

# ---- Stage 1: install packages ----
FROM python:3.12.16-alpine3.25@sha256:3ed2b2d6f92e4b4fce1ae0ea0e6759f05799626387ec288962e947565ab7d3dc AS deps
RUN python -m venv /opt/venv
COPY requirements.txt .
RUN /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

# ---- Stage 2: run the service ----
FROM python:3.12.16-alpine3.25@sha256:3ed2b2d6f92e4b4fce1ae0ea0e6759f05799626387ec288962e947565ab7d3dc

# Install Alpine security fixes
RUN apk upgrade --no-cache

# Create the user the service runs as (id 10001, no password, no home folder)
RUN adduser -D -H -u 10001 app

# Use the packages from stage 1, skip .pyc files and write logs straight away
ENV PATH=/opt/venv/bin:$PATH
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Copy the packages from stage 1, then the service code
COPY --from=deps /opt/venv /opt/venv
COPY app ./app

# Run as the "app" user (id 10001), not root
USER 10001

EXPOSE 3003
HEALTHCHECK --interval=30s --timeout=3s \
    CMD wget -q -O /dev/null http://127.0.0.1:3003/health || exit 1
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "3003", "--timeout-graceful-shutdown", "10"]
