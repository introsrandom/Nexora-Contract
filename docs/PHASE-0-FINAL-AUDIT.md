# Auditoría final de la Fase 0 · Cierre

- **Fecha:** 2026-12-02
- **Alcance:** auditar `docs/PHASE-0-REPORT.md` contra los archivos y la ejecución real, sin modificar código, arquitectura ni dependencias, sin instalar Docker, sin crear commits y sin iniciar la Fase 1.
- **Veredicto original:** la aprobación técnica local se confirma (todas las comprobaciones locales reproducen sus resultados), pero **el cierre de la Fase 0 no puede declararse todavía**: el lockfile de Node estaba roto y, como consecuencia, 2 de los 3 jobs del CI fallarían de forma determinista.
- **Actualización (2026-12-02):** F-01, F-05, F-06, F-07, F-08, F-09, F-10 y F-11 corregidos y verificados en local (ver §11).
- **Actualización (2026-12-03, cierre):** tras corregir los dos fallos y publicar `5f5069c`, el CI volvió a ejecutarse (run `47005055026`, nº 2) y **los cuatro jobs terminaron en `success`**. F-02, F-03 y F-04 quedan **cerrados**; la Fase 0 queda **formalmente cerrada**. F-12 sigue abierto por requerir decisión de producto. Ver §11.6.
- **Fase 1:** no iniciada. Las acciones P0 están cerradas; el inicio requiere aprobación explícita del plan.

---

## 1. Resumen ejecutivo

| Resultado | Detalle |
|---|---|
| Comprobaciones locales reproducidas | 12 de 12 (Ruff, Mypy, pytest/cobertura, aislamiento, licencias, OpenAPI, typecheck, lint web, tests web, build web, API real y navegador) |
| Afirmaciones del informe verificadas | La mayoría, incluidas todas las cifras de pruebas, cobertura total, hashes y tamaños de build |
| Problema bloqueante (corregido, §11) | **F-01**: `npm ci` falla; afecta al job `web` y al job `containers` del CI |
| Brechas de CI (corregidas/configuradas, §11) | **F-02**: no se comprueba la frescura de `schema.d.ts` · **F-03**: no se ejecuta el contenedor web |
| Afirmaciones incorrectas (corregidas, §11) | «Resolución reproducible» de Node, «sin dependencias por si acaso», desglose de cobertura de `main`/`config`, estado «pendiente de aprobación» |
| Afirmaciones ambiguas (corregidas, §11) | Recuentos de módulos y de componentes/páginas |
| Docker | **Verificado en CI** (run `47005055026`): imágenes construidas, LibreOffice aislado, `api`/`web` arrancados y proxy/CSP/cabeceras/fallback SPA comprobados en verde |
| Cambios realizados por esta auditoría | Solo este documento; las correcciones posteriores se detallan en §11 |

**Conclusión corta:** el producto está sano y la cadena completa está verificada en CI. La primera pasada encontró dos fallos concretos y reproducibles, corregidos en `5f5069c` y confirmados por el run `47005055026`. La Fase 0 queda cerrada formalmente.

---

## 2. Entorno de auditoría

| Elemento | Valor |
|---|---|
| Sistema | Windows (win32) |
| Python | 3.15.2 (`>=3.11` declarado; 3.11/3.13 no instalados) |
| uv | 0.13.12 |
| Node / npm | v26.14.0 / 11.21.3 |
| Git | 2.56.1 · rama `main` · **sin commits** · **sin remoto configurado** |
| Docker | **No instalado** |
| `just` | No instalado |
| Archivos versionables al inicio | 93 (94 con este documento) |

Ninguna comprobación se ejecutó dentro de Docker ni en GitHub Actions.

---

## 3. Método

1. Lectura completa de `docs/PHASE-0-REPORT.md`, `.github/workflows/ci.yml`, `ARCHITECTURE.md`, `ROADMAP.md`, `docker-compose.yml`, Dockerfiles, `justfile`, `README.md`, `docs/limits.md`, `docs/privacy.md` y `docs/adr/`.
2. Ejecución de **todas** las comprobaciones locales documentadas, con las mismas herramientas y versiones del lockfile de Python.
3. Arranque real de API (`uvicorn`) y web (`vite`) y verificación en navegador de las dos páginas.
4. Intento controlado de instalación limpia de Node (`npm ci`) para validar la reproducibilidad declarada.
5. Comparación de recuentos de archivos, módulos, endpoints y coberturas contra lo afirmado.
6. Clasificación de cada comprobación como local, dependiente de Docker o exclusiva de CI.

No se corrigió ningún hallazgo: esta auditoría solo documenta.

---

## 4. Auditoría del informe, afirmación por afirmación

Leyenda: **VERIFICADO** · **PARCIAL** · **AMBIGUO** · **INCORRECTO** · **NO VERIFICABLE** (requiere Docker/CI).

### 4.1 Construcción y estructura (§1)

