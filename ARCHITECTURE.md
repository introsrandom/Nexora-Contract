# NEXORA Contract — Arquitectura Técnica

> **Estado:** Propuesta para aprobación · **Versión:** 0.1 · **Fecha:** 2026-12-02
> **Alcance de este documento:** decisiones de arquitectura, estructura, flujos, riesgos y plan de pruebas.
> **No contiene implementación.** Ninguna dependencia ha sido instalada.

---

## 1. Resumen ejecutivo

NEXORA Contract es una aplicación que convierte plantillas de contrato (DOCX/PDF) en documentos nuevos personalizados, **sin alterar nunca el original** y **sin reescribir cláusulas por su cuenta**.

La decisión estructural que gobierna todo el diseño es esta:

> **El documento original es inmutable. El sistema detects → propone → el usuario confirma → el sistema aplica cambios quirúrgicos sobre una copia.**

Arquitectura propuesta: **monolito modular** con un **núcleo de procesamiento en Python totalmente independiente de la web** (`nexora_core`), una **API FastAPI** fina que lo orquesta, y un **frontend React/TypeScript** que consume un contrato OpenAPI generado.

```
┌──────────────────────────────┐
│  React + TS + Tailwind       │  apps/web
│  (Vite, TanStack Query)      │
└──────────────┬───────────────┘
               │ REST/JSON + OpenAPI (tipado, versionado)
┌──────────────▼───────────────┐
│  FastAPI                     │  apps/api
│  auth · casos de uso · jobs  │
│  SQLAlchemy + Alembic        │
└──────────────┬───────────────┘
               │ importa (una sola dirección)
┌──────────────▼───────────────┐
│  nexora_core (Python puro)   │  packages/core
│  docx · pdf · detección ·    │  ← reutilizable por la
│  generación · validación     │    futura app de escritorio
└──────────────┬───────────────┘
               │
┌──────────────▼───────────────┐
│  Almacenamiento inmutable    │  storage/ (originales,
│  + SQLite (→ PostgreSQL)     │   derivados, salidas)
└──────────────────────────────┘
```

Tres principios no negociables:

1. **Nunca sobrescribir.** Cada plantilla se guarda con hash SHA-256 y solo se lee. Toda salida es un archivo nuevo.
2. **Nunca inventar.** La detección produce *candidatos con confianza*, jamás campos aplicados. Todo cambio requiere confirmación explícita y es revisable.
3. **Fallo visible, no silencioso.** Si el formato no puede conservarse (cuadros de texto, SmartArt, firmas, fuentes ausentes), se detecta, se registra y se comunica antes de generar.

**Veredicto sobre el stack propuesto:** es adecuado. Se mantiene React + TypeScript + Tailwind + FastAPI + python-docx + SQLite. Se añaden tres piezas inevitables: **lxml** (edición OOXML real), **LibreOffice headless** (render y export PDF) y una **cola de trabajos en base de datos** (los documentos tardan segundos, no milisegundos). **PyMuPDF queda descartado por su licencia AGPL**; la extracción PDF usa alternativas BSD (`pdfplumber` + `pypdf`) — ver §6 y §19.

**Decisiones aprobadas el 2026-12-02:** MVP local sin cuentas (D-01), sin PyMuPDF (D-02), DOCX como único formato editable y PDF como importación/exportación limitada (D-03), español inicial (D-06) y política de retención/eliminación segura incorporada (§15.4). Ver §2.4. El 2026-12-03 se aprobaron D-10 y D-15 a D-20 (§2.5).

---

## 2. Alcance

### 2.1 Dentro de alcance

| # | Capacidad |
|---|---|
| F-01 | Importar plantillas DOCX y PDF con validación y límites |
| F-02 | Detectar campos variables (nombres, fechas, importes, direcciones, identificadores) |
| F-03 | Detectar cláusulas y permitir editarlas o desactivarlas con autorización explícita |
| F-04 | Formulario autogenerado a partir de los campos confirmados |
| F-05 | Generar documento nuevo conservando formato, tablas, encabezados, pies y numeración |
| F-06 | Vista previa fiel antes de generar/exportar |
| F-07 | Exportar a DOCX y PDF |
| F-08 | Historial de documentos recientes con versiones y descargas |
| F-09 | Informar limitaciones de procesamiento de forma comprensible |

### 2.2 Fuera de alcance (explícito)

- Firma electrónica, notarización, certificación legal, sellado de tiempo.
- Asesoría jurídica o generación automática de cláusulas nuevas.
- Colaboración multiusuario en tiempo real (se deja preparada, no se implementa).
- OCR de PDF escaneados (fase posterior, con interfaz preparada).
- Aplicación de escritorio (solo se garantiza que el núcleo sea reutilizable).
- Envío de documentos a servicios externos de IA/OCR sin autorización explícita.

### 2.3 Supuestos

- Los contratos están redactados mayoritariamente en **español (España/LatAm)**; el motor de reglas se diseña multiidioma pero se calibra en español.
- El usuario es público general: la interfaz debe explicar sin jerga qué se ha detectado y qué no.
- Despliegue inicial en un único servidor (Docker), con opción de separar worker.
- Un documento típico: 2–40 páginas, < 15 MB.

### 2.4 Decisiones aprobadas (2026-12-02)

| ID | Decisión cerrada | Consecuencia |
|---|---|---|
| D-01 | **Sin cuentas ni autenticación en el MVP.** Prioridad al funcionamiento local | Un único espacio de trabajo local; `owner_id` se mantiene en el modelo para migrar a cuentas sin rediseño. Sin login, sin recuperación de contraseña, sin multiusuario |
| D-02 | **PyMuPDF descartado.** Alternativas BSD | `pdfplumber` (extracción con coordenadas) + `pypdf` (lectura/mezcla de páginas). Todo el acceso PDF detrás de `ports.PdfEngine` para sustituir el motor sin tocar el dominio |
| D-03 | **DOCX es el único formato editable.** PDF = importación limitada + exportación | No se promete conversión PDF→DOCX perfecta. La importación PDF produce un DOCX *normalizado* que exige revisión visual y se marca como tal. El PDF nunca se edita in-place |
| D-06 | **Español inicial** | Textos de UI externalizados (`i18n` con locale `es`), sin traducciones adicionales todavía |
| — | **Política de retención, eliminación segura y privacidad** | Ver §15.4: retención por tipo, borrado en dos pasos, purga física verificable, minimización y prohibición de egress |

### 2.5 Decisiones aprobadas para la Fase 1 (2026-12-03)

Aprobadas expresamente para cerrar la documentación de la Fase 0 y preparar la Fase 1A.
El detalle —contexto, reglas de resolución y consecuencias— está en `docs/DECISIONS.md` §2.

| ID | Decisión | Consecuencia en la arquitectura |
|---|---|---|
| D-10 | **Ancla híbrida**: `char_span` + `xpath` + `quote` + `paragraph_hash` | §10.2 y §13.2 localizan por carácter; el reanclaje exige coincidencia y, si es ambiguo, confirmación |
| D-15 | **PDF diferido a la Fase 1B** | La Fase 1A no invoca LibreOffice ni convierte; §11 sigue vigente pero se implementa después |
| D-16 | **Corpus real aportado más adelante** | AC-14 queda pendiente; H1 condicionado; no se declara precisión real sin corpus |
| D-17 | **Rechazar cambios registrados** | §10.3: `w:ins`/`w:del` y control de cambios activo ⇒ rechazo, nunca aceptación automática |
| D-18 | **Rechazar documentos protegidos** | §10.3: `w:documentProtection` o contraseña ⇒ rechazo; no se desprotege |
| D-19 | **Preservar `docProps`** | §10.1 y §10.4: no se limpian autor, empresa ni propiedades; no se escriben fechas nuevas |
| D-20 | **Segmentación de cláusulas en 1A** | §12.4 se implementa en la Fase 1A, con límites redefinibles |

---

## 3. Requisitos y trazabilidad

### 3.1 Requisitos no funcionales (los que condicionan la arquitectura)

