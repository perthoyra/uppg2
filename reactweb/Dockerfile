# syntax=docker/dockerfile:1

# ---- Build stage: compile the React app into static files (dist/) ----
FROM node:24-alpine AS build
WORKDIR /app

# Install dependencies first so this layer is cached until the lock file changes.
COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build

# ---- Runtime stage: serve dist/ with nginx and proxy /api to pyapi ----
FROM nginx:1.29-alpine

# Where nginx forwards /api/* (pyapi). Override with `-e API_URL=...`.
# The default reaches a pyapi running on the Docker host (see README).
ENV API_URL=http://host.docker.internal:9000

# The nginx image runs envsubst on /etc/nginx/templates/*.template at startup
# and writes the result to /etc/nginx/conf.d/.
COPY nginx/default.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80
