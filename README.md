# Blog de Estudios

Blog personal con sitio público renderizado en el servidor (**FastAPI + Jinja2**) orientado a SEO y panel privado de administración (**Flutter**).

## Estructura del repositorio

```text
blog/
├── backend/                  # API (/api) + sitio público SSR (FastAPI + Jinja2)
│   ├── app/
│   │   ├── core/             # Configuración, base de datos, utilidades
│   │   ├── modules/          # Módulos independientes (categories, posts, seo, ...)
│   │   ├── web/              # Rutas HTML públicas, Markdown+Pygments+KaTeX, templates, CSS
│   │   └── tests/            # Pruebas automatizadas con pytest
│   ├── alembic/              # Migraciones de base de datos
│   ├── pyproject.toml
│   ├── requirements.txt
│   └── .env.example
├── admin_app/                # Panel de administración Flutter (Fase 4)
├── docker/                   # Scripts de inicialización para Docker
└── docker-compose.yml        # PostgreSQL 16 local para desarrollo y pytest
```

## Requisitos previos

- Python 3.11+
- Docker Desktop (para PostgreSQL local y `pytest`)
- Git

## Cómo levantar el proyecto en local (Fases 1 y 2)

1. **Levantar PostgreSQL local en el puerto `5433` (crea `blog_dev` y `blog_test`):**
   ```powershell
   docker compose up -d
   ```

2. **Crear el archivo `.env` local** (nunca se sube a Git):
   ```powershell
   Copy-Item backend\.env.example backend\.env
   ```
   > Cuando quieras conectar **Supabase**, solo cambia `DATABASE_URL` en `backend\.env`.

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

5. **Iniciar el servidor de desarrollo:**
   ```powershell
   uvicorn app.main:app --reload
   ```
   - Sitio público (inicio): http://localhost:8000/
   - Listado de artículos: http://localhost:8000/blog
   - Sitemap XML: http://localhost:8000/sitemap.xml
   - Robots.txt: http://localhost:8000/robots.txt
   - Feed RSS: http://localhost:8000/rss.xml
   - Documentación interactiva de la API (Swagger UI): http://localhost:8000/docs
   - Estado del backend y base de datos: http://localhost:8000/api/health

6. **Ejecutar las pruebas (sobre PostgreSQL `blog_test`):**
   ```powershell
   pytest
   ```

## Rutas disponibles

### Sitio público y SEO (Fase 2)
- `GET /` — Página de inicio con últimas entradas y categorías
- `GET /blog` — Listado paginado de artículos publicados
- `GET /blog/{slug}` — Artículo individual (Markdown + Pygments + KaTeX condicional, TOC, JSON-LD, comentarios Giscus con carga diferida, 301 si cambia el slug, 404 para borradores)
- `GET /categoria/{slug}` — Artículos publicados por categoría
- `GET /sitemap.xml`, `GET /robots.txt`, `GET /rss.xml`

#### Comentarios con Giscus (opcional)
Para activar los comentarios al final de cada artículo, completa en `backend\.env` las variables generadas en https://giscus.app/es:
- `GISCUS_REPO`, `GISCUS_REPO_ID`, `GISCUS_CATEGORY`, `GISCUS_CATEGORY_ID`
- Opcionales: `GISCUS_MAPPING` (`pathname`), `GISCUS_THEME` (`light`), `GISCUS_LANG` (`es`)

### API JSON (Fase 1)
- `GET /api/health` — Verifica conexión con PostgreSQL
- `GET/POST /api/categories`, `GET/PUT/PATCH/DELETE /api/categories/{id}`, `GET /api/categories/slug/{slug}`
- `GET/POST /api/posts`, `GET/PUT/PATCH/DELETE /api/posts/{id}`, `GET /api/posts/slug/{slug}`
- `POST /api/posts/{id}/publish` y `POST /api/posts/{id}/unpublish`