| ID | Requisito | Decisión arquitectónica asociada |
|---|---|---|
| NF-01 | Privacidad: nada sale del servidor sin permiso | Sin telemetría con contenido; sin APIs externas en el camino crítico; egress bloqueado en el worker (§15) |
| NF-02 | El original nunca se modifica | Almacén *content-addressed* de solo lectura + verificación de hash antes de generar (§13) |
| NF-03 | Fidelidad de formato | Edición quirúrgica OOXML, no reconstrucción del documento (§10) |
| NF-04 | Límites de archivo | Validación en 3 capas: proxy, API, parser (§16) |
| NF-05 | Sin contenido activo | Rechazo de `.docm`/macros, neutralización de relaciones externas (§15) |
| NF-06 | Reutilización en escritorio | `nexora_core` sin dependencias de FastAPI/SQLAlchemy ni de red (§7) |
| NF-07 | Portabilidad de BD | Reglas SQLite→PostgreSQL estrictas (§8.3) |
| NF-08 | Trazabilidad de cambios | `audit_events` + diff de cambios por documento (§13.4) |
| NF-09 | Latencia percibida | Jobs asíncronos + progreso + caché de vistas previas (§9.4, §14) |
| NF-10 | Accesibilidad y móvil | WCAG 2.2 AA, diseño responsive desde el inicio (§17) |

### 3.2 Reglas de negocio invariantes

- **RN-01** Ningún campo detectado se aplica sin confirmación del usuario.
- **RN-02** Ninguna cláusula se modifica sin acción explícita del usuario.
- **RN-03** Un documento generado siempre es un archivo nuevo, con nombre nuevo y hash propio.
- **RN-04** Si la plantilla cambia (hash distinto), los documentos derivados no se regeneran en silencio: se marcan como *obsoletos*.
- **RN-05** Toda limitación detectada se muestra **antes** de exportar, no después.
- **RN-06** El sistema nunca completa datos que no pueda justificar con una fuente visible en el documento.

---

## 4. Decisiones de arquitectura (ADR resumidas)

| ID | Decisión | Alternativa descartada | Motivo |
|---|---|---|---|
| ADR-01 | **Monolito modular** con fronteras de paquete | Microservicios | Un solo equipo, dominio cohesionado; los microservicios añaden latencia y operación sin beneficio |
| ADR-02 | **`nexora_core` como paquete Python independiente** | Lógica dentro de los routers | Permite reutilizarlo en la app de escritorio (Tauri/PyInstaller) sin reescribir |
| ADR-03 | **Edición quirúrgica OOXML** (python-docx + lxml) | Regenerar el documento desde cero / `docxtpl` | `docxtpl`/Jinja rompe formato al sustituir runs; regenerar pierde todo lo que no se modele |
| ADR-04 | **DOCX es la fuente editable; PDF es destino de render** | Editar PDF in-place | El PDF no tiene flujo de texto editable: crecer una cláusula es imposible sin rehacer el layout |
| ADR-05 | **Importar PDF mediante normalización a DOCX** (LibreOffice), con aviso y revisión obligatoria | Overlay de texto sobre el PDF | El overlay solo funciona con sustituciones de igual longitud; un contrato no lo cumple |
| ADR-06 | **Jobs persistidos en BD + worker** | `BackgroundTasks` en memoria / Celery | Sobrevive reinicios, permite progreso y reintentos; Celery es sobredimensionado para el MVP |
| ADR-07 | **SQLite con reglas de compatibilidad PostgreSQL** | SQLite “y ya veremos” | Evita una migración traumática; ver §8.3 |
| ADR-08 | **Cliente TypeScript generado del OpenAPI** | Cliente escrito a mano | Elimina drift entre frontend y backend |
| ADR-09 | **Sin IA externa en el camino crítico** | LLM API para detección | Privacidad (NF-01) y coste; la detección por reglas es auditable y offline |
| ADR-10 | **LibreOffice headless para DOCX→PDF y PDF→DOCX** | Solo PyMuPDF / solo cliente | Es el único motor libre con fidelidad razonable y conversión bidireccional |
| ADR-11 | **Descartar PyMuPDF (AGPL) y usar motores BSD** | PyMuPDF | Producto comercial propietario: AGPL obligaría a liberar el código o pagar licencia. `pdfplumber` + `pypdf` cubren extracción y composición |
| ADR-12 | **Almacén content-addressed inmutable** | Guardar por nombre de usuario | Integridad, deduplicación y defensa contra path traversal |
| ADR-13 | **MVP local sin autenticación** | Cuentas desde el día 1 | Reduce superficie de ataque y tiempo hasta el primer flujo completo. `owner_id` reservado para la etapa online |
| ADR-14 | **Retención y borrado explícitos por diseño** | “Los archivos se quedan” | Privacidad verificable: TTL por tipo, borrado lógico + purga física con recibo (§15.4) |

---

## 5. Vista de arquitectura

### 5.1 Capas y dependencias

```
┌─────────────────────────────────────────────────────────┐
│ apps/web        Presentación (React)                    │
│  pages → features → components/ui → lib/api             │
└──────────────────────────┬──────────────────────────────┘
                           │ HTTP/JSON (OpenAPI)
┌──────────────────────────▼──────────────────────────────┐
│ apps/api        Adaptador HTTP                          │
│  api/v1 (routers) → services (casos de uso)             │
│                   → repositories → db                   │
│  workers (jobs) ─────────────────────────┐              │
└──────────────────────────┬───────────────┼──────────────┘
                           │               │
┌──────────────────────────▼───────────────▼──────────────┐
│ packages/core   Dominio + procesamiento                 │
│  validation · docx · pdf · detection · generation       │
│  (sin FastAPI, sin SQLAlchemy, sin red, sin BD)         │
└──────────────────────────┬──────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────┐
│ Infraestructura: filesystem, LibreOffice, SQLite/PG     │
└─────────────────────────────────────────────────────────┘
```

**Regla de dependencia (verificable en CI):** `core` no importa `api` ni `web`. `api` no contiene lógica de parsing. `web` no conoce rutas de disco ni detalles de OOXML.

### 5.2 Módulos funcionales y su ubicación

| Módulo | Backend (core/api) | Frontend |
|---|---|---|
| M1 Gestión e importación de plantillas | `core/validation`, `api/services/templates` | `features/templates`, `features/import` |
| M2 Análisis y detección de campos | `core/detection` | `features/analysis` (revisión de candidatos) |
| M3 Editor de campos y cláusulas | `api/services/documents` | `features/editor` |
| M4 Motor de generación | `core/generation` | — (solo dispara y muestra resultado) |
| M5 Vista previa | `core/render` + `api/services/preview` | `features/preview` |
| M6 Exportación DOCX/PDF | `core/generation`, `core/render` | `features/export` |
| M7 Documentos recientes | `api/services/documents`, `repositories` | `features/documents`, `features/dashboard` |

Cada módulo expone una **interfaz pública mínima** (una clase de servicio o un conjunto de funciones) y comunica mediante modelos de dominio tipados. No hay imports cruzados entre submódulos internos.

### 5.3 Por qué monolito modular y no otra cosa

- **Escala real:** decenas a miles de documentos/día; el cuello de botella es CPU de conversión, no la red.
- **Frontera correcta:** el núcleo es el activo reutilizable (escritorio). La web es un adaptador.
- **Coste de operación:** un contenedor de API + uno de worker + uno de LibreOffice. Nada más.
- **Ruta de escape:** si el worker se satura, se separa en su propio servicio consumiendo la misma tabla `jobs` (ADR-06 lo permite sin rediseño).

---

## 6. Evaluación del stack propuesto

| Pieza | Veredicto | Observaciones |
|---|---|---|
| React + TypeScript | ✅ Mantener | Vite como bundler. TypeScript `strict`. |
| Tailwind CSS | ✅ Mantener | Con design tokens propios (§17) para no producir una UI genérica. |
| Python + FastAPI | ✅ Mantener | Pydantic v2; OpenAPI 3.1 nativo como contrato. |
| python-docx | ⚠️ Mantener, insuficiente sola | Buena lectura/estructura; **no cubre** content controls, campos, headers/footers complejos ni edición fina de runs → se combina con **lxml** sobre OOXML. |
| PyMuPDF | ❌ Descartado | Licencia **AGPL-3.0**, incompatible con SaaS propietario. Se sustituye por `pdfplumber` (extracción) y `pypdf` (páginas/mezcla) — ambos BSD. |
| pdfplumber + pypdf | ✅ Adoptar | Extracción con coordenadas y manipulación de páginas con licencia permisiva. Motor aislado tras `PdfEngine`. |
| OCR | ⏸️ Fuera del MVP | Interfaz `OcrProvider` definida desde el inicio, implementación vacía. |
| SQLite | ✅ Mantener | Con las reglas de §8.3. |
| PostgreSQL-ready | ✅ Diseño, no implementación | SQLAlchemy 2 + Alembic; sin SQL específico. |
| **LibreOffice headless** | ➕ Añadir | Necesario para DOCX→PDF, PDF→DOCX y render de vista previa. Se ejecuta aislado. |
| **lxml** | ➕ Añadir | Parsing/edición OOXML con `resolve_entities=False`, `no_network=True`. |
| **Cola de jobs en BD** | ➕ Añadir | Sin Redis/Celery en el MVP. |

