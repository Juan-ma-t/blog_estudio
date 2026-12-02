# Blog de Estudios

Blog personal con sitio público renderizado en el servidor (**FastAPI + Jinja2**) orientado a SEO y panel privado de administración (**Flutter**).

## Estructura del repositorio

```text
blog/
├── backend/                  # API (/api) + sitio público SSR (FastAPI)
│   ├── app/
│   │   ├── core/             # Configuración, base de datos, seguridad
│   │   ├── modules/          # Módulos independientes (categories, posts, ...)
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

## Cómo levantar el proyecto en local (Fase 1)

1. **Levantar PostgreSQL local (crea `blog_dev` y `blog_test`):**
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
   - Documentación interactiva (Swagger): http://localhost:8000/docs

6. **Ejecutar las pruebas (sobre PostgreSQL `blog_test`):**
   ```powershell
   pytest
   ```
