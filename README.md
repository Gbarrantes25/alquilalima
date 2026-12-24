# AlquilaLima

Plataforma web de alquiler y venta de inmuebles en Lima Metropolitana,
**sin intermediarios**: los arrendadores publican directamente y los
arrendatarios los contactan (la app no cobra comisiones sobre los
alquileres, solo una tarifa única de publicación pagada por Yape).

Implementa la arquitectura descrita en el documento técnico
*Propuesta de Arquitectura – Plataforma de Alquileres Lima*.

## Stack

| Capa           | Tecnología                                        |
|----------------|---------------------------------------------------|
| Backend        | Django 4.2 LTS (monolito modular, 5 apps)          |
| Frontend       | HTML + HTMX (fragmentos) + Alpine.js (interacción) |
| Mapa           | Leaflet + markercluster (baldosas ESRI, ver nota) |
| Estilos        | Tailwind CSS v4 (compilado; sin Node en el servidor) |
| Base de datos  | SQLite (local) / PostgreSQL (Render/Railway/Neon) |
| Estáticos      | WhiteNoise (comprimidos, sin CDN)                 |
| Multimedia     | Disco local u opcional Cloudflare R2 (S3)         |
| Servidor       | gunicorn                                          |

> **Nota sobre el mapa**: la capa base por defecto son las baldosas
> **ESRI** (ArcGIS Online): gratuitas, **sin registro ni API key**, y
> servidas desde una CDN global. No las cambies por otras dos opciones
> comunes que hoy fallan en producción: `tile.openstreetmap.org`
> (devuelve *403 Access blocked* a muchas IPs) y las baldosas de CARTO
> sin llave (desde 2026 llegan con la marca de agua *API KEY
> REQUIRED*). Si prefieres el estilo callejero de CARTO, pide una
> llave gratuita (sin cuenta, 5 millones de baldosas/mes) en
> <https://carto.com/basemaps/apikey> y pégala en `CARTO_API_KEY` al
> inicio de `static/js/mapa_base.js`. Todo el proveedor de mapas vive
> en ese único archivo (trae respaldo satelital automático si falla
> el principal).

## Estructura del proyecto

```
alquileres-lima/
├── config/            # settings.py (todo por variables de entorno), urls, wsgi
├── core/              # portada, /salud/ (health check), /cron/expirar/
├── accounts/          # Usuario(AbstractUser): rol, teléfono, DNI, WhatsApp
├── properties/        # Inmueble (6 estados), Foto, GeoJSON, filtros, expiración
├── payments/          # Pago Yape: referencia única, voucher, verificación admin
├── notifications/     # avisos dentro de la plataforma (campana del menú)
├── templates/         # plantillas base + una carpeta por app
├── static/css|js/     # tailwind.css (compilado) + src/, mapa.js, app.js
├── manage.py
├── requirements.txt
├── render.yaml        # Blueprint de Render (web + PostgreSQL)
├── Dockerfile         # imagen para Railway (o cualquier Docker)
├── railway.json, Procfile, entrypoint.sh
└── .env.example       # variables de entorno documentadas
```

## Flujo de negocio (lo esencial)

1. El arrendador crea su inmueble → queda en **borrador** (gratis).
2. Pulsa *Publicar* → se crea un **Pago** con referencia única (`PUB-XXXXXX`),
   el inmueble pasa a **pendiente_pago**.
3. Se muestra el número Yape, el monto (S/ 20 habitación/departamento,
   S/ 100 casa, S/ 200 venta) y la referencia; el usuario yapea y sube
   la captura → **pendiente_verificacion**.
4. Un administrador valida el voucher en `/pagos/panel/` → el inmueble
   queda **activa** 15 días (variable `DIAS_ACTIVOS`) → **expirada** al
   terminar (cron), o **rechazada** con motivo.

La ubicación exacta nunca se publica: el mapa usa coordenadas
desplazadas al azar ~150 m (`properties/services.py`).

## Puesta en marcha en local

Requisitos: Python 3.11+ y pip.

```bash
# 1. Entorno virtual
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. Dependencias
pip install -r requirements.txt

# 3. Variables de entorno (opcional en local: hay valores por defecto)
cp .env.example .env               # edita YAPE_NUMERO / YAPE_NOMBRE

# 4. Base de datos + datos de demostración
python manage.py migrate
python manage.py seed_demo

# 5. Arrancar
python manage.py runserver
```

Abre <http://127.0.0.1:8000>. Datos de demo:

| Usuario | Contraseña | Rol |
|---------|-----------|-----|
| `admin` | `admin123` | Administrador (ve `/pagos/panel/` y `/admin/`) |
| `rosa`  | `demo1234` | Arrendadora (publicaciones y pagos de demo) |
| `carlos`| `demo1234` | Arrendatario |

