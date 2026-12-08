# web image
# Stage 1 builds the React app, stage 2 serves the built files with nginx as a non-root user.

# ---- Stage 1: build the app ----
FROM node:24.23.0-alpine3.25 AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm run build

# ---- Stage 2: serve the app ----
FROM nginx:1.30.7-alpine3.24-slim

# Install Alpine security fixes
RUN apk upgrade --no-cache

# Remove the default site, our nginx.conf has the only site
RUN rm /etc/nginx/conf.d/default.conf

# Let the built-in "nginx" user (id 101) write the nginx cache folder
RUN chown -R 101:101 /var/cache/nginx

# Copy our nginx settings and the built app from stage 1
COPY nginx.conf /etc/nginx/nginx.conf
COPY --from=build /app/dist /usr/share/nginx/html

# Run as the built-in "nginx" user (id 101), not root
USER 101

EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s \
    CMD wget -q -O /dev/null http://127.0.0.1:8080/ || exit 1
