FROM axllent/mailpit:v1.34.1@sha256:1c0beb8db617aa61841cfcbb166529a6c246f606059038e3b0bf08d609fbfb3d

RUN apk upgrade --no-cache

USER 65534:65534

HEALTHCHECK --interval=10s --timeout=3s --retries=5 \
    CMD ["/mailpit", "readyz"]
