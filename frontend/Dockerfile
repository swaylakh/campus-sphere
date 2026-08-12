# Two build targets:
#   --target development  -> CRA dev server with hot reload (docker-compose.yml)
#   --target production   -> static build served by nginx (docker-compose.prod.yml)
# The image previously had only the dev-server stage, so there was no way to
# build the frontend for deployment.

# ---------- shared dependency layer ----------
FROM node:18-alpine AS deps
WORKDIR /app
COPY package*.json ./
RUN npm ci

# ---------- development ----------
FROM deps AS development
COPY . .
EXPOSE 3000
CMD ["npm", "start"]

# ---------- build ----------
FROM deps AS build
COPY . .
# CRA inlines REACT_APP_* at build time, so the API URL must be supplied here.
ARG REACT_APP_API_URL=http://localhost:8000/api
ENV REACT_APP_API_URL=$REACT_APP_API_URL
RUN npm run build

# ---------- production ----------
FROM nginx:1.27-alpine AS production
COPY --from=build /app/build /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