### 6.1 Dependencias previstas (sin instalar)

**Frontend** (`apps/web`): `react`, `react-dom`, `typescript`, `vite`, `@vitejs/plugin-react`, `tailwindcss`, `@tanstack/react-query`, `react-router`, `react-hook-form`, `zod`, `pdfjs-dist`, `@radix-ui/*` (primitivas accesibles), `lucide-react`, `clsx`, `tailwind-merge`, `sonner` (toasts).
**Testing:** `vitest`, `@testing-library/react`, `@testing-library/user-event`, `msw`, `@playwright/test`, `axe-core`.

**Backend** (`apps/api`, `packages/core`): `fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`, `sqlalchemy`, `alembic`, `python-multipart`, `python-docx`, `lxml`, `pdfplumber`, `pypdf`, `structlog`, `tenacity`, `pillow`.
**Testing:** `pytest`, `pytest-cov`, `hypothesis` (fuzzing de runs/OOXML), `schemathesis` (contract testing), `ruff`, `mypy`.

**Sistema (contenedor):** LibreOffice (headless, perfil aislado), fuentes tipográficas empaquetadas (ver R-05), `tini`/`dumb-init`.

> Política: versiones fijadas con lockfile (`uv.lock`/`requirements.txt` con hashes, `package-lock.json`). Nada de `latest` en producción.

---

## 7. Estructura de carpetas

```
nexora-contract/
├─ README.md
├─ ARCHITECTURE.md
├─ ROADMAP.md
├─ .editorconfig
├─ .gitignore
├─ .env.example
├─ docker-compose.yml
├─ justfile                        # tareas: dev, test, lint, fmt
├─ docs/
│  ├─ adr/                         # una decisión por archivo (ADR-01…)
│  │  └─ 0001-monolito-modular.md
│  ├─ diagrams/
│  └─ limits.md                    # tabla de límites y mensajes de error
│
├─ apps/
│  ├─ web/
│  │  ├─ public/
│  │  ├─ src/
│  │  │  ├─ app/                   # bootstrap: router, providers, layout
│  │  │  │  ├─ router.tsx
│  │  │  │  ├─ providers.tsx
│  │  │  │  └─ layout/
│  │  │  ├─ pages/                 # una página = una ruta
│  │  │  │  ├─ dashboard.tsx
│  │  │  │  ├─ templates.tsx
│  │  │  │  ├─ template-import.tsx
│  │  │  │  ├─ document-editor.tsx
│  │  │  │  ├─ document-preview.tsx
│  │  │  │  └─ documents.tsx
│  │  │  ├─ features/              # lógica de negocio de UI por dominio
│  │  │  │  ├─ templates/
│  │  │  │  ├─ import/
│  │  │  │  ├─ analysis/
│  │  │  │  ├─ editor/             # campos + cláusulas + validación
│  │  │  │  ├─ preview/
│  │  │  │  ├─ export/
│  │  │  │  └─ documents/
│  │  │  ├─ components/
│  │  │  │  ├─ ui/                 # Button, Dialog, Field… (sin lógica de dominio)
│  │  │  │  └─ patterns/           # EmptyState, ErrorState, JobProgress
│  │  │  ├─ lib/
│  │  │  │  ├─ api/                # cliente generado + wrapper de errores
│  │  │  │  ├─ query/              # queryKeys, hooks de datos
│  │  │  │  └─ format.ts
│  │  │  ├─ hooks/
│  │  │  ├─ styles/
│  │  │  └─ test/
│  │  ├─ e2e/                      # Playwright
│  │  ├─ index.html
│  │  ├─ package.json
│  │  ├─ tsconfig.json
│  │  ├─ vite.config.ts
│  │  └─ tailwind.config.ts
│  │
│  └─ api/
│     ├─ src/nexora_api/
│     │  ├─ main.py                # create_app()
│     │  ├─ core/
│     │  │  ├─ config.py           # pydantic-settings
│     │  │  ├─ logging.py
│     │  │  ├─ errors.py           # catálogo de errores tipados
│     │  │  ├─ security.py         # auth, hash, sesiones
│     │  │  ├─ limits.py           # límites de subida/tiempo
│     │  │  └─ deps.py             # inyección de dependencias
│     │  ├─ api/v1/
│     │  │  ├─ router.py
│     │  │  ├─ templates.py
│     │  │  ├─ analyses.py
│     │  │  ├─ fields.py
│     │  │  ├─ clauses.py
│     │  │  ├─ documents.py
│     │  │  ├─ exports.py
│     │  │  ├─ jobs.py
│     │  │  └─ health.py
│     │  ├─ schemas/               # request/response (Pydantic)
│     │  ├─ services/              # casos de uso (sin SQL directo)
│     │  │  ├─ template_service.py
│     │  │  ├─ analysis_service.py
│     │  │  ├─ document_service.py
│     │  │  ├─ generation_service.py
│     │  │  └─ preview_service.py
│     │  ├─ repositories/          # acceso a datos
│     │  ├─ db/
│     │  │  ├─ base.py
│     │  │  ├─ models/             # SQLAlchemy 2 (typed)
│     │  │  ├─ session.py
│     │  │  └─ migrations/         # Alembic
│     │  ├─ workers/
│     │  │  ├─ runner.py           # bucle de consumo de jobs
│     │  │  └─ handlers/           # analyze, generate, export, preview
│     │  └─ storage/
│     │     └─ files.py            # adaptador de almacén
│     ├─ tests/
│     │  ├─ unit/
│     │  ├─ integration/
│     │  └─ contract/
│     └─ pyproject.toml
│
├─ packages/
│  ├─ core/                        # ⚠️ sin FastAPI/SQLAlchemy/red
│  │  ├─ src/nexora_core/
│  │  │  ├─ models/                # dominio: Template, Field, Clause, Limitation…
│  │  │  ├─ validation/
│  │  │  │  ├─ file_guard.py       # magic bytes, tamaño, cifrado, macros
│  │  │  │  └─ ooxml_guard.py      # zip bomb, relaciones externas, XXE
│  │  │  ├─ docx/
│  │  │  │  ├─ package.py          # abrir/inspeccionar OPC
│  │  │  │  ├─ text_map.py         # runs → mapa de caracteres
│  │  │  │  ├─ structure.py        # párrafos, tablas, secciones, numeración
│  │  │  │  ├─ clauses.py          # segmentación por encabezados/numeración
│  │  │  │  └─ edit.py             # sustitución preservando rPr
│  │  │  ├─ pdf/
│  │  │  │  ├─ extract.py          # bloques + coordenadas
│  │  │  │  ├─ normalize.py        # PDF→DOCX vía LibreOffice
│  │  │  │  └─ overlay.py          # modo restringido (fase posterior)
│  │  │  ├─ detection/
│  │  │  │  ├─ engine.py           # orquestación de detectores
│  │  │  │  ├─ structural.py       # content controls, MERGEFIELD, placeholders
│  │  │  │  ├─ rules.py            # regex ES: fechas, importes, NIF, IBAN…
│  │  │  │  ├─ ner.py              # opcional, local, desactivado por defecto
│  │  │  │  └─ scoring.py          # confianza y deduplicación
│  │  │  ├─ generation/
│  │  │  │  ├─ engine.py           # aplicación atómica de cambios
│  │  │  │  ├─ diff.py             # resumen de cambios para revisión
│  │  │  │  └─ metadata.py         # limpieza de docProps, determinismo
│  │  │  ├─ render/
│  │  │  │  ├─ converter.py        # LibreOffice headless (perfil aislado)
│  │  │  │  └─ raster.py           # PDF → imágenes de preview
│  │  │  └─ ports.py               # interfaces: OcrProvider, FileStore, Clock
│  │  └─ tests/
│  │     ├─ fixtures/              # corpus DOCX/PDF anonimizado
│  │     ├─ golden/                # OOXML esperado
│  │     └─ …
│  │
│  └─ api-client/                  # generado desde OpenAPI (no editar a mano)
│     ├─ src/
│     └─ package.json
│
├─ storage/                        # .gitignore; montado como volumen
│  ├─ originals/                   # por sha256, solo lectura
│  ├─ derived/                     # normalizados, previews
│  ├─ outputs/                     # documentos generados
│  └─ tmp/                         # limpieza periódica
│
├─ scripts/
│  ├─ generate_client.sh
│  ├─ verify_isolation.py          # falla si core importa api/red
│  └─ seed_demo.py
└─ .github/workflows/
   ├─ ci.yml
   └─ e2e.yml
```