| # | Afirmación | Estado | Evidencia |
|---|---|---|---|
| 1 | Monorepo con `apps/web`, `apps/api`, `packages/core`, `packages/api-client`, `scripts`, `docs` | VERIFICADO | Los seis directorios existen y contienen archivos |
| 2 | Núcleo: límites, retención, errores, puertos (`FileStore`, `PdfEngine`, `OcrProvider`, `Clock`) y almacén content-addressed | VERIFICADO | `limits.py` (25 MB, 150 páginas, 2 000 caracteres, 30 días), `ports.py` (los cuatro puertos + `StoredBlob`), `storage/local.py`, `errors.py` |
| 3 | API con `/health/live`, `/health/ready`, `/system/info`, errores RFC 9457, `request_id`, logs redactados | VERIFICADO | En vivo: tres endpoints 200; 404 con `application/problem+json` y `request_id`; `test_log_redaction_removes_sensitive_keys` |
| 4 | OpenAPI 3.1 exportado de forma determinista y cliente TypeScript generado | VERIFICADO | `openapi.json` es 3.1.0 con 3 rutas; dos exportaciones consecutivas dan SHA-256 `28F87999…`; regenerar `schema.d.ts` deja el archivo byte a byte idéntico |
| 5 | Web React 19 + TS + Tailwind 4; inicio editorial, página de sistema con datos reales, estados de carga y error | VERIFICADO | Navegador: sin errores de consola; `/sistema` muestra versión 0.1.0, almacenamiento `ok`, office `skipped`, 25 MB, 150 páginas y 2 000 caracteres; `SystemPage` implementa `isLoading`/`isError` |
| 6 | Originales en solo lectura, claves validadas, sin rutas de usuario, sin egress, límites publicados | VERIFICADO | `put_original` limita extensiones a `.docx`/`.pdf`; claves SHA-256; `_resolve` rechaza rutas absolutas, `..` y áreas desconocidas; `chmod` de solo lectura; sin clientes HTTP salientes en `core`/`api`; límites en `docs/limits.md` y en `/system/info` |
| 7 | Dockerfiles de API, web y LibreOffice; compose con redes separadas; CI con matriz Python y verificación de contenedores | **PARCIAL** | Los archivos existen y son coherentes (`office_net` es `internal: true`; `office` no comparte red con `api`/`web`). No se pudo ejecutar nada y, además, el job de contenedores fallaría por F-01 |
| 8 | `docs/limits.md`, `docs/privacy.md`, índice de ADR + 5 ADR detalladas | VERIFICADO | 5 ADR numeradas (`0001`, `0003`, `0004`, `0011`, `0013`) y 9 filas adicionales en `docs/adr/README.md` = 14 decisiones |
| 9 | 93 archivos versionables (`git status --porcelain -uall`) | VERIFICADO (en el momento del informe) | 93 al inicio; 94 al añadir este documento, como es esperable |
| 10 | Repositorio en `main`, sin commit, sin identidad configurada | VERIFICADO | `No commits yet on main`; además **no hay remoto**, lo que impide ejecutar CI |

> Matiz de seguridad: el «solo lectura» es una marca del sistema de archivos (`chmod`), no una garantía criptográfica. Un proceso con privilegios suficientes puede revertirla; la garantía real frente a disco comprometido es D-04 (cifrado en reposo), aún abierta. `ARCHITECTURE.md` ya advierte de la limitación de sobrescritura en SSD.

### 4.2 Dependencias (§2)

| # | Afirmación | Estado | Evidencia |
|---|---|---|---|
| 11 | Versiones de backend: FastAPI 0.165.0, Uvicorn 0.55.0, Pydantic 2.14.4, Pydantic Settings 2.16.3, structlog 26.1.0 | VERIFICADO | `uv pip list` coincide exactamente |
| 12 | `python-docx`, `lxml`, `pdfplumber`, `pypdf`, `pillow` no instaladas a propósito | VERIFICADO | No aparecen en el entorno ni se declaran en los `pyproject.toml` |
| 13 | Desarrollo: pytest, pytest-cov, Ruff, Mypy, `httpx2` | VERIFICADO | Instalados (`httpx2` 2.17.0; los demás en el grupo de desarrollo) |
| 14 | Frontend: React, Router, TanStack Query, clsx, tailwind-merge; Vite, TS, Tailwind, Vitest, jsdom, Testing Library, ESLint, openapi-typescript | VERIFICADO | Declarados en `apps/web/package.json` y `packages/api-client/package.json` |
| 15 | «Cada dependencia cumple una función; no hay dependencias por si acaso» | **INCORRECTO** | `@testing-library/user-event` está declarada y **no se importa en ningún archivo** del proyecto |
| 16 | `package-lock.json` da «resolución reproducible» de Node | **INCORRECTO** | `npm ci` aborta: el lock no contiene las dependencias del workspace `api-client` (F-01) |

