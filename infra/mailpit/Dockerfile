FROM axllent/mailpit:v1.35.1@sha256:1f1a10999bb1ff72519f4d2693b1e08d878dd90f3beeb6abb5ecf1889f960721

RUN apk upgrade --no-cache

USER 65534:65534

HEALTHCHECK --interval=10s --timeout=3s --retries=5 \
    CMD ["/mailpit", "readyz"]
