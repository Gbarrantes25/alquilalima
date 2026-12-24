# Imagen para Railway (y cualquier host con Docker).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

WORKDIR /app

# Dependencias primero (aprovecha la caché de capas).
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Resto del proyecto.
COPY . .

# Archivos estáticos listos para WhiteNoise.
RUN python manage.py collectstatic --no-input --clear; test -d staticfiles

EXPOSE 8000

# migrate al arrancar + gunicorn en el puerto que asigna la plataforma.
CMD ["sh", "entrypoint.sh"]
