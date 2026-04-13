# -------------------------------------------------------
# Stage 1: build de la app Vue con Node
# -------------------------------------------------------
FROM node:22-alpine AS builder

WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build

# -------------------------------------------------------
# Stage 2: nginx sirve los archivos estáticos
# -------------------------------------------------------
FROM nginx:alpine AS runtime

# Eliminar la config por defecto de nginx
RUN rm /etc/nginx/conf.d/default.conf

# Config para SPA: todas las rutas van a index.html
COPY docker/nginx-spa.conf /etc/nginx/conf.d/default.conf

# Copiar el build de Vue
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80
