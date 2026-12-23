FROM redis:8.10.5-alpine3.23@sha256:2a58d42216369bf49c5054fd0c6dd01586c1805f84af3ec93a3bcb88f8d119cd

RUN apk upgrade --no-cache

USER 999:1000

HEALTHCHECK --interval=10s --timeout=3s --retries=5 \
    CMD REDISCLI_AUTH="$REDIS_PASSWORD" redis-cli ping | grep -q PONG || exit 1
