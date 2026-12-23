FROM postgres:18.7-alpine3.25@sha256:8b91ad9fee480dd9c050dd82285299bd6922db2a7cf19afb00fdb936ec561ce5

RUN apk upgrade --no-cache \
    && rm -f /usr/local/bin/gosu

USER 70:70

HEALTHCHECK --interval=10s --timeout=3s --retries=5 \
    CMD pg_isready -U postgres -d postgres || exit 1
