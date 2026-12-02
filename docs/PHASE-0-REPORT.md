# Informe de la Fase 0 · Fundaciones

- **Fecha:** 2026-12-02 (actualizado tras la auditoría de cierre)
- **Estado:** implementada y verificada en local; **aprobada técnicamente**; cierre formal pendiente de la primera ejecución de CI
- **Alcance autorizado:** exclusivamente Fase 0. No se ha escrito código de importación,
  detección, edición, generación ni exportación (Fases 1–4).

---

## 1. Qué se ha construido

| Área | Resultado |
|---|---|
| Monorepo | `apps/web`, `apps/api`, `packages/core`, `packages/api-client`, `scripts`, `docs` |
| Núcleo | Límites, retención, errores de dominio, puertos (`FileStore`, `PdfEngine`, `OcrProvider`, `Clock`) y almacén local content-addressed |
| API | FastAPI con `/health/live`, `/health/ready`, `/system/info`, errores RFC 9457, `request_id`, logs redactados |
| Contrato | OpenAPI 3.1 exportado de forma determinista y cliente TypeScript generado |
| Web | React 19 + TypeScript + Tailwind 4; inicio editorial, página de sistema con datos reales, estados de carga y error |
| Seguridad | Originales en solo lectura, claves validadas, sin rutas de usuario, sin egress de documentos, límites publicados |
| Infra | Dockerfiles de API, web y LibreOffice aislado; compose con redes separadas; CI con matriz Python y verificación de contenedores |
| Documentación | `docs/limits.md`, `docs/privacy.md`, índice de ADRs + 5 ADRs detalladas |

### Archivos principales

```
.github/workflows/ci.yml          CI: lint, tipos, tests, cobertura, aislamiento, licencias, OpenAPI, cliente generado, web y contenedores
ARCHITECTURE.md / ROADMAP.md      Decisiones y fases (actualizados con D-01, D-02, D-03, D-06 y retención)
apps/api/                         Dockerfile, pyproject, openapi.json, 14 archivos .py, 2 suites de tests
apps/web/                         Dockerfile, nginx.conf, Vite 8, 3 suites de tests, 7 componentes/páginas
packages/core/                    pyproject, 6 archivos .py, 2 suites de tests, py.typed
packages/api-client/              tipos generados desde OpenAPI
scripts/                          verify_isolation.py, check_licenses.py, export_openapi.py + test del guardián
docs/                             limits.md, privacy.md, adr/, este informe
docker-compose.yml                api, web y office (perfil tools, red interna)
uv.lock / package-lock.json       Resolución reproducible de Python y Node
```

Lista completa: 97 archivos versionables (`git status --porcelain -uall`).
El repositorio Git está inicializado en `main`, **sin commit**: no se ha configurado
una identidad en nombre del usuario. Tampoco hay remoto, así que el CI aún no se ha
ejecutado.

---

## 2. Dependencias incorporadas y por qué

### Backend (runtime)

| Dependencia | Versión | Justificación |
|---|---|---|
| `fastapi` | 0.165.0 | API HTTP y contrato OpenAPI; decisión aprobada |
| `uvicorn` | 0.55.0 | Servidor ASGI |
| `pydantic` | 2.14.4 | Esquemas y validación del contrato |
| `pydantic-settings` | 2.16.3 | Configuración tipada por entorno |
| `structlog` | 26.1.0 | Logs JSON con `request_id` y redacción de datos sensibles |
| `nexora-core` | 0.1.0 | Paquete interno (sin dependencias externas) |

**No instaladas todavía, a propósito:** `python-docx`, `lxml`, `pdfplumber`, `pypdf`,
`pillow`. Pertenecen a las Fases 1 y 4; instalarlas ahora sería una dependencia sin
uso real. La Fase 0 las deja aisladas tras puertos.

### Backend (desarrollo)

`pytest`, `pytest-cov`, `ruff`, `mypy`, `httpx2` (cliente de `TestClient`; Starlette
ya deprecó `httpx`). `uv` se usa como herramienta de resolución y lockfile.

### Frontend

`react`, `react-dom`, `react-router-dom`, `@tanstack/react-query`, `clsx`,
`tailwind-merge`. Desarrollo: `vite`, `typescript`, `tailwindcss` + `@tailwindcss/vite`,
`vitest`, `jsdom`, Testing Library, ESLint y `openapi-typescript`.

Cada una cumple una función concreta en el código actual; no hay dependencias
“por si acaso”.

---

## 3. Verificaciones ejecutadas