### 4.3 Verificaciones ejecutadas (§3)

| # | Comprobación | Estado | Resultado reproducido |
|---|---|---|---|
| 17 | Ruff formato | VERIFICADO | `42 files already formatted` |
| 18 | Ruff lint | VERIFICADO | `All checks passed!` |
| 19 | Mypy | VERIFICADO | `Success: no issues found in 24 source files` |
| 20 | pytest + cobertura | VERIFICADO | **45 passed**; cobertura **90,70 %** (`coverage report --precision=2`) |
| 21 | Aislamiento del núcleo | VERIFICADO | `verify_isolation.py` OK; existe además `scripts/tests/test_isolation_guard.py` |
| 22 | Licencias | VERIFICADO | `OK: 40 distribuciones revisadas; ninguna licencia bloqueada` |
| 23 | OpenAPI determinista | VERIFICADO | Hash `28F879997339D5C5A2C684B10A999ED1F689FB819459C353A22E07704F0D3230`, idéntico entre ejecuciones |
| 24 | Tipos web | VERIFICADO | `tsc --noEmit` en web y en el cliente generado, sin errores |
| 25 | Lint web | VERIFICADO | ESLint sin errores |
| 26 | Pruebas web | VERIFICADO | 5 passed en 3 archivos |
| 27 | Build web | VERIFICADO | 334,87 kB JS (104,96 kB gzip), 19,37 kB CSS |
| 28 | API real | VERIFICADO | `/live`, `/ready`, `/system/info` y `/api/openapi.json` 200; 404 `application/problem+json` con `x-request-id` |
| 29 | Navegador | VERIFICADO | Inicio y `/sistema` renderizan datos reales, sin errores de consola |
| 30 | Docker no ejecutado | VERIFICADO (declaración honesta) | Docker no está instalado; no se ejecutó nada |

### 4.4 Cobertura por módulo (§3)

| Módulo | Informe | Medido | Estado |
|---|---|---|---|
| `nexora_core.storage.local` | 98 % | 98,18 % | Coincide |
| `nexora_api.core.middleware` | 98 % | 98,04 % | Coincide |
| `nexora_api.main` | 97 % | **100,00 %** | **Desactualizado** |
| `nexora_api.core.config` | 94 % | **100,00 %** | **Desactualizado** |
| `nexora_api.core.errors` | 90 % | 89,55 % | Coincide (redondeo) |
| `nexora_api.api.v1.health` | 89 % | 89,09 % | Coincide |
| `ports.py` | 0 % por ser `Protocol` | 0,00 % (28 sentencias) | Coincide |

El total sí es correcto (90,70 %). Solo las filas de `main` y `config` están obsoletas.

### 4.5 Desviaciones (§4)

| # | Afirmación | Estado | Evidencia |
|---|---|---|---|
| 31 | Docker no verificado en local | VERIFICADO | No hay Docker; el CI sí lo intenta, pero fallaría antes por F-01 |
| 32 | Python local 3.15; CI 3.11/3.13; contenedor 3.13; código declara `>=3.11` | VERIFICADO | Matriz del workflow y `requires-python = ">=3.11"` en los tres `pyproject.toml` |
| 33 | Tailwind 4 con `@theme` en CSS | VERIFICADO | `apps/web/src/styles/index.css`; no hay `tailwind.config.ts` |
| 34 | 5 ADR detalladas + 9 en el índice | VERIFICADO | Recuento exacto |
| 35 | Workspaces npm en la raíz | VERIFICADO | `package.json` declara `apps/web` y `packages/api-client` |
| 36 | `httpx2` en lugar de `httpx` | VERIFICADO | Declarado en el grupo de desarrollo; `httpx` no está instalado |
| 37 | URLs de error provisionales `https://nexora.app/errors/…` | VERIFICADO | Presentes en la respuesta 404 real |
| 38 | `office` en perfil `tools`, no invocado por la API | VERIFICADO | `docker-compose.yml`: `profiles: ["tools"]`; la API no tiene código de conversión |
| 39 | Sin base de datos, jobs ni autenticación | VERIFICADO | Sin SQLAlchemy/Alembic, sin modelos, sin rutas de auth |

### 4.6 Decisiones pendientes (§5)

| Decisión | Informe | `ARCHITECTURE.md` | Estado |
|---|---|---|---|
| D-04 cifrado | Abierta | Recomendación (a) para MVP; decisión formal pendiente | Abierta |
| D-05 cuentas | Abierta | Recomendación (a) al activar etapa online | Abierta |
| D-07 despliegue | Abierta | Recomendación (a) VPS + Compose | Abierta |
| D-08 OCR | Abierta / fuera del MVP | Recomendación (a) Tesseract local | Abierta |
| D-09 gracia de 30 días | Pendiente de confirmación | Recomendación (b) 30 días | **Pendiente**; implementada como valor por defecto en `RetentionPolicy` |
| Dominio de errores | Pendiente | — | Pendiente |
| Fuentes para PDF | Se decide en Fase 4 | — | Pendiente |