### 7.1 Reglas de frontera

| Regla | Verificación |
|---|---|
| `core` no importa `fastapi`, `sqlalchemy`, `requests`, `httpx` | `scripts/verify_isolation.py` en CI |
| `core` no escribe fuera de un `FileStore` inyectado | Revisión + tests con store en memoria |
| `api/services` no ejecuta SQL; usa repositorios | Revisión de PR |
| `web/features/*` no se importan entre sí | ESLint `import/no-restricted-paths` |
| `api-client` es generado; nunca se edita a mano | Cabecera generada + CI que detecta diff |

---

## 8. Modelo de datos

### 8.1 Entidades

```
Template 1──n TemplateVersion 1──n Analysis 1──n Field
                                      │
                                      └──n Clause
TemplateVersion 1──n Document 1──n GeneratedOutput
Document 1──n Job
* ── AuditEvent
```

| Tabla | Campos clave | Notas |
|---|---|---|
| `templates` | `id`, `name`, `description`, `current_version_id`, `created_at`, `archived_at` | Metadatos editables |
| `template_versions` | `id`, `template_id`, `version_no`, `storage_key`, `sha256`, `mime`, `size_bytes`, `source_filename`, `engine_version` | **Inmutable** |
| `analyses` | `id`, `template_version_id`, `status`, `limitations` (JSON), `stats` (JSON), `engine_version`, `created_at` | Reanalizable |
| `fields` | `id`, `analysis_id`, `key`, `label`, `field_type`, `confidence`, `anchor` (JSON), `sample_value`, `value`, `required`, `status`, `origin` | `status`: detected/confirmed/edited/rejected |
| `clauses` | `id`, `analysis_id`, `ordinal`, `heading`, `excerpt`, `anchor` (JSON), `status`, `edited_text`, `is_locked` | `status`: unmodified/modified/disabled |
| `documents` | `id`, `template_version_id`, `title`, `status`, `field_values` (JSON snapshot), `created_at`, `updated_at` | `status`: draft/validated/generated/obsolete |
| `generated_outputs` | `id`, `document_id`, `format`, `storage_key`, `sha256`, `size_bytes`, `engine_version`, `created_at`, `is_current` | Una fila por exportación |
| `jobs` | `id`, `type`, `status`, `progress`, `payload` (JSON), `result` (JSON), `error_code`, `attempts`, `created_at`, `started_at`, `finished_at` | `status`: queued/running/succeeded/failed/cancelled |
| `audit_events` | `id`, `actor_id`, `action`, `entity_type`, `entity_id`, `metadata` (JSON), `created_at` | Append-only |
| `users` | `id`, `email`, `password_hash`, `created_at` | Solo si se aprueba cuentas (§21, D-01) |

### 8.2 Invariantes

- `template_versions` nunca se actualiza ni se borra (solo `templates.archived_at`).
- `generated_outputs` es append-only; `is_current` marca la última por formato.
- `documents.field_values` guarda un **snapshot** de los valores usados: si el campo se renombra después, el documento histórico no cambia.
- Toda entidad mutable lleva `created_at`/`updated_at` en UTC.

### 8.3 Reglas SQLite → PostgreSQL

| Regla | Motivo |
|---|---|
| IDs `TEXT` con ULID (no `INTEGER AUTOINCREMENT`) | Portables y ordenables |
| `JSON` de SQLAlchemy (no `JSON1` ni funciones SQLite) | Compatible con `JSONB` |
| Timestamps generados en Python (UTC), no `DEFAULT CURRENT_TIMESTAMP` | Evita diferencias de zona |
| Sin `ALTER TABLE` manual; solo Alembic | Migraciones reproducibles |
| Sin `LIKE` con dependencia de mayúsculas; usar `lower()` explícito | Comportamiento distinto entre motores |
| Sin transacciones anidadas implícitas (`SAVEPOINT` solo vía SQLAlchemy) | Portabilidad |
| Búsqueda de texto: `LIKE` en MVP; `pg_trgm`/FTS como mejora posterior | No bloquear el MVP |
| SQLite en modo WAL y `busy_timeout` configurado | Concurrencia API+worker |

### 8.4 Almacenamiento de archivos

`storage/originals/{sha256[:2]}/{sha256}.docx` — *content-addressed*, deduplicado, solo lectura (permisos de filesystem, además de la regla de aplicación).
Los nombres de usuario **nunca** se usan como ruta. La descarga siempre pasa por la API (autorización + `Content-Disposition` saneado).

---

## 9. Comunicación frontend ↔ backend

### 9.1 Estilo

- **REST/JSON** versionado en `/api/v1`, contrato **OpenAPI 3.1** generado por FastAPI.
- Cliente TypeScript generado (`openapi-typescript` + `openapi-fetch`, o `orval`) publicado en `packages/api-client`. El frontend nunca escribe URLs a mano.
- **TanStack Query** para caché, reintentos y estados de carga; `queryKeys` centralizadas.
- Subida con `multipart/form-data`; todo lo demás JSON.

### 9.2 Endpoints principales

| Método | Ruta | Propósito |
|---|---|---|
| `POST` | `/templates` | Subir plantilla → `201` + `analysis_job_id` |
| `GET` | `/templates` | Listar/buscar (paginado por cursor) |
| `GET` | `/templates/{id}` | Detalle + versión actual |
| `POST` | `/templates/{id}/versions` | Nueva versión (nunca sobrescribe) |
| `DELETE` | `/templates/{id}` | Archivar (soft delete) |
| `GET` | `/templates/{id}/analysis` | Resultado del análisis (campos, cláusulas, limitaciones) |
| `POST` | `/templates/{id}/analysis` | Reanalizar (nuevo job) |
| `PATCH` | `/fields/{id}` | Confirmar/editar/rechazar un candidato |
| `POST` | `/analyses/{id}/fields` | Añadir campo manual |
| `PATCH` | `/clauses/{id}` | Editar/desactivar cláusula (requiere `confirm: true`) |
| `POST` | `/documents` | Crear borrador desde plantilla + valores |
| `PATCH` | `/documents/{id}` | Actualizar valores (autosave con versión optimista) |
| `POST` | `/documents/{id}/validate` | Validar campos obligatorios y reglas |
| `POST` | `/documents/{id}/generate` | Generar DOCX → `202` + `job_id` |
| `POST` | `/documents/{id}/exports` | Exportar `{format: docx|pdf}` → `202` |
| `GET` | `/documents/{id}/preview` | PDF de vista previa (marcado BORRADOR) |
| `GET` | `/documents` | Historial (recientes, filtros) |
| `GET` | `/documents/{id}/changes` | Diff legible de cambios |
| `GET` | `/outputs/{id}/download` | Descarga autorizada |
| `GET` | `/jobs/{id}` | Estado/progreso |
| `GET` | `/jobs/{id}/events` | SSE opcional de progreso |

### 9.3 Modelo de errores

Formato único (RFC 9457 *Problem Details*):

```json
{
  "type": "https://nexora.app/errors/file-too-large",
  "title": "El archivo supera el límite",
  "status": 413,
  "code": "FILE_TOO_LARGE",
  "detail": "Máximo 25 MB. Tu archivo pesa 41 MB.",
  "limit": { "max_bytes": 26214400, "actual_bytes": 43000000 },
  "request_id": "req_01J..."
}
```

- Códigos estables y documentados (`docs/limits.md`) para que la UI muestre mensajes humanos.
- `request_id` en logs y en la UI para soporte.
- Los errores de procesamiento incluyen `limitations[]` cuando el documento es procesable pero con pérdidas.

### 9.4 Trabajos asíncronos

```
POST /documents/{id}/generate
  → 202 { job_id, status: "queued" }
  → worker reclama job (UPDATE ... WHERE status='queued' LIMIT 1)
  → progreso: 0.1 validando → 0.4 aplicando → 0.8 renderizando → 1.0 listo
  → GET /jobs/{id} → { status: "succeeded", result: { output_id } }
  → GET /outputs/{id}/download
```

- **Reclamo atómico** del job para evitar doble ejecución.
- Reintentos con backoff (máx. 3) solo para errores transitorios (p. ej. LibreOffice ocupado).
- Timeout duro por job (60 s análisis / 120 s render) → `failed` con código claro.
- El frontend hace polling cada 700 ms con backoff; SSE es una mejora opcional.
- *Idempotencia:* `POST /generate` con el mismo `If-Match`/hash de contenido devuelve el output existente en lugar de duplicarlo.

### 9.5 Concurrencia y edición

