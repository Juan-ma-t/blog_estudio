# Blog de Estudios

Blog personal con sitio público renderizado en el servidor (**FastAPI + Jinja2**) orientado a SEO y panel privado de administración (**Flutter**).

## Estructura del repositorio

```text
blog/
├── backend/                  # API (/api) + sitio público SSR (FastAPI + Jinja2)
│   ├── app/
│   │   ├── core/             # Configuración, base de datos, utilidades
│   │   ├── modules/          # Módulos independientes (auth, categories, posts, media, subscribers, donations, seo)
│   │   ├── web/              # Rutas HTML públicas, Markdown+Pygments+KaTeX, templates, CSS
│   │   └── tests/            # Pruebas automatizadas con pytest
│   ├── alembic/              # Migraciones de base de datos
│   ├── pyproject.toml
│   ├── requirements.txt
│   └── .env.example
├── admin_app/                # Panel de administración Flutter Web y móvil (Fases 4 y 5)
│   └── lib/
│       ├── core/             # Cliente HTTP + JWT, tema Material 3, shell responsive
│       └── features/         # auth, posts (lista + editor Markdown), categories, media, subscribers
├── docker/                   # Scripts de inicialización para Docker
├── docker-compose.yml        # PostgreSQL 16 local para desarrollo y pytest
├── render.yaml               # Blueprint de despliegue en Render (Fase 6)
└── DEPLOY.md                 # Guía completa de despliegue, Supabase, HTTPS y SEO
```

## Requisitos previos

- Python 3.11+
- Docker Desktop (para PostgreSQL local y `pytest`)
- Git

## Cómo levantar el proyecto en local (Fases 1, 2 y 3)

1. **Levantar PostgreSQL local en el puerto `5433` (crea `blog_dev` y `blog_test`):**
   ```powershell
   docker compose up -d
   ```

2. **Crear el archivo `.env` local** (nunca se sube a Git):
   ```powershell
   Copy-Item backend\.env.example backend\.env
   ```
   > Cuando quieras conectar **Supabase**, edita únicamente tu `backend\.env` local:
   > - Base de datos: reemplaza `DATABASE_URL` por tu cadena PostgreSQL de Supabase.
   > - Storage de imágenes: pega `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` (clave secreta del servidor desde *Project Settings → API Keys*) y `SUPABASE_STORAGE_BUCKET` (bucket público, p. ej. `blog-media`).
   > - Si dejas `SUPABASE_URL` vacío en local, las imágenes WebP se guardan automáticamente en `backend\uploads\` (servidas en `/uploads`).

3. **Crear entorno virtual e instalar dependencias:**
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

4. **Ejecutar migraciones (Alembic):**
   ```powershell
   alembic upgrade head
   ```

5. **Crear (o actualizar) el usuario administrador único (el autor):**
   ```powershell
   python -m app.modules.auth.cli --email tu@correo.com
   ```

6. **Iniciar el servidor de desarrollo:**
   ```powershell
   uvicorn app.main:app --reload
   ```
   - Sitio público (inicio): http://localhost:8000/
   - Listado de artículos: http://localhost:8000/blog
   - Sitemap XML: http://localhost:8000/sitemap.xml
   - Robots.txt: http://localhost:8000/robots.txt
   - Feed RSS: http://localhost:8000/rss.xml
   - Documentación interactiva de la API (Swagger UI): http://localhost:8000/docs  
     *(Usa `POST /api/auth/login` para obtener tu `access_token` y pégalo en el botón **Authorize** de Swagger)*
   - Estado del backend y base de datos: http://localhost:8000/api/health

7. **Ejecutar las pruebas (sobre PostgreSQL `blog_test`):**
   ```powershell
   pytest
   ```

## Panel de administración Flutter (Fase 4)

Con el backend activo en `http://localhost:8000` (y tu usuario admin creado con el CLI), levanta el panel en Web en el puerto `8080` (ya autorizado en `CORS_ORIGINS`):

```powershell
cd admin_app
flutter pub get
flutter run -d web-server --web-port 8080
```
- Panel admin local: http://localhost:8080
- Para compilar apuntando a otro backend en producción:
  ```powershell
  flutter build web --dart-define=API_BASE_URL=https://tu-dominio.com
  ```
- Para correr análisis estático y pruebas de Flutter:
  ```powershell
  flutter analyze
  flutter test
  ```

## Rutas disponibles

### Sitio público y SEO (Fases 2 y 5)
- `GET /` — Página de inicio con últimas entradas, categorías, enlace a donaciones y formulario de suscripción
- `GET /blog` — Listado paginado de artículos publicados
- `GET /blog/{slug}` — Artículo individual (Markdown + Pygments + KaTeX condicional, TOC, JSON-LD, comentarios Giscus con carga diferida, formulario de suscripción, 301 si cambia el slug, 404 para borradores)
- `GET /categoria/{slug}` — Artículos publicados por categoría
- `GET /donar` — Página de donaciones (enlaces externos Ko-fi / Buy Me a Coffee desde `.env`)
- `POST /suscribirse` — Guarda correos sin duplicados en `subscribers` (sin envío de correos todavía)
- `GET /sitemap.xml`, `GET /robots.txt`, `GET /rss.xml`

#### Comentarios con Giscus (opcional)
Para activar los comentarios al final de cada artículo, completa en `backend\.env` las variables generadas en https://giscus.app/es:
- `GISCUS_REPO`, `GISCUS_REPO_ID`, `GISCUS_CATEGORY`, `GISCUS_CATEGORY_ID`
- Opcionales: `GISCUS_MAPPING` (`pathname`), `GISCUS_THEME` (`light`), `GISCUS_LANG` (`es`)

### API JSON (Fases 1, 3 y 5 — todas requieren JWT Bearer excepto `/api/auth/login` y `/api/health`)
- `GET /api/health` — Pública; verifica conexión con PostgreSQL
- `POST /api/auth/login` — Pública con rate limiting; devuelve token JWT (`Bearer`)
- `GET /api/auth/me` — Devuelve el usuario administrador autenticado
- `GET/POST /api/categories`, `GET/PUT/PATCH/DELETE /api/categories/{id}`, `GET /api/categories/slug/{slug}`
- `GET/POST /api/posts`, `GET/PUT/PATCH/DELETE /api/posts/{id}`, `GET /api/posts/slug/{slug}`
- `POST /api/posts/{id}/publish` y `POST /api/posts/{id}/unpublish`
- `GET/POST /api/media`, `DELETE /api/media/{id}` — Valida JPG/PNG/WebP, convierte a WebP y sube a Supabase Storage (o `/uploads` en local)
- `GET /api/subscribers` — Lista paginada de suscriptores (solo lectura en el panel Flutter)

## Despliegue a producción (Fase 6)

El repositorio incluye [backend/Dockerfile](backend/Dockerfile), [render.yaml](render.yaml) y la guía paso a paso en [DEPLOY.md](DEPLOY.md) (Supabase + RLS, Render, Flutter Web release, dominio HTTPS, Google Search Console y verificación Lighthouse).