No hay contradicción, pero conviene distinguir «recomendación» de «decisión aprobada»: la tabla del informe es la correcta al marcar D-04/05/07/08 como abiertas.

### 4.7 Estado y siguiente paso (§6)

| # | Afirmación | Estado | Evidencia |
|---|---|---|---|
| 40 | «Fase 0 terminada y verificada en todo lo que no depende de Docker» | **INCORRECTO** | La reproducibilidad de Node no depende de Docker y está rota (F-01); la instalación limpia tampoco está verificada |
| 41 | No se ha iniciado la Fase 1 | VERIFICADO | Sin código de importación, detección, edición ni exportación |
| 42 | Recomendación de ejecutar CI antes de la Fase 1 | VERIFICADO | Correcta, pero hoy el CI no podría pasar |

### 4.8 Recuentos de archivos y módulos

| Afirmación | Realidad medida | Estado |
|---|---|---|
| API: «12 módulos, 2 suites de tests» | **14** archivos `.py` (5 `__init__.py`, 9 módulos); 2 suites (`test_errors`, `test_health`) | AMBIGUO |
| Core: «5 módulos, 2 suites de tests» | **6** archivos `.py` (2 `__init__.py`, 4 módulos); 5 si se cuenta el paquete `storage`; 2 suites | AMBIGUO |
| Web: «3 suites de tests, 6 componentes/páginas» | 3 suites; **7** componentes/páginas (`App`, `AppShell`, `SystemStatus`, `SectionCard`, `StatusPill`, `HomePage`, `SystemPage`); 13 archivos `.ts/.tsx` sin tests | AMBIGUO |

Los recuentos no se sostienen con un criterio único; no afectan al producto, pero deben corregirse para que el informe sea auditable.

---

## 5. Hallazgos

### F-01 · Bloqueante · Lockfile de Node inconsistente: `npm ci` falla

**Evidencia**

```
$ npm ci
npm error code EUSAGE
npm error `npm ci` can only install packages when your package.json and
npm error package-lock.json or npm-shrinkwrap.json are in sync.
npm error Missing: openapi-typescript@7.13.0 from lock file
npm error Missing: typescript@5.9.3 from lock file
npm error Missing: @redocly/openapi-core@1.34.24 from lock file
... (además de sus dependencias transitivas)
```

En `package-lock.json`, la entrada del workspace está vacía de dependencias:

```json
"packages/api-client": {
  "name": "@nexora/api-client",
  "version": "0.1.0"
}
```

Mientras `packages/api-client/package.json` declara `openapi-typescript@^7.13.0` y `typescript@^5.9.3`. Además, `npm ls` marca `typescript@6.0.3` como `invalid: "^5.9.3" from packages/api-client`.

**Impacto**

- El job `web` falla en el primer paso (`npm ci`): tipo, lint, tests y build nunca llegan a ejecutarse.
- El job `containers` ejecuta `docker compose --profile tools build`, que construye también `web`; su Dockerfile hace `RUN npm ci`, así que falla antes de verificar LibreOffice o la salud de la API.
- La afirmación de «resolución reproducible» de Node es falsa.
- El verde local se explica por un `node_modules` preexistente que no corresponde a este lockfile (`npm ls` ya lo marca inválido). Una máquina limpia no reproduce el entorno.

**Acción recomendada (no ejecutada)**

1. Regenerar el lock: `npm install --package-lock-only` (o `npm install`) y confirmar que incluye `openapi-typescript`, `typescript` y sus dependencias.
2. Verificar en un árbol limpio: `npm ci && npm run typecheck && npm run test:web && npm run build:web`.
3. Versionar `package-lock.json` junto al `package.json` que lo originó.

---

### F-02 · Alta · El CI no detecta deriva de `schema.d.ts`

**Evidencia:** el job `web` usa el `schema.d.ts` versionado; no ejecuta `npm run generate` ni compara el resultado. El job `backend` solo compara `apps/api/openapi.json`.

**Impacto:** un cambio de contrato puede dejar los tipos TypeScript obsoletos y el CI seguir en verde. Hoy el archivo está fresco (regenerarlo produce bytes idénticos, SHA-256 `E0BB5124…`), pero no hay guardián.

**Acción:** añadir al CI, tras exportar OpenAPI:

```
npm run generate --workspace packages/api-client
git diff --exit-code packages/api-client/src/schema.d.ts
```

---

### F-03 · Alta · El CI no ejecuta el contenedor web

**Evidencia:** `containers` construye todas las imágenes, pero solo ejecuta `office --version` y la salud de `api`. Nunca levanta `web`, no comprueba `nginx.conf`, ni el proxy `/api`, ni la cabecera `X-Request-ID`, ni las cabeceras CSP, ni el fallback SPA. El servicio `web` tampoco tiene `healthcheck`.