Hay un voucher de demo **pendiente de verificación**: entra como `admin`
y apruébalo en **Panel admin** para ver cómo el inmueble se activa 15 días.

> Cambia las contraseñas antes de exponer la app públicamente.

## Variables de entorno

| Variable | Requerida | Descripción |
|---|---|---|
| `SECRET_KEY` | prod | Clave de Django. `python -c "import secrets; print(secrets.token_urlsafe(50))"` |
| `DEBUG` | no | `True` solo en local. Por defecto: `False` si hay `DATABASE_URL`. |
| `DATABASE_URL` | prod | Postgres de Render/Railway/Neon. Neon: añade `?sslmode=require`. |
| `ALLOWED_HOSTS` | prod | Ej: `.onrender.com` o tu dominio. |
| `CSRF_TRUSTED_ORIGINS` | prod | Ej: `https://alquilalima.onrender.com`. Sin esto el login falla. |
| `YAPE_NUMERO` | sí | Número Yape que recibirá los pagos. |
| `YAPE_NOMBRE` | sí | Nombre que aparece en Yape (como registrado en tu banco). |
| `CRON_TOKEN` | prod | Secreto del endpoint de expiración (ver cron). |
| `DIAS_ACTIVOS` | no | Días de vigencia (default 15). |
| `S3_ENDPOINT_URL` y `S3_*` | no | Cloudflare R2 para fotos/vouchers (ver abajo). |

## Desplegar gratis: Render (web) + Neon (base de datos)