| Comprobación | Comando | Resultado |
|---|---|---|
| Formato Python | `uv run ruff format --check .` | Sin cambios |
| Lint Python | `uv run ruff check .` | Sin hallazgos |
| Tipos Python | `uv run mypy` | 25 archivos, sin errores |
| Pruebas Python | `uv run pytest --cov --cov-fail-under=85` | **49 passed**, cobertura **90,70 %** |
| Instalación limpia Node | `npm ci` en copia sin `node_modules` | 269 paquetes, sin errores |
| Frescura del cliente TS | `npm run generate` + comparar SHA-256 | Sin cambios (`E0BB5124…`) |
| Aislamiento del núcleo | `uv run python scripts/verify_isolation.py` | OK: sin FastAPI/BD/red |
| Licencias | `uv run python scripts/check_licenses.py` | 40 distribuciones, ninguna AGPL |
| Determinismo OpenAPI | exportar dos veces y comparar SHA-256 | Idéntico (`28F87999…`) |
| Tipos web | `npm run typecheck` | Sin errores (web + cliente generado) |
| Lint web | `npm run lint:web` | Sin errores |
| Pruebas web | `npm run test:web` | **5 passed** (3 archivos) |
| Build web | `npm run build:web` | OK; 334,87 kB JS (104,96 kB gzip), 19,37 kB CSS |
| API real | `uvicorn` + peticiones HTTP | `/live` 200, `/ready` 200, `/system/info` 200, 404 `application/problem+json` |
| Navegador | Chromium del entorno | Sin errores de consola; datos reales en `/sistema` |
| Docker | `docker compose build` + comprobaciones web | **No ejecutado en local**: Docker no está instalado. El CI ahora comprueba web, proxy, CSP y fallback SPA; pendiente de su primera ejecución |

### Desglose de cobertura

| Módulo | Cobertura |
|---|---|
| `nexora_core.storage.local` | 98 % |
| `nexora_api.core.middleware` | 98 % |
| `nexora_api.main` | 100 % |
| `nexora_api.core.config` | 100 % |
| `nexora_api.core.errors` | 90 % |
| `nexora_api.api.v1.health` | 89 % |

`ports.py` aparece al 0 % porque son declaraciones `Protocol`: se ejecutan al
importar pero no tienen lógica que cubrir.

---

## 4. Desviaciones respecto a la arquitectura

Documentadas aquí por requisito explícito. Ninguna cambia las decisiones aprobadas.

1. **Docker no verificado en local.** No hay Docker instalado. Se han escrito los
   tres Dockerfiles y el compose, y el CI incluye construcción de imágenes,
   arranque de LibreOffice aislado, comprobación de salud de la API y verificación
   de la web (proxy, CSP y fallback SPA). Queda pendiente la primera ejecución real
   en CI o en una máquina con Docker.
2. **Python local 3.15; CI 3.11 y 3.13; contenedor 3.13.** El código declara
   `>=3.11`. La compatibilidad con 3.11 se validará en CI; localmente no hay
   intérprete 3.11 instalado.
3. **Tailwind 4 con tokens en CSS** (`@theme` en `src/styles/index.css`) en lugar
   de `tailwind.config.ts`. Es el mecanismo actual de Tailwind; cumple el objetivo
   de tokens centralizados sin archivo de configuración redundante.
4. **ADRs:** se han detallado 5 decisiones estructurales; las otras 9 figuran en
   `docs/adr/README.md` con estado y remisión a `ARCHITECTURE.md`. Se completarán
   como archivos individuales al implementarlas.
5. **Workspaces npm:** se añadió un `package.json` raíz para enlazar
   `apps/web` y `packages/api-client`. No estaba dibujado en el árbol de la
   arquitectura, pero es la forma estándar de compartir el cliente generado.
6. **`httpx2` en lugar de `httpx`** en desarrollo: Starlette emite una advertencia
   de deprecación con `httpx`. `httpx2` es el cliente que `TestClient` usa ahora.
7. **URL de tipo de problema provisional:** `https://nexora.app/errors/…`. El
   dominio definitivo está pendiente; el `code` estable no cambia.
8. **Servicio `office` en perfil `tools`:** la Fase 0 solo comprueba que la imagen
   arranca. La API no lo invoca todavía, tal y como exige el alcance.
9. **Sin base de datos, jobs ni autenticación:** es el diseño de la fase, no una
   omisión. Los modelos y migraciones llegan en la Fase 2.

---

## 5. Decisiones pendientes

| ID | Decisión | Estado |
|---|---|---|
| D-04 | Cifrado en reposo (disco vs. por archivo) | Abierta; la política ya documenta la limitación de sobrescritura en SSD |
| D-05 | Cuentas y organizaciones para la etapa online | Abierta; `owner_id` reservado |
| D-07 | Destino de despliegue | Abierta |
| D-08 | OCR local vs. servicio | Abierta; fuera del MVP |
| D-09 | Confirmar 30 días de gracia tras borrado | **Pendiente de confirmación**; implementado como valor por defecto de la política |
| — | Dominio definitivo para las URLs de error | Pendiente |
| — | Estrategia de fuentes para PDF (licencia y empaquetado) | Se decide en Fase 4 |
| — | Verificación real de Docker y de Python 3.11 | Pendiente de CI |

---

## 6. Estado y siguiente paso

La Fase 0 está **terminada y verificada en local**, incluidas las correcciones de
cierre (lockfile reproducible, cliente generado, TypeScript alineado y licencias
estrictas). Siguen pendientes de la primera ejecución real del CI: Docker, la
comprobación de la web y la compatibilidad con Python 3.11/3.13. No se ha iniciado
ninguna funcionalidad de la Fase 1.

**Recomendación:** configurar el remoto, crear el primer commit y ejecutar el CI
(requiere autorización) para cerrar las verificaciones pendientes y, con la
aprobación explícita, comenzar la Fase 1 por el núcleo DOCX: validación de archivos,
mapa de texto/runs y generación determinista con golden tests.

**No se comenzará la Fase 1 sin aprobación.**