**Impacto:** un error en `nginx.conf` o en el proxy pasaría inadvertido; la única verificación del contenedor web es que compila.

**Acción:** tras `docker compose up -d`, comprobar `http://127.0.0.1:8080/` (200, HTML), `/api/v1/health/live` (200 vía proxy) y las cabeceras de seguridad; añadir `healthcheck` a `web`.

---

### F-04 · Alta (reconocida) · Docker sin verificar en ninguna parte

**Evidencia:** Docker no está instalado en la máquina de auditoría; el CI nunca ha corrido (sin commit y sin remoto).

**Impacto:** no están probados los Dockerfiles, la disponibilidad de `libreoffice-writer-nogui` en `debian:bookworm-slim`, los UID `10001`/`10002`, la escritura en `/data`, `uv sync --locked --no-dev` dentro de la imagen, ni los tiempos de arranque del `healthcheck`.

**Acción:** ejecutar el CI (o una máquina con Docker) una vez corregido F-01 y adjuntar la salida al informe.

---

### F-05 · Media · Dependencia declarada sin uso

`@testing-library/user-event` aparece en `apps/web/package.json` y en ningún archivo `.ts/.tsx` (0 importaciones). Contradice la afirmación «no hay dependencias por si acaso» y contribuye a F-01. **Acción:** eliminarla o usarla; regenerar el lock.

---

### F-06 · Media · Deriva de versión de TypeScript

`packages/api-client` pide `typescript@^5.9.3`, pero el árbol resuelve `6.0.3` (deduplicado desde `apps/web`); `npm ls` lo marca como inválido. Hoy compila, pero la instalación no es la declarada. **Acción:** unificar un único major de TypeScript y regenerar el lock.

---

### F-07 · Baja · Recuentos de documentación imprecisos

API «12 módulos» frente a 14 `.py` (9 módulos reales); core «5» frente a 6 `.py`; web «6 componentes/páginas» frente a 7. **Acción:** fijar un criterio explícito (archivos, módulos sin `__init__`, o componentes/páginas) y recalcular.

---

### F-08 · Baja · Desglose de cobertura desactualizado

El informe atribuye 97 % a `nexora_api.main` y 94 % a `config`; la medición actual da 100 % en ambos. El total (90,70 %) sí coincide. **Acción:** regenerar la tabla desde `coverage report --precision=2`.

---

### F-09 · Baja · Estado del informe obsoleto

`docs/PHASE-0-REPORT.md` sigue diciendo «pendiente de aprobación» y «93 archivos»; la aprobación ya se produjo y este documento pasa el recuento a 94. **Acción:** actualizar estado y recuento al cerrar formalmente la fase (no se modificó en esta auditoría).

---

### F-10 · Baja · Escaneo de licencias permisivo con metadatos ausentes

`check_licenses.py` hace `continue` cuando una distribución no declara licencia, sin contarla ni avisar. Hoy no hay casos (40/40 con metadatos), pero un paquete sin licencia sería invisible. **Acción:** fallar o emitir advertencia si falta el metadato.

---

## 6. Cobertura real del CI frente a lo documentado

| Comprobación | ¿Dónde está? | Estado real |
|---|---|---|
| Ruff lint + formato | `backend` | Configurado; no ejecutado en remoto |
| Mypy | `backend` | Configurado; no ejecutado en remoto |
| pytest + cobertura (85 %) | `backend` (3.11 y 3.13) | Configurado; local solo 3.15 |
| Aislamiento | `backend` | Configurado; local OK |
| Licencias | `backend` | Configurado; local OK |
| OpenAPI determinista | `backend` (`git diff`) | Configurado; local equivalente OK |
| Frescura de `schema.d.ts` | — | **Ausente** (F-02) |
| Typecheck / lint / tests / build web | `web` | Configurado, pero **falla en `npm ci`** (F-01) |
| Build de imágenes | `containers` | **Fallaría** al construir `web` (F-01) |
| LibreOffice `--version` | `containers` | Inalcanzable hasta corregir F-01 |
| Salud de la API en contenedor | `containers` | Inalcanzable hasta corregir F-01 |
| Contenedor web, nginx, proxy, CSP | — | **Ausente** (F-03) |
| Docker en local | — | No ejecutado |
| Python 3.11 / 3.13 | `backend` | Exclusivo de CI |
| Navegador manual | — | Solo local; no automatizado |

**Resultado:** de los tres jobs, solo `backend` podría pasar (pendiente de confirmar 3.11/3.13). `web` y `containers` fallarían. Por tanto, la afirmación «CI con matriz Python y verificación de contenedores» describe la configuración, no una verificación exitosa.

---

## 7. Clasificación: local, Docker o CI

