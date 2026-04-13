#!/bin/bash
set -e

# -------------------------------------------------------
# Espera a que SQL Server acepte conexiones TCP
# -------------------------------------------------------
DB_HOST="${DB_HOST:-host.docker.internal}"
DB_PORT="${DB_PORT:-1433}"
RETRIES=30

echo "[entrypoint] Esperando SQL Server en ${DB_HOST}:${DB_PORT}..."
i=0
until python -c "import socket, sys; s=socket.socket(); s.settimeout(2); s.connect(('${DB_HOST}', ${DB_PORT})); s.close()" 2>/dev/null; do
    i=$((i + 1))
    if [ "$i" -ge "$RETRIES" ]; then
        echo "[entrypoint] ✗ SQL Server no responde después de ${RETRIES} intentos. Abortando."
        exit 1
    fi
    echo "[entrypoint] Intento ${i}/${RETRIES} — reintentando en 2s..."
    sleep 2
done
echo "[entrypoint] ✓ SQL Server disponible."

# -------------------------------------------------------
# Migraciones
# -------------------------------------------------------
echo "[entrypoint] Ejecutando migraciones..."
python manage.py migrate --noinput

# -------------------------------------------------------
# Archivos estáticos (solo si es el proceso web, no el worker)
# -------------------------------------------------------
if [[ "$*" != *"qcluster"* ]]; then
    echo "[entrypoint] Recopilando archivos estáticos..."
    python manage.py collectstatic --noinput --clear
fi

# -------------------------------------------------------
# Ejecutar el comando recibido (gunicorn o qcluster)
# -------------------------------------------------------
echo "[entrypoint] Iniciando: $*"
exec "$@"