> Render **no acepta un ZIP directamente**: primero sube el código a un
> repositorio de GitHub (o GitLab) y conecta ese repo con Render.
>
> Necesitas dos cuentas gratuitas: **[neon.tech](https://neon.tech)**
> (PostgreSQL permanente, sin tarjeta) y **[render.com](https://render.com)**
> (hosting de la web). Opcionales: cron-job.org (expiración) y
> Cloudflare R2 (fotos persistentes).

1. **Crea la base en Neon**: inicia sesión → **Create project**
   (p. ej. `alquilalima`, región de EE. UU. por defecto) → copia la
   **Connection string** *directa* (la que **no** contiene `-pooler`).
   Debe terminar en `?sslmode=require`.
2. **Sube el proyecto a GitHub** (contenido de esta carpeta).
3. En Render: **New → Blueprint**, selecciona el repo (usa `render.yaml`).
4. Render te pedirá tres valores al aplicar el Blueprint:
   - `DATABASE_URL`: pega la cadena de Neon del paso 1 (no la dejes vacía).
   - `YAPE_NUMERO` / `YAPE_NOMBRE`: tu número Yape real y el nombre tal
     como figura en tu banco.
5. **Apply** y espera 3–5 min. Al arrancar, `entrypoint.sh` ejecuta
   `migrate` y `seed_demo` automáticamente: no necesitas la pestaña
   Shell (que no existe en el plan gratuito). Admin: `admin` / `admin123`.
6. Abre `https://<tu-servicio>.onrender.com/admin/` y **cambia la
   contraseña de admin** en cuanto entren.

Si el nombre `alquilalima` ya está ocupado en Render, edita `name:` en
`render.yaml` (y la línea de `CSRF_TRUSTED_ORIGINS` con el nuevo dominio)
antes de subir el repo.

¿Prefieres el Postgres interno de Render? Crea la base en su dashboard
(plan free: **expira 30 días** después de creada, +14 de gracia antes
del borrado) y pega su *Internal Connection String* como `DATABASE_URL`
en el paso 4; todo lo demás es igual. Neon es la opción recomendada para
que la base no caduque nunca.

Importante en el plan gratuito:
- **Neon**: gratis permanente (0,5 GB de almacenamiento, de sobra: las
  fotos no ocupan base de datos). Su compute se pausa tras ~5 min sin
  tráfico y despierta en 1–2 s; Django ya reconecta solo gracias a los
  health checks de `settings.py`.
- **Render**: duerme tras ~15 min sin visitas (el primer clic tarda
  ~50 s en despertarlo) y el disco es efímero: sin Cloudflare R2
  (siguiente sección), las **imágenes** subidas se pierden con cada
  despliegue (los *datos* están a salvo en Neon). Para no cargar la
  demo, define `SEED_DEMO=False` en Environment.
- El plan free de Render no tiene pestaña Shell ni SSH: por eso las
  migraciones y los datos demo corren en `entrypoint.sh` al arrancar.

### Tarea de expiración (gratis con cron-job.org)

1. En Render define `CRON_TOKEN` (Generate).
2. Crea una cuenta en [cron-job.org](https://cron-job.org) y añade un job:
   - URL: `https://<tu-app>.onrender.com/cron/expirar/?token=TU_TOKEN`
   - Cada 6 horas (o diario).
3. Alternativas: `python manage.py expirar_publicaciones` desde la Shell
   de Render, o el Cron Job de Render (de pago, ~US$1/mes).

## Desplegar en Railway

1. Sube el repo a GitHub y en [Railway](https://railway.app) **New Project →
   Deploy from GitHub repo** (detecta el `Dockerfile`).
2. Añade **PostgreSQL** al proyecto (botón derecha) — Railway inyecta
   `DATABASE_URL` automáticamente.
3. En **Variables** del servicio web define: `SECRET_KEY`, `YAPE_NUMERO`,
   `YAPE_NOMBRE`, `CRON_TOKEN`, `ALLOWED_HOSTS=.railway.app` (o tu dominio)
   y `CSRF_TRUSTED_ORIGINS=https://<tu-app>.up.railway.app`.
4. `entrypoint.sh` ejecuta `migrate` en cada arranque; crea tu
   superusuario desde la pestaña **Command**:
   `python manage.py createsuperuser`.

Nota: el plan de prueba de Railway es de pago al superar el uso inicial;
Render + Neon es la combinación 100% gratuita recomendada.

## Multimedia: Cloudflare R2 (opcional pero recomendado)

Los planes gratuitos borran el disco en cada despliegue. R2 tiene
10 GB gratis, suficiente para miles de fotos:

1. En Cloudflare → **R2 → Create bucket** (ej: `alquilalima`).
2. Crea un **API Token** con permisos de lectura/escritura sobre el bucket.
3. En tu plataforma define:
   - `S3_ENDPOINT_URL=https://<ID_CUENTA>.r2.cloudflarestorage.com`
   - `S3_ACCESS_KEY_ID=...`, `S3_SECRET_ACCESS_KEY=...`
   - `S3_BUCKET_NAME=alquilalima`
   - `S3_CUSTOM_DOMAIN=https://pub-<id>.r2.dev` (habilita el acceso público
     del bucket en *Settings → Public access*).
4. Redespliega; las subidas nuevas irán a R2 automáticamente.

## Verificar que todo funciona (checklist post-despliegue)

1. `/salud/` responde `{"estado": "ok"}`.
2. Registro de usuario nuevo → llega al home logueado.
3. Crear inmueble (clic en el mapa fija la ubicación) → aparece en
   *Mis publicaciones* como borrador.
4. *Publicar → S/ X* → página Yape con referencia `PUB-XXXXXX`.
5. Como admin, `/pagos/panel/` → aprobar → el inmueble pasa a activa.
6. `/inmuebles/` muestra el mapa con marcadores de precio y clusters;
   al hacer zoom ≥ 15 se separan en pines individuales.
7. `https://<app>/cron/expirar/?token=...` devuelve `{"expiradas": N}`.

## Límites del MVP y siguientes pasos

- Pagos manuales por Yape (verificación humana < 24 h). Automatización
  futura: QR EMV interoperable o pasarela con webhook (Yape no tiene API
  pública documentada).
- Clustering en el cliente: suficiente hasta ~5 000 puntos; después,
  PostGIS + clustering en servidor (Neon lo soporta).
- Notificaciones solo dentro de la app; agregar e-mail (Resend/SendGrid
  tiene capa gratis) es poco código con el modelo actual.
- Sin verificación de identidad más allá del DNI autodeclarado.
- CDN propia para HTMX/Alpine/Leaflet si quieres quitar la dependencia
  de jsdelivr (los archivos están servidos con SRI opcional).

## Estilos: Tailwind CSS

Las plantillas usan clases de **Tailwind CSS v4** con la paleta de la
plataforma definida en `@theme` (azul acero `primary-*` y ámbar
`accent-*`). Detalles:

- `static/css/src/tailwind.css` es la **hoja fuente** (paleta, botones,
  campos de formulario, insignias de estado y los estilos de los
  marcadores/cluster del mapa).
- `static/css/tailwind.css` es el CSS **ya compilado y minificado** que
  se sirve en producción: por eso el despliegue en Render **no necesita
  Node**. WhiteNoise lo comprime como a cualquier estático.
- El preflight de Tailwind se desactiva para las imágenes de Leaflet
  (`@layer base`) para no deformar baldosas ni iconos del mapa.

Solo necesitas recompilar si cambias clases en las plantillas o en la
hoja fuente (requiere Node 18+ una vez, no en el servidor):

```bash
npx @tailwindcss/cli -i static/css/src/tailwind.css \
                     -o static/css/tailwind.css --minify
```

## Comandos útiles

```bash
python manage.py seed_demo                  # datos de demostración
python manage.py expirar_publicaciones      # expirar manualmente
python manage.py createsuperuser            # crear administrador
python manage.py dbshell                    # inspeccionar la base
npx @tailwindcss/cli -i static/css/src/tailwind.css -o static/css/tailwind.css --minify
```