| Categoría | Comprobaciones |
|---|---|
| **Ejecutable en local y ejecutada** | Ruff, Mypy, pytest/cobertura, aislamiento, licencias, determinismo OpenAPI, `uv lock --check`, typecheck, lint, tests web, build web, API real, navegador |
| **Ejecutable en local, pero no reproducible desde cero** | `npm ci` (falla), instalación limpia de Node |
| **Dependiente de Docker** | Build de las 3 imágenes, `compose up`, `office --version`, salud de API y web en contenedor, nginx/proxy/CSP |
| **Exclusiva de CI remoto** | Python 3.11 y 3.13, ejecución en Linux, `npm ci` limpio, runner de GitHub |
| **No ejecutable ahora** | GitHub Actions: no hay commit ni remoto configurado |

---

## 8. Acciones pendientes, priorizadas

| Prioridad | Acción | Cierra |
|---|---|---|
| **P0** | Regenerar `package-lock.json` y probar `npm ci` en árbol limpio | F-01 |
| **P0** | Configurar remoto, crear el primer commit y ejecutar el CI (requiere autorización) | F-01, F-04 |
| **P1** | Añadir al CI la comprobación de frescura de `schema.d.ts` | F-02 |
| **P1** | Levantar y comprobar el contenedor web en CI; `healthcheck` en `web` | F-03 |
| **P2** | Retirar o usar `user-event`; unificar TypeScript | F-05, F-06 |
| **P2** | Corregir recuentos, tabla de cobertura y estado del informe | F-07, F-08, F-09 |
| **P3** | Endurecer `check_licenses.py` ante metadatos ausentes | F-10 |
| **P3** | Resolver D-04, D-05, D-07, D-08, D-09 y el dominio de errores | Decisiones abiertas |

Ninguna acción fue ejecutada por esta auditoría.

---

## 9. Límites de esta auditoría

- No se verificó Docker ni ningún contenedor.
- No se ejecutó GitHub Actions: no hay commit ni remoto.
- No se probó Python 3.11 ni 3.13.
- No se hizo una instalación limpia de Node: `npm ci` falla y `npm install` habría modificado el lockfile, que es el artefacto auditado. Solo se comprobó que `npm ci` falla.
- La verificación de seguridad es de código y pruebas, no un pentest.
- La comprobación en navegador fue manual y sobre el servidor de desarrollo de Vite, no sobre nginx.

---

## 10. Conclusión

La Fase 0 es técnicamente sólida en local: las 45 pruebas pasan, la cobertura es 90,70 %, el núcleo está aislado, el contrato es determinista y la aplicación arranca y responde. Todo lo que el informe afirma sobre el comportamiento local se reproduce; las discrepancias están en la documentación y en la cadena de instalación de Node.

Pero el cierre exige algo más que el verde local: que otra máquina pueda reconstruir el proyecto desde los archivos versionados. Hoy no puede hacerlo por Node, y el CI que debía demostrarlo fallaría en dos de sus tres jobs.

**Criterio de cierre propuesto**

1. `npm ci` reproducible en árbol limpio.
2. CI verde en los tres jobs (backend en 3.11 y 3.13, web, containers).
3. Reauditoría del diff con este documento como referencia.

Hasta entonces, la Fase 0 queda **aprobada técnicamente en local y pendiente de cierre formal**. La Fase 1 no comienza.

> **Nota de cierre (2026-12-03):** los tres criterios se cumplen. `npm ci` es reproducible, los cuatro jobs del CI están en verde (run `47005055026`) y el diff se revisó; el estado final se documenta en §11.6.

---

## 11. Adenda de cierre (correcciones aplicadas)

> **Fecha:** 2026-12-02. Esta sección documenta las correcciones posteriores a la auditoría. Sustituye el veredicto de §1 únicamente para el alcance local; la auditoría original se conserva como registro histórico.

### 11.1 Correcciones por hallazgo

| Hallazgo | Acción aplicada | Verificación ejecutada | Resultado local |
|---|---|---|---|
| F-01 | Regenerado `package-lock.json`; retirada `user-event`; TS alineado | `npm ci` en copia **sin `node_modules`** | 269 paquetes, 0 vulnerabilidades; `npm ls` limpio; typecheck, lint, 5 tests y build OK |
| F-02 | Añadido paso de frescura en el job `web` | `npm run generate` + comparar SHA-256 | `schema.d.ts` sin cambios (`E0BB5124…`) |
| F-03 | Job de contenedores arranca `api` y `web`; comprueba proxy, CSP, cabeceras y fallback SPA; `healthcheck` en `web` | Parseo YAML; contraste de las aserciones con `dist/index.html` y `nginx.conf` | Configurado; **no ejecutado** (sin Docker) |
| F-04 | Sin cambios posibles en local | — | **Abierto**: requiere CI o máquina con Docker |
| F-05 | Eliminada `@testing-library/user-event` | `npm ls` y lockfile | Sin entrada; instalación limpia OK |
| F-06 | `apps/web` alineado a TypeScript `^5.9.3`; `api-client` conserva su rango | `npm ls --depth=0` | 5.9.3 deduplicado; sin `invalid` |
| F-07 | Recuentos corregidos en el informe | Recuento de archivos | 14 `.py` (API), 6 `.py` (core), 7 componentes/páginas |
| F-08 | Tabla de cobertura corregida | `coverage report --precision=2` | `main` 100 %, `config` 100 %, total 90,70 % |
| F-09 | Estado y recuento actualizados | `git status --porcelain -uall` | 97 archivos; estado «aprobada técnicamente» |
| F-10 | `check_licenses.py` falla si falta metadato; flag `--allow-missing-metadata` | 4 pruebas nuevas + ejecución real | 49 tests; 40 distribuciones, ninguna bloqueada |
| **F-11 (nuevo)** | `.gitignore` anclado: `/storage/*`; `.dockerignore`: `/storage` | `git check-ignore`, `git status`, `ruff --show-files` | El paquete `nexora_core/storage` vuelve a ser versionable y lintable |
| **F-12 (nuevo)** | Sin cambio: requiere decisión de producto | Lectura de `ROADMAP.md` | **Abierto**: criterios de Fase 0 desalineados |

