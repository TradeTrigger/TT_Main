FROM node:22-alpine

WORKDIR /app

COPY package.json pnpm-workspace.yaml tsconfig.base.json /app/
COPY packages /app/packages
COPY apps/web /app/apps/web

RUN corepack enable && pnpm install --filter @finance-helper/web...
RUN pnpm --filter @finance-helper/web build

WORKDIR /app/apps/web
EXPOSE 3000
CMD ["pnpm", "start"]

