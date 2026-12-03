# NEXORA Contract

> Nexora para hacer contratos y automatizar ediciones.

Aplicación para crear contratos nuevos a partir de plantillas DOCX, sin alterar
el documento original y sin reescribir cláusulas por su cuenta.

**Estado actual: Fase 0 (Fundaciones) cerrada.** No hay importación, detección de
campos ni editor todavía. Lo que existe es la base técnica verificable: API, núcleo
aislado, almacén inmutable, contrato OpenAPI, límites, retención y frontend. CI en
verde (Python 3.11/3.13, web y contenedores). La **Fase 1A** (núcleo DOCX) está
implementada y verificada; solo queda AC-14, pendiente del corpus real.

- Arquitectura: [`ARCHITECTURE.md`](ARCHITECTURE.md)
- Roadmap: [`ROADMAP.md`](ROADMAP.md)
- Límites: [`docs/limits.md`](docs/limits.md)
- Privacidad y retención: [`docs/privacy.md`](docs/privacy.md)
- Decisiones: [`docs/adr/`](docs/adr/README.md)
- Informe de la Fase 0: [`docs/PHASE-0-REPORT.md`](docs/PHASE-0-REPORT.md)
- Auditoría y cierre: [`docs/PHASE-0-FINAL-AUDIT.md`](docs/PHASE-0-FINAL-AUDIT.md)
- Decisiones: [`docs/DECISIONS.md`](docs/DECISIONS.md)
- Plan de la Fase 1A: [`docs/PHASE-1A-PLAN.md`](docs/PHASE-1A-PLAN.md)
- Informe de la Fase 1A: [`docs/PHASE-1A-REPORT.md`](docs/PHASE-1A-REPORT.md)

## Estructura

```
apps/web/          React + TypeScript + Tailwind (Vite)
apps/api/          FastAPI: HTTP, configuración, salud, contrato OpenAPI
packages/core/     nexora_core: dominio, límites, puertos, almacén inmutable
packages/api-client/  Tipos TypeScript generados desde OpenAPI
scripts/           Aislamiento, licencias, exportación de OpenAPI
docs/              Límites, privacidad, ADRs, informes
storage/           Datos locales (ignorado por git)
```

## Requisitos

- Python 3.11+
- Node.js 22+
- (Opcional) LibreOffice y Docker para la verificación de conversión

> En esta máquina Windows, `python` sin argumentos abre la Microsoft Store.
> Usa la ruta real del intérprete o el launcher `py`. Los ejemplos usan `python`
> asumiendo un entorno virtual activado.

## Puesta en marcha

Con `uv` (recomendado, usa `uv.lock`):

```powershell
uv sync --locked --all-extras --all-packages
uv run uvicorn nexora_api.main:app --reload --host 127.0.0.1 --port 8000
```

Con `pip` (equivalente, sin lockfile):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -e packages/core -e "apps/api[dev]"

npm install
python scripts/export_openapi.py
npm run generate --workspace packages/api-client
```

Terminal 1 — API:

```powershell
uvicorn nexora_api.main:app --reload --host 127.0.0.1 --port 8000
```

Terminal 2 — web:

```powershell
npm run dev:web
```

- Web: http://127.0.0.1:5173
- API docs: http://127.0.0.1:8000/api/docs
- Estado: http://127.0.0.1:5173/sistema

## Verificación

```powershell
pytest
ruff check .
mypy
python scripts/verify_isolation.py
python scripts/check_licenses.py

npm run typecheck
npm run lint:web
npm run test:web
npm run build:web
```

El contrato OpenAPI se regenera con `python scripts/export_openapi.py`. Si cambia,
hay que regenerar el cliente (`npm run generate --workspace packages/api-client`)
y revisar el diff.

## Docker

```powershell
docker compose build
docker compose up
docker compose --profile tools run --rm office --version
```

La Fase 0 no invoca LibreOffice desde la API; solo se comprueba que la imagen
aislada arranca.

## Principios que no se negocian

1. El original nunca se modifica: se guarda por SHA-256 y en solo lectura.
2. Nada se aplica automáticamente: los campos son propuestas que el usuario confirma.
3. Los límites y las limitaciones se comunican antes de procesar, no después.
4. Ningún documento sale del equipo sin autorización explícita.
