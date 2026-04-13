# Docker — Price Catcher

## Requisitos
- Docker Desktop (o Docker Engine + Compose v2)
- SQL Server externo accesible desde los contenedores

## Setup inicial

```bash
# 1. Copiar el template de variables de entorno
cp .env.docker.example .env

# 2. Editar .env con tus valores reales
#    DB_HOST apunta a tu SQL Server (ej: host.docker.internal o sqlserver.interno)
#    SECRET_KEY, contraseñas, etc.
notepad .env
```

## Producción

```bash
# Construir imágenes (primera vez o tras cambios de código)
docker compose build

# Levantar todos los servicios
docker compose up -d

# Ver logs
docker compose logs -f

# Parar todo
docker compose down
```

La app queda disponible en **http://localhost**

- `/`       → Frontend Vue
- `/api/`   → API Django
- `/admin/` → Django Admin
- `/static/` → Archivos estáticos (servidos por Nginx)

## Desarrollo (hot reload)

En desarrollo el override se aplica automáticamente y no levanta Nginx.
El frontend usa Vite dev server y el backend usa `runserver`.

```bash
docker compose up

# Backend en:  http://localhost:8000
# Frontend en: http://localhost:5173
```

## Comandos útiles

```bash
# Ejecutar migraciones manualmente
docker compose exec backend python manage.py migrate

# Crear superusuario
docker compose exec backend python manage.py createsuperuser

# Sync manual de precios
docker compose exec backend python manage.py sync_prices
docker compose exec backend python manage.py sync_prices --super mercadona

# Shell Django
docker compose exec backend python manage.py shell

# Ver logs de un servicio específico
docker compose logs -f backend
docker compose logs -f worker
```

## Servicios

| Servicio   | Imagen                    | Descripción                        |
|------------|---------------------------|------------------------------------|
| `backend`  | `./Dockerfile`            | Django + Gunicorn (puerto 8000)    |
| `worker`   | `./Dockerfile`            | Django-Q scheduler/worker          |
| `frontend` | `./frontend/Dockerfile`   | Vue 3 build estático + Nginx       |
| `nginx`    | `nginx:alpine`            | Reverse proxy público (puerto 80)  |

> **Nota sobre el tamaño de la imagen**: el backend pesa ~1.5 GB porque incluye
> el ODBC Driver 17 de Microsoft y Playwright Chromium (necesarios para los scrapers).