### 11.2 Detalle de los hallazgos nuevos

**F-11 · Crítico · El almacén del núcleo quedaba fuera de Git y de Ruff.**
La regla `storage/` de `.gitignore` coincidía con `packages/core/src/nexora_core/storage/`, no solo con el directorio de datos de la raíz. Consecuencias: `local.py` y `storage/__init__.py` no aparecían en `git status` (un commit los habría omitido) y `ruff check`/`ruff format` los ignoraban. Corregido anclando la regla a la raíz (`/storage/*`, conservando `!/storage/.gitkeep`) y anclando también `/storage` en `.dockerignore`. Verificado: `git check-ignore` ya no los marca, el recuento versionable pasa de 95 a 97 y Ruff pasa de 29 a 31 archivos `.py`.

**F-12 · Documentación · `ROADMAP.md` describe una Fase 0 distinta.**
La sección de Fase 0 aún menciona un servicio `worker`, `just dev`, una conversión DOCX→PDF verificada y ADRs 0001–0012. El alcance aprobado y ejecutado usa `office` en perfil `tools`, no incluye conversión hasta la Fase 4 y llega a la ADR 0014. No se modificó porque cambiar los criterios de salida requiere decisión del responsable del producto.

### 11.3 Estado tras la corrección

- **Resueltos y verificados en local:** F-01, F-05, F-06, F-07, F-08, F-09, F-10 y F-11.
- **Verificados y cerrados en CI (run `47005055026`):** F-02 (job `web`), F-03 (contenedor web: proxy, `x-request-id`, CSP, cabeceras y fallback SPA) y F-04 (tres imágenes, LibreOffice aislado y arranque de `api`/`web`).
- **Abiertos:** F-12 (decisión de documentación).
- **Fase 0:** **cerrada formalmente**. **Fase 1:** sigue bloqueada hasta aprobación explícita.

### 11.4 Evidencia de la corrección

```text
npm ci (copia limpia sin node_modules)  → 269 paquetes; 0 vulnerabilidades
npm ls --depth=0                        → sin invalid ni extraneous
npm run typecheck / lint:web / test:web → OK; 5 tests
npm run build:web                       → 334,87 kB JS (104,96 gzip), 19,37 kB CSS
npm run generate                        → schema.d.ts sin cambios
ruff format --check .                   → sin cambios
ruff check .                            → All checks passed! (31 .py, incluido storage)
mypy                                    → 25 archivos, sin errores
pytest                                  → 49 passed; cobertura 90,70 %
check_licenses.py                       → 40 distribuciones; ninguna bloqueada
uv lock --check                         → 43 paquetes (sin cambios)
export_openapi.py (×2)                  → hash 28F87999… estable
YAML (ci.yml, docker-compose.yml)       → parsea correctamente
git status --porcelain -uall            → 97 archivos
pytest (Python 3.11.18)                 → 49 passed; cobertura 90,70 %
CI run 47004079538                      → web ✅ · backend 3.13 ✅ · backend 3.11 ❌ · contenedores ❌
CI run 47005055026 (commit 5f5069c)     → web ✅ · backend 3.13 ✅ · backend 3.11 ✅ · contenedores ✅
```

### 11.5 Primera ejecución real del CI (2026-12-03)

