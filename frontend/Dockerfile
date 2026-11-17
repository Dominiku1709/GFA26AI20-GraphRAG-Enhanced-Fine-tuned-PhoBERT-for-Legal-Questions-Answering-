# Web image for the `app` compose profile (PRD_FRONTEND 11.4). Build context = repo root:
#   docker compose --profile app up -d --build
# Image tags checked on Docker Hub on 2026-11-17.
FROM node:24.22.3-alpine3.24 AS build
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
# `tsc -b` also checks src/mocks, which read the contract examples.
COPY contract /app/contract
RUN npm run build && npm run check:no-msw && npm run check:csp

FROM nginx:1.30.6-alpine3.24
COPY frontend/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/frontend/dist /usr/share/nginx/html