- `documents` usa `version` entera para *optimistic locking*: `PATCH` con `If-Match`; conflicto → `409` con el estado actual.
- Autosave con *debounce* de 800 ms; el editor nunca pierde texto por un fallo de red (borrador local en `localStorage` como red de seguridad).

---

## 10. Flujo de procesamiento DOCX

### 10.1 Pipeline

```
[1] Subida
     └─ validación de transporte (Content-Length, MIME declarado)
[2] Validación profunda (file_guard + ooxml_guard)
     ├─ extensión ∈ {.docx, .pdf}; rechazo .doc/.docm/.dotm
     ├─ magic bytes (ZIP 50 4B 03 04 / %PDF-)
     ├─ tamaño ≤ 25 MB; ratio de compresión y nº de entradas
     ├─ ¿cifrado? → rechazo con mensaje específico
     ├─ ¿vbaProject.bin, ActiveX, OLE incrustado? → rechazo
     ├─ ¿relaciones externas (TargetMode="External")? → neutralizar/avisar
     └─ XML con resolve_entities=False, no_network=True
[3] Persistencia inmutable
     └─ sha256 → storage/originals/… (solo lectura) + template_version
[4] Análisis (job)
     ├─ estructura: cuerpo, tablas, secciones, headers/footers, numeración
     ├─ mapa de texto: párrafo → runs → índices de carácter
     ├─ detección de candidatos (3 capas, §12)
     ├─ segmentación de cláusulas
     └─ limitaciones detectadas → analyses.limitations
[5] Revisión humana (obligatoria)
     ├─ aceptar/editar/rechazar campos
     ├─ editar/desactivar cláusulas
     └─ asignar valores
[6] Generación (job)
     ├─ verificar sha256 del original (si no coincide → abortar)
     ├─ copiar a tmp (nunca in-place)
     ├─ aplicar sustituciones preservando rPr/pPr
     ├─ preservar docProps íntegros (autor, empresa, propiedades) — D-19
     ├─ no recalcular campos ni fechas: solo se sustituye lo confirmado por el usuario
     ├─ diff de cambios + limitaciones finales
     └─ guardar como nuevo output + hash
[7] Exportación
     ├─ DOCX: entrega directa del output
     └─ PDF: LibreOffice headless (perfil temporal aislado) → PDF
```

### 10.2 El problema central: runs partidos

En OOXML un párrafo es una secuencia de `w:r` (runs). Un texto como `{{NOMBRE}}` puede estar repartido en 4 runs con formato distinto. Sustituir por `str.replace` sobre el texto plano **destruye el formato** o deja restos.

Solución (`docx/text_map.py` + `docx/edit.py`):

1. Construir un **mapa de caracteres**: cada carácter del párrafo apunta a `(run_index, offset_in_run)`.
2. Localizar el rango `[start, end)` del campo en coordenadas de carácter.
3. Partir los runs en los límites del rango (clonando `rPr`) para aislar exactamente el texto objetivo.
4. Sustituir el texto **solo** en los runs interiores; el primero conserva su `rPr`.
5. Eliminar runs vacíos resultantes; no tocar `pPr`, estilos, `numbering.xml`, tablas, headers/footers ni `sectPr`.

Propiedades que se preservan por construcción: estilos de párrafo y carácter, numeración, tablas, bordes, sombreados, saltos, encabezados/pies, secciones y márgenes. **No se reconstruye el documento**: se modifica una copia byte a byte donde hace falta.

### 10.3 Casos especiales y política

| Caso | Política MVP |
|---|---|
| Content controls (`w:sdt`) | Se detectan como campos de alta confianza; se rellena `w:sdtContent` |
| `MERGEFIELD` / campos de formulario | Se detectan; se rellena el resultado (`w:t`) conservando el campo |
| Placeholders (`{{x}}`, `[X]`, `____`) | Detectados por reglas; el usuario confirma |
| Cambios registrados (`w:ins`/`w:del`, movimientos) | Se **rechaza** la plantilla con mensaje claro (“acepta los cambios antes de subirla”) — **D-17** |
| Comentarios (`w:comment`) | Se conservan; se avisa de que el documento final puede contenerlos. No son cambios registrados |
| Cuadros de texto, SmartArt, gráficos, formas | Texto no editable de forma fiable → se listan como limitación; no se tocan |
| Firmas digitales | Se invalidan al modificar → se avisa antes de generar (fuera de alcance legal) |
| Fuentes no instaladas | Se detectan y se avisa; el PDF puede diferir |
| Documento protegido o con contraseña | Se **rechaza** con instrucciones; no se intenta desproteger — **D-18** |
| `.doc` antiguo | Rechazo con instrucciones para convertirlo |

### 10.4 Determinismo

Misma plantilla + mismos valores + misma `engine_version` ⇒ mismo DOCX. Los `rsid` no
se tocan y **`docProps` se conserva tal cual** (D-19): no se vacían autor, empresa ni
propiedades, y no se escriben fechas nuevas, de modo que el resultado no depende del
reloj. Esto permite tests *golden* y deduplicación por hash.

---

## 11. Flujo de procesamiento PDF

### 11.1 Decisión clave

**El PDF no es un formato editable fiable.** Un PDF es una lista de instrucciones de dibujo; no existe “párrafo” ni flujo de texto. Si una cláusula crece dos líneas, el contenido se solapa o se sale de la página. Por eso:

| Modo | Cuándo | Comportamiento |
|---|---|---|
| **A. Normalización (recomendado, MVP)** | PDF con texto seleccionable | Convertir PDF→DOCX con LibreOffice, marcar la plantilla como `imported_from_pdf`, **exigir revisión visual** y avisar de posibles diferencias de layout |
| **B. Formulario PDF (posterior)** | PDF con `AcroForm` | Rellenar widgets sin tocar el layout; válido solo si los valores caben |
| **C. Overlay posicional (posterior)** | PDF plano con campos de longitud fija | Superponer una página de sustitución con `pypdf`; si el valor no cabe, se rechaza el cambio |
| **D. OCR (fase futura)** | PDF escaneado (sin capa de texto) | Detectar que no hay texto → avisar; OCR bajo demanda y consentimiento |

En el MVP, un PDF escaneado **no se procesa**: se informa y se sugiere subir el DOCX original. Esto es honesto y evita prometer fidelidad imposible.

### 11.2 Extracción (para detección y preview)

1. Abrir con `pypdf`; verificar que no está cifrado (rechazo con mensaje en el MVP).
2. Extraer palabras, líneas y cajas con `pdfplumber` (coordenadas y tamaño de fuente).
3. Reconstruir el orden de lectura (bloques ordenados por `y`, luego `x`; heurística para columnas).
4. Pasar el texto reconstruido al mismo motor de detección que DOCX, con `anchor.kind = "pdf_span"` (página + bbox).
5. Guardar una miniatura por página para la UI (render de la página a imagen).

### 11.3 Exportación a PDF (siempre desde DOCX)

```
DOCX generado → LibreOffice headless --convert-to pdf
              → perfil de usuario temporal (aislado, sin macros)
              → timeout 60 s, sin red
              → verificación: ¿el PDF tiene páginas? ¿fuentes embebidas?
```

- Se ejecuta **una conversión por proceso** con perfil limpio para evitar bloqueos y estado compartido.
- Si falla: el DOCX sigue disponible; se devuelve `EXPORT_PDF_FAILED` con el DOCX como alternativa y un mensaje claro.
- Fuentes empaquetadas en la imagen para reducir sustituciones (ver R-05).

---

## 12. Motor de detección de campos

### 12.1 Arquitectura en capas

```
Texto + estructura
      │
      ├─ Capa 1 · Estructural   (confianza 0.95–1.00)
      │    content controls, MERGEFIELD, placeholders explícitos,
      │    tablas etiqueta→valor ("NIF:", "Fecha:", "Importe:")
      │
      ├─ Capa 2 · Reglas/Regex  (confianza 0.70–0.95)
      │    fechas, importes, NIF/NIE/CIF, IBAN, teléfonos,
      │    emails, direcciones, códigos postales, referencias
      │
      ├─ Capa 3 · NER local     (confianza 0.50–0.85, opcional)
      │    personas, organizaciones, lugares (modelo español)
      │
      └─ Fusión + deduplicación + puntuación
            → candidatos ordenados, cada uno con evidencia
```

- **Nunca se aplica nada automáticamente** (RN-01). La UI muestra: texto detectado, tipo propuesto, confianza, ubicación y por qué se propuso.
- Los detectores son **plugins** con una interfaz común (`Detector.detect(ctx) -> list[Candidate]`), activables por configuración y probables por separado.
- El NER está **desactivado por defecto** hasta medir precisión con el corpus; no se descarga ningún modelo en tiempo de ejecución.

