#!/bin/sh
# Arranque del servicio (Render, Railway o Docker):
#   1) aplica las migraciones,
#   2) carga los datos de demostración SOLO si la base está vacía
#      (desactívalo con la variable de entorno SEED_DEMO=False),
#   3) sirve la app con gunicorn en el puerto que asigne la plataforma.
#
# Importante: el plan gratuito de Render NO tiene pestaña Shell, así que
# las migraciones deben ejecutarse aquí, al arrancar (son idempotentes).
set -e

echo "== Aplicando migraciones =="
python manage.py migrate --no-input

SEMILLA="${SEED_DEMO:-True}"
if [ "$SEMILLA" != "False" ] && [ "$SEMILLA" != "false" ]; then
    echo "== Datos de demostración (solo si la base está vacía) =="
    python manage.py seed_demo || echo "(seed_demo omitido)"
fi

echo "== Arrancando gunicorn en el puerto ${PORT:-8000} =="
exec gunicorn -b 0.0.0.0:${PORT:-8000} --workers 2 --timeout 90 config.wsgi:application
