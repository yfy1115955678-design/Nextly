# Nextly 3.0 — Local-first Product Development Workspace

Nextly is a local-first workspace for managing product development projects, concepts, variants, definition versions, BOMs, project files, and decision records. It is designed to preserve continuity from research inputs through product definition, feasibility work, and review decisions.

The current release focuses on reliable local project and product-definition workflows. Research datasets, Evidence / Finding, sample-validation workspaces, and a real AI assistant are future capabilities and are not presented as working features until implemented.

## Business model

```text
Project
└── Concept
    └── Variant
        └── Version
            ├── Product Definition
            ├── Personas / Requirements
            ├── Development Issues
            ├── Experience Flows
            ├── BOM / Supplier Quotes
            ├── Quality Standards / Risks
            └── Product Assets
```

The database schema is independent from sample business content. Removing an old demo project does not require dropping tables, recreating the database, or rerunning migrations from scratch.

## Current capabilities

- Local project create, read, update, pause, and archive
- Concept / Variant / Version management
- Version-bound product-definition sections
- Personas, requirements, development issues, and experience flows
- BOM, supplier quotes, quality standards, and risks
- Local project-file upload and product-asset links
- SQLite persistence
- Project-file management, backup, and restore
- Product-definition spreadsheet export

## Architecture

- Frontend: React 18, TypeScript, React Router, Vite
- Local API: FastAPI
- ORM / migrations: SQLAlchemy 2.0 and Alembic
- Database: SQLite
- Files: local filesystem
- Vite proxies `/api` requests to `127.0.0.1:8000`

## Run on Windows

Use Python 3.11+ and a current Node.js LTS release.

Install dependencies from the repository root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e "./backend[dev]"
npm --prefix webapp/frontend install
```

Apply database migrations:

```powershell
npm run db:upgrade
```

This applies Alembic migrations only; it does not seed a sample project.

Start the backend in terminal A:

```powershell
npm run dev:backend
```

Start the frontend in terminal B:

```powershell
npm run dev
```

Open http://127.0.0.1:5173/projects.

- API health: http://127.0.0.1:8000/api/health
- API docs: http://127.0.0.1:8000/docs

## Inspect and clean legacy demo data

Nextly 3.0 no longer includes the AquaPure demo workflow. On startup, the frontend removes the legacy `nextly-demo-project-state-v1` localStorage key.

The current repository has no SQLite seed script that inserts an AquaPure project. If you manually created a project with that exact name in your local database, stop the local API before running maintenance commands.

Inspect all local projects and AquaPure-related app-setting keys (read-only):

```powershell
npm run db:inspect-data
```

Preview the exact AquaPure S1 project and its dependent records (read-only):

```powershell
npm run db:clean-aquapure
```

After checking the preview, apply the cleanup:

```powershell
npm run db:clean-aquapure -- --apply --confirm-project-name "AquaPure S1"
```

A safety backup of the SQLite database and local files is created before deletion. The command targets only a project whose name exactly matches AquaPure S1. Other projects are preserved. Files referenced by another project are retained and detached from the deleted project. If no exact match exists, no data is deleted.

Do not manually delete the whole SQLite database or the storage/backups directories. Tables, migrations, indexes, constraints, and generic application capabilities must remain intact.

## Data location

The default data directory is provided by `platformdirs`. On Windows it is normally under the current user's local application-data directory in `Formyself/Nextly`. Set `NEXTLY_DATA_DIR` to use a custom location.

- `database/nextly.sqlite`: application data
- `storage/`: project files
- `backups/`: backups and staged restores

## Validation

```powershell
npm run test:backend
npm run build
```

Passing backend tests and a frontend production build do not replace browser-based Windows acceptance. Navigation, form persistence, version switching, file operations, and backup/restore still require local verification.