### 12.2 Tipos de campo

`text`, `person_name`, `organization`, `date`, `money`, `percentage`, `address`, `postal_code`, `dni_nie`, `cif`, `iban`, `phone`, `email`, `duration`, `reference`, `boolean`, `multiline`.

Cada tipo define: patrón de validación, formato de presentación, si admite valor vacío y cómo se renderiza (p. ej. fecha → `DD de MMMM de AAAA`).

### 12.3 Puntuación y deduplicación

- `confidence = w1·estructural + w2·regla + w3·contexto_etiqueta + w4·NER`.
- Solapamiento de rangos → se conserva el candidato de mayor confianza; el resto se descarta pero se registra en `stats`.
- Un campo repetido (mismo texto y misma etiqueta) se agrupa en **una variable** con múltiples anclas; el usuario rellena una vez.
- Umbral de presentación: se muestran todos, ordenados; los de confianza < 0.5 van en una sección “Revisar” separada, nunca preseleccionados.

### 12.4 Cláusulas

Segmentación por, en orden: estilos de encabezado, patrones de numeración (`CLÁUSULA PRIMERA`, `1.`, `1.1`, `ARTÍCULO`), mayúsculas sostenidas y espaciado. Cada cláusula guarda su rango y un extracto. El usuario puede **redefinir límites manualmente** si la detección falla.

Editar una cláusula es una acción explícita y auditada (`audit_events`), con `confirm: true` en la API. El sistema nunca propone texto nuevo.

---

## 13. Motor de generación

### 13.1 Invariantes

1. El original se abre en **solo lectura** y se verifica su SHA-256.
2. Se trabaja sobre una **copia temporal**; el resultado se escribe en una ruta nueva.
3. Solo se modifican los rangos confirmados; todo lo demás permanece intacto.
4. Si un reemplazo no se puede aplicar con seguridad → el job falla entero (operación atómica): no se entrega un documento a medias.
5. El resultado incluye `engine_version` y el hash de la plantilla de origen.

### 13.2 Aplicación

```
para cada cambio (campo o cláusula) ordenado por posición descendente:
    resolver ancla híbrida (char_span + xpath + quote + hash) — D-10
    si el ancla es ambigua o no se localiza: abortar el cambio y pedir confirmación
    localizar rango en el mapa de caracteres
    dividir runs en los límites
    sustituir texto preservando rPr del primer run
    registrar cambio aplicado (old → new)
verificar: nº de cambios aplicados == nº esperado
serializar el paquete OPC (zip determinista: orden y timestamps fijos)
calcular hash de salida
```

Orden descendente para que las sustituciones no invaliden los índices posteriores.

### 13.3 Regeneración y obsolescencia

- Cada `document` referencia una `template_version` concreta (no “la última”).
- Si se sube una nueva versión de la plantilla, los documentos existentes se marcan `obsolete` (no se regeneran solos).
- Regenerar crea un **nuevo** `generated_output`; nunca reemplaza el anterior (`is_current` cambia, el archivo permanece).

### 13.4 Diff y revisión final

Antes de exportar, la UI muestra:
- Campos modificados (valor anterior → nuevo), agrupados.
- Cláusulas editadas (texto anterior → nuevo) con resaltado a nivel de palabra.
- Limitaciones activas (fuentes, objetos no soportados, firmas invalidadas).
- Advertencia legal: el usuario debe revisar el documento; NEXORA no certifica su validez.

El diff se calcula en el núcleo (`generation/diff.py`) y se expone en `GET /documents/{id}/changes`, de modo que la vista previa y la exportación comparten la misma verdad.

---

## 14. Vista previa

| Nivel | Técnica | Latencia | Uso |
|---|---|---|---|
| 1 | Diff textual de cambios | < 50 ms | Panel lateral siempre visible |
| 2 | Render DOCX→PDF (LibreOffice) → primer página/imágenes | 2–6 s | Vista previa fiel bajo demanda |
| 3 | PDF.js con el PDF completo | 1–3 s tras caché | Navegación por páginas, zoom |

- Caché por `hash(documento + valores + engine_version)`; invalidación automática al cambiar valores.
- *Debounce* de 1.2 s tras la última edición; mientras se renderiza se muestra la última vista con un indicador “actualizando”.
- El PDF de preview lleva marca de agua **BORRADOR** y no es el archivo exportable.
- En móvil, la preview se abre en modo página única con zoom por pellizco.
- Si LibreOffice falla, se degrada a vista HTML estructurada (encabezados, párrafos, tablas) con aviso de que no es fiel.

---

## 15. Seguridad y privacidad

### 15.1 Modelo de amenazas (resumen)

| Amenaza | Vector | Mitigación |
|---|---|---|
| Ejecución de macros | `.docm`, `vbaProject.bin` | Rechazo por extensión y por contenido; nunca se abre con Office |
| Zip bomb | DOCX con ratio extremo | Límite de entradas (10 000), tamaño descomprimido (250 MB), ratio (100:1) |
| Path traversal | nombres de archivo | Almacén content-addressed; nombre original solo como metadato |
| XXE / entidades externas | XML malicioso | `lxml` con `resolve_entities=False`, `no_network=True`, sin DTD |
| SSRF vía relaciones externas | `TargetMode="External"` | Se eliminan/neutralizan y se avisa; worker sin egress |
| Fuga de documentos | logs, telemetría, terceros | Sin contenido en logs; sin servicios externos; egress bloqueado |
| Acceso a archivos ajenos | IDs predecibles | ULID + autorización por recurso en cada endpoint |
| DoS por conversión | DOCX/PDF complejos | Timeout por job, límites de páginas, cola con concurrencia acotada |
| Ficheros temporales residuales | fallo a mitad | `tmp` por job + limpieza al arrancar y programada |
| Descarga no autorizada | URLs de storage | Descarga solo vía API con comprobación de propiedad |

### 15.2 Controles concretos

- **Egress:** el contenedor de worker y el de LibreOffice se ejecutan sin salida a Internet (red `internal` en Docker). Sin excepciones en el MVP.
- **Aislamiento de LibreOffice:** proceso hijo con perfil temporal, `HOME` propio, timeout, sin macros, `--headless --norestore --nolockcheck`.
- **Secretos:** solo variables de entorno; `.env` fuera del repo; rotación documentada.
- **Contraseñas:** no aplica en el MVP (sin cuentas, D-01). El modelo reserva `owner_id` para la etapa online; cuando se active, Argon2id + cookie `HttpOnly`/`Secure`/`SameSite` + CSRF.
- **Cifrado en reposo:** opcional en el MVP (disco cifrado del proveedor); decisión D-04 sigue abierta.
- **Retención:** política explícita en §15.4; no se depende de “ya se borrará algún día”.
- **Logs:** `request_id`, duración, códigos de error, tamaños. **Nunca** texto de campos, nombres de personas ni contenido del documento.
- **Auditoría:** quién hizo qué y cuándo, sin duplicar el contenido del contrato.

### 15.3 Autorización

El MVP es **local y monousuario** (D-01): existe un único espacio de trabajo con `owner_id` fijo (`local`). No hay login, sesiones ni recuperación de contraseña, y por tanto no hay superficie de autenticación que atacar. La API escucha solo en `127.0.0.1` por defecto.

Aun así, **todos los recursos llevan `owner_id`** y todos los accesos lo filtran. Es una inversión pequeña que evita reescribir repositorios cuando se active la etapa online (D-05). En esa etapa, un ID ajeno devolverá `404`, no `403`.

### 15.4 Política de retención, eliminación segura y privacidad

**Principios**

1. **Minimización:** solo se guarda lo necesario para reproducir un documento (original, valores confirmados, salida, metadatos de auditoría). Nada de copias “por si acaso”.
2. **Temporalidad:** todo dato temporal tiene TTL y un proceso que lo purga.
3. **Borrado verificable:** borrar significa que el archivo ya no existe y que la operación queda registrada, no que se oculta en la UI.
4. **Sin egress:** ningún documento, fragmento, miniatura o valor sale del equipo sin autorización explícita. Sin telemetría con contenido.

**Retención por tipo**

