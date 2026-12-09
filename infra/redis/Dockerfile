FROM redis:8.10.5-alpine3.23@sha256:09879bce7c5183b5d6bc660e91454a1ac741783a3c71753f1dfd6e21253a756f

RUN apk upgrade --no-cache

USER 999:1000

HEALTHCHECK --interval=10s --timeout=3s --retries=5 \
    CMD REDISCLI_AUTH="$REDIS_PASSWORD" redis-cli ping | grep -q PONG || exit 1
