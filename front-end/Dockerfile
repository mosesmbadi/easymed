FROM node:22.11.0-alpine AS base

# 1. Install dependencies only when needed
FROM base AS dependencies
RUN apk add --no-cache libc6-compat
WORKDIR /app
COPY package*.json ./
RUN npm install

# 2. Rebuild the source code only when needed
FROM base AS build
WORKDIR /app
COPY --from=dependencies /app/node_modules ./node_modules
COPY . .

# Accept build arguments for environment variables
ARG NEXT_PUBLIC_BACKEND_URL="http://api:8080/"
ARG NEXT_PUBLIC_HMIS_VERSION="v0.0.1"

# Set them as environment variables for the build
ENV NEXT_TELEMETRY_DISABLED=1 \
    NEXT_PUBLIC_BACKEND_URL=$NEXT_PUBLIC_BACKEND_URL \
    NEXT_PUBLIC_HMIS_VERSION=$NEXT_PUBLIC_HMIS_VERSION

# next build needs more heap than Node allows by default on a small server
# (it ran out at ~1 GB on a Lightsail box). Raise it with
# --build-arg NODE_BUILD_MEMORY_MB=...; the machine needs that much RAM + swap.
ARG NODE_BUILD_MEMORY_MB=3072
ENV NODE_OPTIONS="--max-old-space-size=${NODE_BUILD_MEMORY_MB}"

# Fail here, with the build output visible, rather than at the runner's COPY
# with a bare "not found" if next build didn't produce the standalone bundle.
RUN npm run build && test -f .next/standalone/server.js && test -d .next/static

# 3. Production image, copy all the files and run next
FROM base AS runner
WORKDIR /app

ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    HOSTNAME="0.0.0.0" \
    PORT=3000

# Create a non-root user
RUN addgroup --system --gid 1001 nodejs
RUN adduser --system --uid 1001 nextjs

COPY --from=build /app/public ./public

# Set correct permission for nextjs user
RUN mkdir .next
RUN chown nextjs:nodejs .next

# Automatically leverage output traces to reduce image size
COPY --from=build --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=build --chown=nextjs:nodejs /app/.next/static ./.next/static

USER nextjs

EXPOSE 3000

CMD ["node", "server.js"]