| Dato | Ubicación | Retención | Al vencer |
|---|---|---|---|
| Original importado | `storage/originals/` | Hasta que el usuario borra la plantilla; + 30 días de gracia (D-09) | Purga física del blob si ningún registro lo referencia |
| DOCX normalizado desde PDF | `storage/derived/` | Igual que su original | Purga con el original |
| Previews y miniaturas | `storage/derived/previews/` | 7 días desde la última visualización, o al cambiar los valores | Purga programada |
| Documentos generados y exportaciones | `storage/outputs/` | Hasta que el usuario borra el documento; + 30 días de gracia | Purga física del blob |
| Archivos temporales de job | `storage/tmp/{job_id}/` | 24 h o al terminar el job, lo que ocurra antes | Purga al arrancar + cada hora |
| Logs de aplicación | Sistema de logs | 30 días | Rotación y borrado |
| `audit_events` | SQLite/PostgreSQL | 12 meses (sin contenido de documento) | Agregación anonimizada y borrado |
| Backups | Destino de backup | 30 días móviles | Expiración automática |

**Borrado en dos pasos**

```
DELETE /documents/{id}
  → estado `deleted`, `deleted_at` (recuperable 30 días, visible en “Papelera”)
  → purga programada: elimina filas dependientes + blobs sin referencias
  → registra audit_event {action: "purged", entity, at, blobs_removed}
```

- La purga comprueba **referencias compartidas** antes de borrar un blob: el almacén es *content-addressed* y un mismo original puede estar referenciado por varias versiones.
- El borrado de una plantilla **no** borra documentos ya generados (son independientes), pero sí impide regenerarlos; la UI lo advierte antes.
- “Eliminar todo” (botón de privacidad) borra plantillas, documentos, salidas, previews y temporales, y deja constancia sin contenido.

**Eliminación segura en disco**

- En el MVP: sobrescritura del archivo con ceros antes de `unlink` **no** es fiable en SSD con *wear leveling* ni en volúmenes con snapshots. Por eso la garantía real es **cifrado del volumen** (D-04) + destrucción de la clave, no la sobrescritura.
- Se documenta esta limitación en lugar de prometer un borrado criptográficamente irrecuperable que el sistema no puede asegurar.
- Los blobs viven en un volumen dedicado (`storage/`), separado del código, para poder destruirlo de forma atómica si hiciera falta.

**Privacidad por defecto**

- El nombre original del archivo se guarda como metadato, nunca como ruta.
- Las previews se generan localmente; no se envían a terceros.
- Los errores devueltos al usuario no incluyen rutas internas ni contenido del documento.
- Al exportar, se ofrece la opción de limpiar metadatos del DOCX (autor, empresa, última modificación); por defecto **se limpian** los campos de autoría de NEXORA, no los del usuario salvo que lo pida.
- La UI muestra, antes de importar, qué se guarda y durante cuánto tiempo, con enlace a esta política.

---

## 16. Límites y validaciones

| Elemento | Límite MVP | Comportamiento |
|---|---|---|
| Tamaño de subida | 25 MB | `413 FILE_TOO_LARGE` |
| Páginas (PDF) | 150 | Rechazo con mensaje |
| Entradas ZIP | 10 000 | Rechazo (zip bomb) |
| Descomprimido | 250 MB | Rechazo |
| Ratio de compresión | 100:1 | Rechazo |
| Campos por plantilla | 500 | Aviso + bloqueo de añadir |
| Cláusulas por plantilla | 300 | Aviso |
| Longitud de valor | 2 000 caracteres | Validación de formulario |
| Tiempo de análisis | 60 s | Job `failed` con código |
| Tiempo de render/export | 120 s | Job `failed`; DOCX disponible si existe |
| Concurrencia de conversión | 2 procesos | Cola |
| Formatos | `.docx`, `.pdf` | `.doc`, `.docm`, `.dotx`, `.rtf`, `.odt` → mensaje específico |
| PDF cifrado | Rechazo | Mensaje pidiendo versión sin contraseña |

Todos los límites viven en configuración (`core/config`), se documentan en `docs/limits.md` y se reflejan en la UI **antes** de que el usuario suba el archivo.

---

## 17. Interfaz y sistema de diseño

### 17.1 Principios

- **Menos dashboard, más mesa de trabajo.** El dashboard responde a 3 preguntas: ¿qué estaba haciendo?, ¿qué tengo?, ¿qué puedo hacer ahora? Nada de gráficos decorativos.
- **El documento manda.** La preview ocupa el espacio principal en el editor; los campos viven en un panel lateral contextual.
- **Confianza visible.** Cada campo detectado muestra su origen y confianza; lo dudoso se separa.
- **Vocabulario humano.** “Hemos encontrado 12 datos que puedes cambiar”, no “12 entities matched”.

### 17.2 Pantallas

| Pantalla | Contenido esencial |
|---|---|
| Dashboard | Acción primaria “Importar plantilla”; recientes (3–5); plantillas usadas; estado de borradores |
| Biblioteca | Lista/tabla con tipo, versión, última edición, acciones; búsqueda y filtros mínimos |
| Importador | Dropzone + límites visibles + progreso por etapas + resultado del análisis |
| Editor | Preview a la izquierda/centro; panel de campos y cláusulas a la derecha; barra de estado con validación |
| Vista previa | Documento paginado, zoom, marca de agua, botón “Exportar” |
| Historial | Documentos con plantilla de origen, fecha, formato, descarga y estado |

### 17.3 Sistema visual

- Tokens en `styles/tokens.css` (color, tipografía, espaciado, radios, sombras) → Tailwind los consume. Sin colores hardcodeados.
- Tipografía de interfaz con intención editorial (contraste alto, jerarquía clara); el documento se muestra con su propia tipografía.
- Estados de carga con *skeletons* que replican la estructura real (no spinners genéricos).
- Modo claro por defecto; modo oscuro como preferencia, no como obligación.
- Accesibilidad: foco visible, navegación por teclado, contraste AA, `aria-live` en progresos, etiquetas reales en formularios.
- Responsive: editor en dos columnas ≥ 1280 px, panel colapsable 768–1279 px, flujo por pasos < 768 px.

---

## 18. Estrategia de pruebas

### 18.1 Por módulo

| Módulo | Pruebas | Criterio de aceptación |
|---|---|---|
| Validación de archivos | Unitarias + corpus malicioso | 100 % de `.docm`, zip bomb, cifrados y XXE rechazados |
| Mapa de texto / edición DOCX | Unitarias + property-based (`hypothesis`) | Sustituir en cualquier posición no altera el texto fuera del rango; `rPr` preservado |
| Estructura DOCX | Golden files | Tablas, headers/footers, numeración y secciones intactos tras generar |
| Detección | Corpus etiquetado (precisión/recall) | ≥ 90 % recall en campos estructurales; ≥ 80 % en reglas; 0 falsos aplicados automáticamente |
| Cláusulas | Corpus + revisión manual | Segmentación correcta en ≥ 85 % de documentos de prueba |
| Generación | Golden + determinismo | Dos ejecuciones ⇒ bytes idénticos; hash de original verificado |
| PDF (normalización) | Integración con LibreOffice | Documento convertible en < 60 s; limitaciones reportadas |
| Export PDF | Integración | PDF válido, páginas correctas, fuentes embebidas o aviso |
| Preview | Integración + visual | Render < 6 s para 20 páginas; caché acierta al repetir |
| API | Contract testing (`schemathesis`) | 0 violaciones del esquema OpenAPI |
| Jobs | Integración | Reclamo atómico; reintentos; timeout; sin doble ejecución |
| Persistencia | Integración SQLite + PostgreSQL (CI) | Misma suite pasa en ambos motores |
| Frontend | Vitest + Testing Library | Componentes críticos y validaciones |
| E2E | Playwright | Importar → analizar → rellenar → previsualizar → exportar |
| Accesibilidad | axe en Playwright | 0 violaciones críticas en pantallas principales |
| Seguridad | Tests de autorización | Acceso cruzado entre usuarios ⇒ 404 |

### 18.2 Corpus de pruebas

- 20–30 contratos anonimizados y sintéticos: compraventa, arrendamiento, prestación de servicios, confidencialidad, préstamo.
- Casos límite deliberados: runs partidos, tablas anidadas, encabezados con campos, numeración multinivel, cuadros de texto, fuente faltante, PDF escaneado (1 página), PDF de 100 páginas, DOCX con cambios registrados.
- Los fixtures se versionan; los documentos reales de usuarios **nunca** entran al repo.
- Los **10 contratos reales anonimizados** que exige AC-14 se aportarán más adelante
  (D-16). Mientras tanto, las métricas de 1A se obtienen con fixtures y se etiquetan
  como tales; no se presentan como precisión en contratos reales.
- Las pruebas de PDF (normalización, export y preview) corresponden a 1B y a la Fase 4
  (D-15), no a 1A.

### 18.3 Puertas de calidad en CI

