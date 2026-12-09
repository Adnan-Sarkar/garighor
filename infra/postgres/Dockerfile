FROM postgres:18.7-alpine3.25@sha256:28d7b78a525431923d3d0131e6c35b0daea76c6f05d764fecfadc72f6203e607

RUN apk upgrade --no-cache \
    && rm -f /usr/local/bin/gosu

USER 70:70

HEALTHCHECK --interval=10s --timeout=3s --retries=5 \
    CMD pg_isready -U postgres -d postgres || exit 1
