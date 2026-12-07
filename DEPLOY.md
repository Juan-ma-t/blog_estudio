# Guía de despliegue a producción (Fase 6)

Esta guía cubre todo el flujo para publicar el **Blog de Estudios** (sitio SSR + API en Render, base de datos e imágenes en Supabase, panel admin en Flutter Web, dominio propio con HTTPS y alta en Google Search Console).

---

## 1. Preparar Supabase (Base de datos + Storage)

1. **Base de datos PostgreSQL:**
   - En tu proyecto de Supabase haz clic en **Connect** → elige **Session pooler** (compatible con IPv4).
   - Copia la URI y asegúrate de usar el prefijo **`postgresql+psycopg://`** y **`?sslmode=require`**:
     ```text
     postgresql+psycopg://postgres.<ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres?sslmode=require
     ```
   - *Seguridad incluida:* la migración `0006_enable_rls` activa **Row-Level Security (RLS)** en todas las tablas (`categories`, `posts`, `post_slug_redirects`, `admin_users`, `media`, `subscribers`), bloqueando el acceso no autorizado por la API pública de Supabase mientras FastAPI sigue operando con su conexión directa.
2. **Storage de imágenes:**
   - En **Supabase → Storage**, crea un bucket **público** llamado `blog-media`.
   - En **Project Settings → API Keys**, obtén `SUPABASE_URL` y la clave secreta del servidor (`service_role` / `secret`). **Nunca la expongas en Flutter ni la subas a Git.**

---

## 2. Desplegar el backend (FastAPI + sitio público SSR) en Render

1. Sube este repositorio a GitHub (verificando que `.env` **no** esté en el historial).
2. En [Render](https://render.com) elige **New → Blueprint** y selecciona tu repositorio: Render leerá [render.yaml](render.yaml) y usará [backend/Dockerfile](backend/Dockerfile).
3. Completa las variables marcadas con `sync: false`:
   - `SITE_URL`: tu URL pública final, ej. `https://tu-dominio.com` *(sin `/` al final)*
   - `DATABASE_URL`: tu URI `postgresql+psycopg://...` de Supabase
   - `CORS_ORIGINS`: URL del panel Flutter Web, ej. `https://admin.tu-dominio.com`
   - `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_STORAGE_BUCKET=blog-media`
   - Opcionales: `DONATION_KOFI_URL`, `DONATION_BUYMEACOFFEE_URL`, `GISCUS_*`
4. Al arrancar el contenedor, el `Dockerfile` ejecuta automáticamente `alembic upgrade head` (aplicando todas las migraciones incluida RLS `0006`) y levanta `uvicorn`.
5. Verifica que responda: `https://<tu-servicio>.onrender.com/api/health` → `{"status": "ok", "database": "connected", "environment": "production"}`.

### Crear tu usuario administrador real en producción
Desde tu PC (con `DATABASE_URL` temporalmente apuntando a Supabase en `backend/.env`) o desde la **Shell** de Render, ejecuta una sola vez:
```bash
python -m app.modules.auth.cli --email tu@correo.com
```

---

## 3. Desplegar el panel privado de administración (Flutter Web)

El panel admin es una aplicación estática que se conecta a `/api` con JWT (y ya incluye `<meta name="robots" content="noindex, nofollow">` para no indexarse).

1. Compila el bundle de producción apuntando a tu backend:
   ```powershell
   cd admin_app
   flutter build web --release --dart-define=API_BASE_URL=https://tu-dominio.com
   ```
2. Sube el contenido de `admin_app/build/web/` a un alojamiento estático gratuito con HTTPS automático (**Cloudflare Pages**, **Netlify** o **Render Static Site**), por ejemplo en `https://admin.tu-dominio.com`.
3. Asegúrate de que `CORS_ORIGINS` en Render incluya exactamente `https://admin.tu-dominio.com` (sin barra al final).

---

## 4. Dominio propio con HTTPS

1. En **Render → Settings → Custom Domains**, agrega tu dominio principal (ej. `tu-dominio.com` y `www.tu-dominio.com`).
2. En tu proveedor DNS (Cloudflare, Namecheap, Porkbun, etc.) configura los registros `A` / `CNAME` que indique Render.
3. Render emitirá y renovará automáticamente el certificado TLS/HTTPS (Let's Encrypt).
4. Actualiza `SITE_URL=https://tu-dominio.com` en Render para que `<link rel="canonical">`, Open Graph, JSON-LD, `/sitemap.xml`, `/robots.txt` y `/rss.xml` usen tu dominio definitivo con `https://`.

---

## 5. Registro en Google Search Console y envío del sitemap

1. Entra a [Google Search Console](https://search.google.com/search-console) y añade la propiedad de tipo **Dominio** (`tu-dominio.com`).
2. Verifica la propiedad agregando el registro `TXT` que Google te entrega en tu DNS.
3. En el menú izquierdo entra a **Sitemaps** y envía:
   ```text
   https://tu-dominio.com/sitemap.xml
   ```
4. Verifica también en **Inspección de URLs** que:
   - `https://tu-dominio.com/` y un artículo publicado `/blog/{slug}` son indexables.
   - `https://tu-dominio.com/robots.txt` bloquea `/api/` y `/admin/`.

---

## 6. Checklist final de aceptación del MVP

- [ ] Puedo iniciar sesión en el panel Flutter Web (`admin.tu-dominio.com`), escribir un artículo con imagen WebP y fórmula KaTeX, y publicarlo.
- [ ] El artículo publicado aparece en `/`, en `/blog`, en `/categoria/{slug}`, en `/sitemap.xml` y en `/rss.xml`.
- [ ] Un artículo en estado **borrador** devuelve `404` en `/blog/{slug}` y no aparece en `/sitemap.xml`.
- [ ] Al cambiar el `slug` de un artículo publicado, el slug anterior redirige con `HTTP 301` al nuevo.
- [ ] La página del artículo tiene `<title>`, `<meta name="description">`, `<link rel="canonical">`, Open Graph, Twitter Cards y JSON-LD (`Article` + `BreadcrumbList`) válidos.
- [ ] El formulario de suscripción guarda correos sin duplicados y aparecen en la pestaña **Suscriptores** del panel.
- [ ] Auditoría de **Google Lighthouse** (en Chrome DevTools, modo móvil): **SEO ≥ 90** y **Rendimiento ≥ 85**.