1. `ruff` + `mypy` (core y api) sin errores.
2. `pytest` con cobertura ≥ 85 % en `core` (líneas) y ≥ 75 % en `api`.
3. `verify_isolation.py` (core no importa web/red/BD).
4. Contrato OpenAPI generado sin diff inesperado.
5. `vitest` + `tsc --noEmit` + ESLint.
6. E2E crítico en verde antes de cada release.
7. Escaneo de dependencias y licencias (bloquea AGPL no aprobada).

---

## 19. Riesgos

| ID | Riesgo | Prob. | Impacto | Mitigación |
|---|---|---|---|---|
| R-01 | ~~Licencia AGPL de PyMuPDF~~ **Cerrado** | — | — | PyMuPDF descartado (D-02). Se usa `pdfplumber` + `pypdf` (BSD) tras `ports.PdfEngine`; CI bloquea dependencias AGPL |
| R-02 | Fidelidad DOCX imperfecta en casos extremos | Media | Alto | Edición quirúrgica; catálogo de limitaciones; revisión obligatoria; corpus creciente |
| R-03 | PDF→DOCX cambia el layout | Alta | Medio | Aviso explícito + revisión visual obligatoria; PDF solo como modo de importación asistida |
| R-04 | Render PDF distinto de Word (fuentes) | Alta | Medio | Empaquetar fuentes; validar en contenedor; avisar; nunca prometer “idéntico a Word” |
| R-05 | Fuentes con licencia no redistribuible | Media | Medio | Usar familias con licencia libre (p. ej. DejaVu, Liberation, Carlito/Caladea métricamente compatibles) |
| R-06 | Complejidad OOXML subestimada (runs, sdt, campos) | Alta | Alto | Fase 1 dedicada al núcleo con golden tests; no empezar por la UI |
| R-07 | LibreOffice inestable/concurrente | Media | Medio | Un proceso por conversión, perfil aislado, timeout, reintentos, contenedor separado |
| R-08 | Detección con falsos positivos que confundan al usuario | Alta | Medio | Nada se aplica solo; confianza visible; sección “Revisar”; feedback del usuario |
| R-09 | Expectativa legal: el usuario cree que el documento es válido | Media | Alto | Aviso legal persistente, sin lenguaje de certificación, checklist de revisión |
| R-10 | Windows (dev) ≠ Linux (prod) | Alta | Bajo | `pathlib`, CI en Linux, Docker para LibreOffice, tests en ambos |
| R-11 | Crecimiento de almacenamiento | Media | Bajo | Content-addressed + deduplicación + purga de `tmp` y previews |
| R-12 | Migración a PostgreSQL con sorpresas | Baja | Medio | Reglas §8.3 + suite de integración contra ambos motores desde la fase 2 |
| R-13 | Fuga de datos por logs o errores | Baja | Alto | Redacción de logs, revisión, tests que prohíben contenido en logs |
| R-14 | Alcance del MVP se desborda (OCR, PDF avanzado, escritorio) | Alta | Medio | Fases con criterios de salida; OCR y escritorio explícitamente fuera |
| R-15 | Expectativa de borrado irrecuperable en SSD | Media | Medio | Cifrado de volumen + destrucción de clave; se documenta la limitación en lugar de prometer sobrescritura fiable |
| R-16 | Acumulación de datos por TTL mal aplicado | Media | Medio | Purga programada con test de integración que verifica que los blobs vencidos desaparecen |

---

## 20. Observabilidad y operación

- **Logs estructurados** (JSON) con `request_id`, `job_id`, duración, código de error; contenido redactado.
- **Métricas** mínimas: tasa de jobs por estado, p50/p95 de análisis y render, tasa de rechazo por motivo, tamaño medio, uso de disco.
- **Healthchecks:** `/health/live` (proceso vivo) y `/health/ready` (BD accesible, storage escribible, LibreOffice disponible).
- **Backups:** copia diaria de SQLite (o `pg_dump`) + storage; restauración probada antes de la beta.
- **Versionado del motor:** `engine_version` en análisis y outputs permite saber con qué versión se generó cada documento y detectar regresiones.
- **Feature flags** en configuración (p. ej. NER on/off, overlay PDF on/off) sin despliegue de código.

---

## 21. Decisiones pendientes

El **registro completo** —todas las decisiones, su resolución y su trazabilidad— está en
`docs/DECISIONS.md`. Esta sección resume el estado en la vista de arquitectura.

### 21.1 Cerradas

| ID | Decisión | Resolución | Fecha |
|---|---|---|---|
| D-01 | Modelo de acceso | Sin cuentas en el MVP; workspace local único; `owner_id` reservado | 2026-12-02 |
| D-02 | Motor PDF | Sin PyMuPDF; `pdfplumber` + `pypdf` (BSD) | 2026-12-02 |
| D-03 | Importación PDF en v1 | DOCX editable; PDF = importación limitada + exportación; sin promesa de conversión perfecta | 2026-12-02 |
| D-06 | Idioma inicial | Español | 2026-12-02 |
| D-10 | Formato interno de `anchor` | Ancla híbrida: `char_span` + `xpath` + `quote` + `paragraph_hash`; reanclaje con confirmación si es ambiguo | 2026-12-03 |
| D-15 | Alcance de PDF en Fase 1 | Diferido a Fase 1B, con autorización separada | 2026-12-03 |
| D-16 | Corpus de contratos reales | Se aportará después; AC-14 pendiente y no bloquea el código de 1A | 2026-12-03 |
| D-17 | Cambios registrados | Rechazar el documento; nunca aceptarlos en silencio | 2026-12-03 |
| D-18 | Documentos protegidos | Rechazar el documento; no intentar desproteger | 2026-12-03 |
| D-19 | Metadatos `docProps` | Preservar íntegros; no limpiar ni escribir fechas nuevas | 2026-12-03 |
| D-20 | Segmentación de cláusulas | Incluida en la Fase 1A | 2026-12-03 |

### 21.2 Abiertas

| ID | Decisión | Opciones | Recomendación | Bloquea |
|---|---|---|---|---|
| D-04 | Cifrado en reposo | (a) Disco cifrado del proveedor; (b) cifrado por archivo con clave gestionada | **(a)** en MVP; (b) si hay requisitos regulatorios | Fase 2 |
| D-05 | Multiusuario/organizaciones | (a) Un usuario por cuenta; (b) equipos y roles | **(a)** al activar la etapa online, con `owner_id` ya presente | Etapa online |
| D-07 | Despliegue | (a) VPS + Docker Compose; (b) PaaS gestionado | **(a)** por control de LibreOffice y coste | Fase 6 |
| D-08 | OCR | (a) Tesseract local; (b) servicio cloud | **(a)** cuando se aborde; nunca sin consentimiento (NF-01) | Fase futura |
| D-09 | Gracia tras borrado | (a) Purga inmediata; (b) 30 días recuperables | **(b)** con aviso claro y botón “eliminar definitivamente”; falta confirmación explícita | Fase 2 |

---

## 22. Definición de “hecho” del MVP

El MVP se considera completo cuando un usuario puede, **sin ayuda técnica**:

1. Subir un DOCX de ≤ 25 MB y ver en < 60 s los campos y cláusulas detectados, con sus limitaciones.
2. Confirmar, editar o rechazar cada campo y editar una cláusula de forma explícita.
3. Rellenar el formulario, ver la vista previa fiel y el diff de cambios.
4. Exportar DOCX y PDF nuevos, sin que el original se haya modificado (hash verificado).
5. Encontrar el documento en el historial y descargarlo de nuevo.
6. Recibir mensajes claros ante archivos no soportados (macros, cifrados, escaneados, demasiado grandes).

Todo ello con: tests en verde, aislamiento de `core` verificado, límites activos, logs sin contenido y aviso legal visible.

---

## 23. Glosario

| Término | Significado |
|---|---|
| **OOXML** | Estándar XML de Office; un `.docx` es un ZIP de partes XML |
| **Run (`w:r`)** | Fragmento de texto con formato homogéneo dentro de un párrafo |
| **Content control (`w:sdt`)** | Campo estructurado nativo de Word |
| **OPC** | *Open Packaging Conventions*: el contenedor ZIP y sus relaciones |
| **Job** | Unidad de trabajo asíncrona persistida (analizar, generar, exportar, previsualizar) |
| **Ancla (`anchor`)** | Referencia estable a la ubicación de un campo o cláusula en el documento |
| **Content-addressed** | Almacenamiento cuyo nombre de archivo es su hash de contenido |
| **Golden test** | Test que compara la salida completa con una referencia versionada |
| **Egress** | Tráfico de red saliente del contenedor |

---

*Fin del documento. Las decisiones D-01 a D-20 están registradas en `docs/DECISIONS.md`.
La implementación de la Fase 1A requiere autorización expresa.*
