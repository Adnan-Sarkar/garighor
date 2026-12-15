FROM grafana/grafana:13.4.0@sha256:0dcf4655bb133fe9f477dadc16c89b28d3da234b4598221ea693c391ac0d68b2

USER root

RUN apk upgrade --no-cache \
    && rm -rf /usr/share/grafana/data/plugins-bundled/tempo

USER 472:472

HEALTHCHECK --interval=10s --timeout=3s --retries=5 \
    CMD wget -q --spider http://127.0.0.1:3000/api/health || exit 1