**Run:** [`47004079538`](https://github.com/introsrandom/Nexora-Contract/actions/runs/47004079538) sobre el commit `0097cbe`. **Conclusión: `failure`.** El fallo fue útil: ejecutó por primera vez la cadena completa en Linux y encontró dos problemas reales que la verificación local en Windows/Python 3.15 no podía ver.

| Job | Resultado | Detalle |
|---|---|---|
| `Web` | ✅ `success` | `npm ci` en Linux, frescura de `schema.d.ts`, tipos, lint, 5 tests y build |
| `Backend (Python 3.13)` | ✅ `success` | Ruff, Mypy, 49 tests, cobertura, aislamiento, licencias y OpenAPI determinista |
| `Backend (Python 3.11)` | ❌ `failure` | 14 tests fallaron al construir `NexoraError` |
| `Contenedores` | ❌ `failure` | Imágenes, LibreOffice y arranque de `api`/`web` OK; falló la comprobación de cabeceras |

**Causa 1 · Python 3.11: `dataclass(slots=True)` sobre `Exception`.**
`NexoraError.__post_init__` usaba `super().__init__()`. En 3.11, `slots=True` recrea la clase y la celda `__class__` deja de coincidir con el objeto, provocando `TypeError: super(type, obj): obj must be an instance or subtype of type`. En 3.12+ funciona, por eso 3.13 y 3.15 pasaban. Corregido con `Exception.__init__(self, …)` explícito. Verificado con CPython 3.11.18: **49 passed, cobertura 90,70 %**.

**Causa 2 · Contenedores: `HEAD` devuelve 405.**
La comprobación usaba `curl -fsSI /api/v1/health/live`; las rutas FastAPI no aceptan `HEAD` (405), y `curl -f` sale con código 22. No era un fallo de nginx ni del contenedor. Corregido usando `GET` con volcado de cabeceras (`curl -fsS -D - -o /dev/null`). La cabecera `x-request-id` se verificó con `TestClient` sobre `GET`: presente y con el valor esperado.

**Qué quedó demostrado con esta pasada:** el job `web` valida en Linux la instalación limpia y la frescura del cliente (F-02); el job de contenedores construyó las tres imágenes, ejecutó LibreOffice aislado y arrancó `api` y `web`. El fallo restante era de la propia comprobación, no de la aplicación.

**Estado:** correcciones aplicadas y verificadas en local (Python 3.11.18 y 3.15.2). El cierre formal quedó confirmado por el run `47005055026` (§11.6).

### 11.6 Cierre formal (2026-12-03)

**Run:** [`47005055026`](https://github.com/introsrandom/Nexora-Contract/actions/runs/47005055026)
— ejecución nº 2, evento `push`, commit `5f5069c`. **Conclusión: `success`.** Duración
total 58 s (00:39:22–00:40:20 UTC).

| Job | Resultado | Evidencia |
|---|---|---|
| `Backend (Python 3.11)` | ✅ | lockfile, Ruff, Mypy, 49 tests con cobertura, aislamiento, licencias y OpenAPI determinista |
| `Backend (Python 3.13)` | ✅ | los mismos pasos |
| `Web` | ✅ | `npm ci`, frescura de `schema.d.ts`, tipos, lint, 5 tests y build |
| `Contenedores` | ✅ | tres imágenes, LibreOffice aislado, arranque de `api`/`web`, proxy `/api`, `x-request-id`, CSP, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy` y fallback SPA |

**Hallazgos cerrados con evidencia remota:**

- **F-02** — el paso de frescura del cliente generado se ejecuta en Linux y no detecta deriva.
- **F-03** — el contenedor web se levanta y responde con las cabeceras y el fallback esperados.
- **F-04** — los Dockerfiles se construyen, LibreOffice arranca aislado y `api`/`web` se comunican por la red interna.

**Conclusión:** la Fase 0 queda **cerrada formalmente**. Único punto abierto: **F-12**
(desalineación de `ROADMAP.md`), que requiere una decisión de producto y no afecta al
código entregado. La Fase 1 no se inicia sin aprobación explícita.

---

## Anexo · Comandos y resultados de la auditoría original (previa a §11)

```text
uv lock --check                          → Resolved 43 packages (exit 0)
uv sync --locked --all-extras --all-packages --dry-run
                                         → Would make no changes
uv run ruff format --check .             → 42 files already formatted
uv run ruff check .                      → All checks passed!
uv run mypy                              → Success: no issues found in 24 source files
uv run pytest                            → 45 passed in 1.04s
uv run coverage report --precision=2     → TOTAL 90.70%
uv run python scripts/check_licenses.py  → OK: 40 distribuciones; ninguna bloqueada
uv run python scripts/export_openapi.py  → 3 rutas; SHA-256 estable 28F87999…
npm run generate --workspace packages/api-client
                                         → schema.d.ts sin cambios (E0BB5124…)
npm run typecheck / lint:web / test:web / build:web
                                         → OK; 5 tests; 334,87 kB JS (104,96 gzip), 19,37 kB CSS
curl /api/v1/health/live|ready|system/info
                                         → 200 application/json
curl /api/v1/no-existe                  → 404 application/problem+json + x-request-id
npm ci                                   → EUSAGE: lockfile desincronizado (F-01)
git status --porcelain -uall             → 93 archivos (94 con este documento)
git status -sb                           → No commits yet on main
docker / just                            → no instalados
```
