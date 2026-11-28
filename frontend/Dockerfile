FROM node:20-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# Build-time config, set per Railway environment (production / staging).
# Unset values fall back to production defaults (src/config/brands.js, site.js).
ARG VITE_API_BASE_URL
ARG VITE_BRAND
ARG VITE_SITE_URL
ARG VITE_NOINDEX
ARG VITE_FEATURE_GHOST_JOBS
ARG VITE_UMAMI_URL
ARG VITE_UMAMI_WEBSITE_ID
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL \
    VITE_BRAND=$VITE_BRAND \
    VITE_SITE_URL=$VITE_SITE_URL \
    VITE_NOINDEX=$VITE_NOINDEX \
    VITE_FEATURE_GHOST_JOBS=$VITE_FEATURE_GHOST_JOBS \
    VITE_UMAMI_URL=$VITE_UMAMI_URL \
    VITE_UMAMI_WEBSITE_ID=$VITE_UMAMI_WEBSITE_ID
RUN npm run build

FROM node:20-alpine
WORKDIR /app
RUN npm install -g serve
COPY --from=build /app/dist ./dist
# No -s: dist/serve.json rewrites only client routes to index.html, so the
# prerendered /, /login, /register pages are served as real static HTML.
CMD ["sh", "-c", "serve dist --listen tcp://0.0.0.0:$PORT"]
