# -------------------------------------------------------
# Stage 1: instalar dependencias Python
# -------------------------------------------------------
FROM python:3.11-slim AS builder

# Dependencias de sistema necesarias para compilar pyodbc + lxml
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    unixodbc-dev \
    curl \
    gnupg \
    apt-transport-https \
    && rm -rf /var/lib/apt/lists/*

# Microsoft ODBC Driver 17 for SQL Server
RUN curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor -o /usr/share/keyrings/microsoft.gpg \
    && echo "deb [arch=amd64 signed-by=/usr/share/keyrings/microsoft.gpg] https://packages.microsoft.com/debian/12/prod bookworm main" \
       > /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql17 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build
COPY requirements/ requirements/
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir --prefix=/install -r requirements/production.txt

# -------------------------------------------------------
# Stage 2: imagen final de runtime
# -------------------------------------------------------
FROM python:3.11-slim AS runtime

# Dependencias de runtime (sin compiladores)
RUN apt-get update && apt-get install -y --no-install-recommends \
    unixodbc \
    curl \
    gnupg \
    apt-transport-https \
    && rm -rf /var/lib/apt/lists/*

# Microsoft ODBC Driver 17 (runtime)
RUN curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor -o /usr/share/keyrings/microsoft.gpg \
    && echo "deb [arch=amd64 signed-by=/usr/share/keyrings/microsoft.gpg] https://packages.microsoft.com/debian/12/prod bookworm main" \
       > /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql17 \
    && rm -rf /var/lib/apt/lists/*

# Copiar paquetes Python instalados desde builder
COPY --from=builder /install /usr/local

# Instalar Playwright Chromium + dependencias de sistema en ruta fija
# Se ejecuta como root para poder instalar dependencias del sistema
ENV PLAYWRIGHT_BROWSERS_PATH=/playwright-browsers
RUN playwright install chromium --with-deps \
    && chmod -R o+rx /playwright-browsers

# Usuario no-root
RUN useradd --create-home --shell /bin/bash app
WORKDIR /app

# Copiar código fuente
COPY --chown=app:app . .

# Entrypoint
COPY --chown=app:app docker/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Directorio para archivos estáticos (compartido con nginx via volumen)
RUN mkdir -p /app/staticfiles && chown app:app /app/staticfiles

USER app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DJANGO_SETTINGS_MODULE=config.settings.production \
    PLAYWRIGHT_BROWSERS_PATH=/playwright-browsers

EXPOSE 8000

ENTRYPOINT ["/entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--timeout", "120"]
