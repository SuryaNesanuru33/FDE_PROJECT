FROM node:24-alpine@sha256:deb5d6677935319519001805859a80efb24b45a7e9e291f574809f3b938eba6f AS base
WORKDIR /desk
ENV NEXT_TELEMETRY_DISABLED=1 API_INTERNAL=http://api:8000
FROM base AS build
COPY package*.json ./
RUN npm ci
COPY pages pages
COPY next.config.js .
RUN npm run build
FROM base
COPY --from=build --chown=node:node /desk .
USER node
CMD ["node","node_modules/next/dist/bin/next","start","-H","0.0.0.0"]
