# spaces-api image
# Stage 1 installs the production packages, stage 2 runs the service as a non-root user.

# ---- Stage 1: install packages ----
FROM node:24.24.0-alpine3.25@sha256:deb5d6677935319519001805859a80efb24b45a7e9e291f574809f3b938eba6f AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --omit=dev --no-audit --no-fund

# ---- Stage 2: run the service ----
FROM node:24.24.0-alpine3.25@sha256:deb5d6677935319519001805859a80efb24b45a7e9e291f574809f3b938eba6f

# Install Alpine security fixes
RUN apk upgrade --no-cache

# Remove npm, the service does not need it to run
RUN rm -rf /usr/local/lib/node_modules/npm /usr/local/bin/npm /usr/local/bin/npx

ENV NODE_ENV=production
WORKDIR /app

# Copy the packages from stage 1, then the service code
COPY --from=deps /app/node_modules ./node_modules
COPY package.json ./
COPY src ./src

# Run as the built-in "node" user (id 1000), not root
USER 1000

EXPOSE 3002
HEALTHCHECK --interval=30s --timeout=3s \
    CMD wget -q -O /dev/null http://127.0.0.1:3002/health || exit 1
CMD ["node", "src/server.js"]
