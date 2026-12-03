# NEXORA Contract — Roadmap de Desarrollo

> **Versión:** 0.2 · **Fecha:** 2026-12-03 · **Estado:** Fase 0 cerrada; Fase 1A con alcance aprobado
> Acompaña a `ARCHITECTURE.md` y `docs/DECISIONS.md`. Las duraciones son rangos para **un desarrollador a tiempo completo**; se ajustan si hay más personas.
> **Regla del roadmap:** no se abre una fase hasta que la anterior cumple sus criterios de salida. No se acumula deuda de pruebas entre fases.

---

## Vista general

| Fase | Nombre | Duración | Resultado verificable | Estado |
|---|---|---|---|---|
| 0 | Fundaciones | 1–2 sem | Repo, CI, esqueleto, contrato OpenAPI, contenedores con LibreOffice aislado | ✅ Cerrada (2026-12-03) |
| 1A | Núcleo DOCX | 4–5 sem | Importar → detectar → generar un DOCX fiel, sin web y sin PDF | Alcance aprobado; implementación pendiente |
| 1B | Render y PDF | 1–2 sem | DOCX→PDF con LibreOffice, exportación PDF y preview de render | Diferida (requiere autorización) |
| 2 | API y persistencia | 2–3 sem | Plantillas, análisis, campos, documentos y jobs por HTTP | Pendiente |
| 3 | Web MVP (DOCX) | 3–4 sem | Flujo completo en navegador: importar → editar → previsualizar → exportar DOCX | Pendiente |
| 4 | Importación PDF y exportación completa | 2–3 sem | PDF→DOCX asistido, preview completa y catálogo de limitaciones | Pendiente |
| 5 | Endurecimiento y beta | 2–3 sem | Seguridad, accesibilidad, rendimiento, límites, aviso legal | Pendiente |
| 6 | Despliegue y operación | 1–2 sem | Entorno productivo, backups, monitorización, beta privada | Pendiente |
| — | Futuro (fuera de este roadmap) | — | OCR, escritorio (Tauri), equipos, Postgres gestionado, firma | — |

**Ruta crítica:** Fase 1A → Fase 3. La edición OOXML es el riesgo técnico real; la UI es
la parte predecible. Por eso **no se empieza por pantallas**.

**Total hasta beta privada:** 16–24 semanas (estimación revisada). La v0.1 decía 12–19
porque la Fase 1 no estaba separada en 1A/1B y su alcance real no se había medido.

---

## Fase 0 — Fundaciones · ✅ Cerrada

**Objetivo:** que cualquier línea de código futura tenga un lugar claro, se pruebe sola
y se despliegue igual en todas las máquinas.

### Entregables reales
- Monorepo con `apps/web`, `apps/api`, `packages/core`, `packages/api-client`, `scripts` e `infra`.
- `pyproject.toml` (uv) y `package.json` con versiones fijadas y lockfiles reproducibles.
- FastAPI con `/health/live`, `/health/ready`, `/system/info`, errores RFC 9457 y `request_id`.
- React 19 + Vite + TypeScript `strict` + Tailwind 4 con tokens; página de sistema con datos reales.
- `docker-compose.yml` con `api`, `web` y `office` (perfil `tools`, red `office_net` interna). **No hay servicio `worker`**: los jobs llegan en la Fase 2.
- CI: matriz Python 3.11/3.13, `ruff`, `mypy`, `pytest` con cobertura, aislamiento, licencias, frescura del cliente generado, tipos, lint, tests y build web, y job de contenedores.
- Job de contenedores: construye las tres imágenes, arranca LibreOffice aislado, levanta `api` y `web`, y verifica proxy `/api`, `x-request-id`, CSP, cabeceras y fallback SPA.
- `docs/limits.md`, `docs/privacy.md`, `.env.example`, `justfile` opcional y plantilla de PR.
- ADRs `0001` y `0003`–`0014` en `docs/adr/`, con 5 archivos individuales y el resto indexado.

### Criterios de salida y resultado
| Criterio | Resultado |
|---|---|
| CI en verde en Linux (backend 3.11/3.13, web, contenedores) | ✅ Run `47005055026` y `47005523417`: 4 jobs en `success` |
| Endpoint de error con RFC 9457 y `request_id` | ✅ Verificado por tests y en contenedor |
| `verify_isolation.py` detecta importaciones prohibidas | ✅ Test del propio guardián |
| Contenedores construidos y `api`/`web` comunicados | ✅ Proxy, CSP y SPA verificados en CI |
| LibreOffice arranca aislado | ✅ `docker compose --profile tools run --rm office --version` en CI |
| Conversión DOCX→PDF dentro del contenedor | ⏭️ **No forma parte de la Fase 0**; se traslada a 1B (D-15) |

### Desviaciones respecto a la v0.1 (documentadas, no ocultas)
- **Sin `worker`:** la Fase 0 no tiene jobs persistidos; llegan en la Fase 2. El compose usa `office` en perfil `tools` en lugar de un servicio `libreoffice` permanente.
- **`just dev` no existe:** el arranque es `uv run uvicorn …` y `npm run dev:web`. `just` es opcional y sus recetas equivalen a los comandos del README.
- **Sin conversión en Fase 0:** LibreOffice solo se comprueba que arranca aislado. Convertir es de 1B.
- **ADRs:** se llegó a `0014`, no a `0012`.

---

## Fase 1A — Núcleo DOCX (la fase decisiva)

**Objetivo:** demostrar, sin interfaz web, que se puede importar un contrato DOCX,
detectar sus campos y cláusulas, y generar una copia fiel con los valores cambiados.

> Si esta fase no alcanza sus criterios, **no se continúa**: se replantea el alcance
> (p. ej. solo DOCX con content controls) antes de invertir en UI.
>
> **Plan detallado, criterios AC-1…AC-14 y tareas T0–T17:** `docs/PHASE-1A-PLAN.md`.

### Entregables
1. `validation/file_guard.py`: magic bytes, tamaño, cifrado, macros, `.doc`/`.docm`.
2. `validation/ooxml_guard.py`: zip bomb, entradas, relaciones externas, parsing seguro con `lxml`.
3. `docx/package.py`: OPC; **rechazo** de cambios registrados (D-17) y documentos protegidos (D-18); inventario de `docProps`.
4. `docx/text_map.py`: mapa carácter → `(run, offset)`; `w:sdt`, `w:instrText`, tabulaciones y saltos.
5. `docx/structure.py`: párrafos, tablas anidadas, secciones, headers/footers y numeración.
6. `docx/clauses.py`: segmentación por estilos y numeración (D-20), con límites redefinibles.
7. `docx/anchor.py`: ancla híbrida —span de caracteres + XPath + cita + hash de párrafo— y resolución en cascada (D-10).
8. `detection/`: capas estructural y de reglas ES (fechas, importes, NIF/NIE/CIF, IBAN, teléfono, email, CP, direcciones) y fusión con confianza.
9. `generation/engine.py`: sustitución preservando `rPr`/`pPr`, atómica y determinista; verificación de hash del original.
10. `generation/metadata.py`: preservación íntegra de `docProps` (D-19).
11. `generation/diff.py`: resumen legible de cambios.
12. CLI interna (`python -m nexora_core.cli`) para analizar y generar sobre un archivo, con JSON estable, sin red.
13. Corpus de fixtures sintéticos (20–30 documentos), golden files y tests con `hypothesis`.

### Criterios de salida
- **Cero** modificaciones fuera de los rangos confirmados (texto y XML fuera de rango idénticos).
- Generación determinista: dos ejecuciones ⇒ mismo SHA-256; `docProps` preservado.
- Tablas, headers/footers, numeración y márgenes intactos en los golden files.
- Rechazo del 100 % del corpus malicioso (macros, zip bomb, cifrado, XXE) y de documentos con cambios registrados o protegidos.
- Segmentación de cláusulas con confianza y límites redefinibles.
- CLI `analyze`/`generate` funcional offline.
- Cobertura de `nexora_core` ≥ 85 %.
- **Pendiente (D-16):** 10 contratos reales anonimizados con estructura ≥ 95 %, recall estructural ≥ 90 % y recall de reglas ≥ 80 %. Bloquea H1, no el cierre técnico de 1A.

### Riesgos de la fase
- Runs partidos y content controls anidados (R-06) → presupuesto explícito de investigación; tests property-based.
- Reanclaje ambiguo (D-10) → nunca aplicar sin confirmación.
- Fidelidad de fuentes (R-04/R-05) → se aborda en 1B, no en 1A.

---

## Fase 1B — Render y PDF (diferida)

**Objetivo:** convertir el DOCX generado en PDF fiel y ofrecer la vista previa que la
web necesitará, con expectativas honestas.

**Requiere autorización separada** (D-15). No se inicia al cerrar 1A.

### Entregables
- `render/converter.py`: DOCX→PDF con LibreOffice headless, perfil temporal aislado, timeout y sin egress.
- Exportación PDF del DOCX generado, con verificación de páginas y fuentes y fallback claro a DOCX.
- Render de vista previa por hash, reutilizable por la Fase 3.
- Catálogo de limitaciones de render (fuentes no instaladas, firmas, formularios, cuadros de texto).
- Tests de conversión sobre el corpus DOCX de 1A.

### Criterios de salida
- Conversión correcta en ≥ 95 % del corpus DOCX de 1A; el resto con limitación reportada.
- Export PDF válido en ≥ 95 %; cuando falla, el usuario recibe el DOCX y una explicación.
- El PDF exportado conserva paginación y estructura en la práctica totalidad del corpus, con porcentaje real documentado.
- Ninguna afirmación de «idéntico al original».

### Riesgos de la fase
- Fuentes con licencia y empaquetado (R-04) → decisión pendiente antes de empezar.
- Diferencias de render entre versiones de LibreOffice → fijar versión en la imagen.

---

## Fase 2 — API y persistencia

**Objetivo:** exponer el núcleo como servicio con historial, trabajos asíncronos y aislamiento por usuario.

### Entregables
- Modelo de datos completo (`ARCHITECTURE.md` §8) con Alembic; IDs ULID; timestamps UTC.
- `templates`, `analyses`, `fields`, `clauses`, `documents`, `outputs` con campos de retención (`deleted_at`, TTL) y borrado lógico.
- Endpoints de §9.2 con paginación por cursor, filtrado por propietario y errores tipados.
- Subida multipart con límites en streaming (no cargar 25 MB en memoria dos veces).
- Worker de jobs: reclamo atómico, progreso, reintentos, timeout, limpieza de `tmp`.
- Almacén content-addressed con permisos de solo lectura para `originals/`.
- Autenticación **no incluida** (D-01): workspace local único con `owner_id = "local"`; la API escucha en `127.0.0.1` por defecto. El modelo deja `owner_id` listo para la etapa online.
- `audit_events` en operaciones sensibles (editar cláusula, generar, exportar, borrar).
- Suite de integración ejecutada contra **SQLite y PostgreSQL** en CI.
- Contract testing con `schemathesis`.
- Cliente TypeScript generado y publicado en `packages/api-client`.

### Criterios de salida
- Flujo completo por HTTP (subir → analizar → confirmar campos → generar → descargar) reproducible con `curl`/script.
- Ningún endpoint permite acceder a recursos de otro propietario (test cruzado, respuesta 404).
- Job interrumpido a mitad se recupera o falla limpio; no deja archivos huérfanos.
- La misma suite de integración pasa en SQLite y PostgreSQL.
- OpenAPI sin violaciones de esquema; cliente generado compila con `tsc --strict`.
- p95 de `GET /templates` < 150 ms con 1 000 plantillas.

### Riesgos de la fase
- Concurrencia SQLite API+worker (R-12) → WAL, `busy_timeout`, y separar escrituras en el worker.
- El motor PDF ya está decidido (D-02, ADR-0011). La **estrategia de fuentes** debe estar cerrada antes de 1B o, como muy tarde, de la Fase 4.

---

## Fase 3 — Web MVP (DOCX)

**Objetivo:** que una persona sin conocimientos técnicos complete el flujo entero en el navegador.

> La vista previa con render PDF requiere 1B. Hasta entonces, la UI puede trabajar con
> el diff de texto y una vista estructural del DOCX.

### Entregables
- **Dashboard:** acción primaria de importación, recientes, borradores, estados vacíos útiles.
- **Biblioteca de plantillas:** listado, búsqueda, detalle, versiones, archivar.
- **Importador:** drag & drop, límites visibles antes de subir, progreso por etapas, resultado del análisis con limitaciones.
- **Revisión de análisis:** campos agrupados por confianza; aceptar/editar/rechazar; añadir campo manual; definir cláusulas.
- **Editor:** formulario generado por tipo de campo; panel de cláusulas; validación en vivo; autosave con *optimistic locking*; recuperación local ante fallo de red.
- **Vista previa:** diff lateral + render PDF con marca de agua, zoom y navegación (si 1B está disponible).
- **Exportación DOCX:** job con progreso, descarga, historial.
- **Historial:** documentos con plantilla de origen, fecha, estado, descarga y borrado.
- **Aviso legal** persistente y checklist de revisión antes de exportar.
- Sistema visual completo (tokens, componentes accesibles, responsive, modo oscuro opcional).
- E2E Playwright del flujo crítico; axe sin violaciones críticas.

### Criterios de salida
- Un usuario externo (no técnico) completa importar → exportar sin ayuda en ≤ 10 minutos con un contrato de 5 páginas.
- Flujo E2E estable (3 ejecuciones consecutivas en CI sin *flakes*).
- Ninguna pantalla bloquea la UI durante un job; siempre hay estado, progreso y cancelación donde aplique.
- Accesibilidad: navegación completa por teclado, foco visible, contraste AA.
- Responsive verificado en 375 px, 768 px y 1440 px.
- Errores del backend traducidos a mensajes humanos accionables (sin códigos crudos).

### Riesgos de la fase
- Confusión del usuario ante demasiados candidatos (R-08) → jerarquía visual por confianza y sección “Revisar” separada.
- Expectativa legal (R-09) → lenguaje claro, sin promesas de validez.

---

## Fase 4 — Importación PDF y exportación completa

**Objetivo:** cumplir el requisito de importar PDF, con expectativas honestas. **DOCX sigue
siendo el único formato editable (D-03).** La **exportación** PDF se entrega en 1B; esta
fase se concentra en la importación y la experiencia completa.

### Entregables
- `pdf/extract.py`: palabras, líneas y cajas con coordenadas mediante `pdfplumber`; detección de PDF escaneado (sin capa de texto).
- `pdf/normalize.py`: PDF→DOCX vía LibreOffice, marcado `imported_from_pdf`, revisión visual obligatoria.
- Flujo de UI específico: aviso de conversión limitada, comparación lado a lado original/conversión, confirmación explícita.
- Vista previa PDF completa con `pdf.js` y caché por hash (la base de render llega de 1B).
- Catálogo de limitaciones ampliado (texto no editable, fuentes, firmas, formularios).
- Todo el acceso PDF detrás de `ports.PdfEngine` con implementación `pdfplumber` + `pypdf` (sin PyMuPDF, D-02).
- Tests de integración con PDFs reales: 1 página, 20 páginas, 100 páginas, escaneado, con formulario, cifrado.

### Criterios de salida
- PDF con texto seleccionable: conversión y análisis en < 90 s con limitaciones reportadas.
- PDF escaneado: mensaje claro, sin intento de procesamiento silencioso.
- PDF cifrado: rechazo con instrucciones.
- La calidad de la conversión PDF→DOCX se documenta con porcentaje real del corpus, sin prometer fidelidad.
- La UI nunca afirma que el resultado es “idéntico al original”.

### Riesgos de la fase
- Layout PDF→DOCX (R-03) → comunicación explícita y posibilidad de subir el DOCX original.
- Fuentes y render (R-04) → ya resueltos en 1B; si no, bloquean esta fase.

---

## Fase 5 — Endurecimiento y beta

**Objetivo:** convertir un producto que funciona en uno que resiste uso real y archivos hostiles.

### Entregables
- Revisión de seguridad completa: validación, autorización, CSRF, rate limiting, headers, cookies.
- Egress bloqueado y verificado (test que intenta salir y falla).
- Redacción de logs auditada; test que prohíbe contenido de documento en logs.
- Límites y mensajes definitivos (`docs/limits.md` alineado con la UI).
- Rendimiento: p95 análisis < 10 s (20 páginas), render < 6 s, export < 15 s; perfilado y optimización.
- Accesibilidad AA verificada; revisión con teclado y lector de pantalla en pantallas clave.
- Aviso legal y flujo de consentimiento revisados (sin lenguaje de certificación).
- Retención y borrado: purga de `tmp`, previews y documentos borrados; prueba de restauración de backup.
- Documentación de usuario breve (cómo importar, qué significa cada campo, qué hacer si falla).

### Criterios de salida
- 0 hallazgos críticos/altos en revisión de seguridad interna.
- Suite completa en verde: unitarias, integración, contrato, E2E, accesibilidad, licencias.
- Restauración desde backup probada con éxito (RPO/RTO documentados).
- 10 usuarios de beta completan el flujo sin incidencias bloqueantes.
- Ningún dato de documento aparece en logs, métricas ni respuestas de error.

### Riesgos de la fase
- Fuga por logs (R-13) → tests automáticos, no solo revisión manual.
- Alcance (R-14) → cualquier idea nueva va al backlog de “futuro”, no a esta fase.

---

## Fase 6 — Despliegue y operación

**Objetivo:** poner el producto online de forma repetible y observable.

### Entregables
- Dockerfiles multi-stage (web, api, worker) y `docker-compose.prod.yml` (o el destino de D-07).
- Reverse proxy con TLS, límites de subida y timeouts alineados con la API.
- Migraciones automáticas controladas en el arranque (con verificación previa).
- Backups diarios de BD y storage; retención definida; restauración documentada.
- Métricas y alertas mínimas (jobs fallidos, latencia, disco, salud de LibreOffice).
- Runbook: qué hacer si LibreOffice se bloquea, si el disco se llena, si un job se atasca.
- Entorno de staging con datos sintéticos; promoción a producción verificada.
- Beta privada con invitaciones y formulario de feedback.

### Criterios de salida
- Despliegue reproducible desde cero en < 30 minutos siguiendo el runbook.
- Rollback probado.
- Alertas disparan correctamente ante fallo simulado (LibreOffice caído, BD inaccesible).
- Primeros 20 usuarios de beta sin pérdida de datos.

---

## Backlog posterior (no comprometido)

Ordenado por valor/esfuerzo, **fuera** del alcance actual:

1. **OCR local** (Tesseract) para PDF escaneados, con consentimiento explícito y aviso de precisión.
2. **Relleno de formularios PDF (AcroForm)** y overlay posicional restringido.
3. **NER local** calibrado con corpus real y feedback del usuario.
4. **Versionado visual de documentos** (comparar dos generaciones).
5. **App de escritorio** con Tauri o PyInstaller reutilizando `nexora_core` (offline, SQLite local).
6. **PostgreSQL gestionado** y almacenamiento S3-compatible.
7. **Equipos y roles** (organizaciones, plantillas compartidas).
8. **Plantillas de la comunidad** con revisión y moderación.
9. **Exportación a otros formatos** (ODT, RTF) si hay demanda.
10. **Firma electrónica**: solo como integración con terceros, nunca implementada internamente (fuera del producto).

---

## Mapa de pruebas por fase

| Fase | Qué se prueba antes de cerrar |
|---|---|
| 0 | Healthchecks, errores RFC 9457, aislamiento de `core`, imágenes y arranque de contenedores, proxy/CSP/SPA |
| 1A | Golden files, determinismo, integridad fuera de rango, corpus malicioso, cambios registrados y protección, precisión de detección, anclas y cláusulas |
| 1B | Conversión DOCX→PDF, fidelidad de páginas y fuentes, exportación y fallback |
| 2 | Contrato OpenAPI, autorización cruzada, concurrencia de jobs, SQLite+PostgreSQL, cliente generado |
| 3 | Componentes, E2E completo, accesibilidad, responsive, recuperación de red/autosave |
| 4 | PDFs límite (escaneado, cifrado, 100 páginas), calidad de conversión, fallback de export |
| 5 | Seguridad, egress, redacción de logs, rendimiento p95, restauración de backup |
| 6 | Despliegue desde cero, rollback, alertas, staging → producción |

---

## Hitos de decisión (go/no-go)

| Hito | Cuándo | Pregunta | Si la respuesta es “no” |
|---|---|---|---|
| **H1** | Fin 1A (con corpus real) | ¿La fidelidad DOCX es suficiente para contratos reales? | Reducir alcance a plantillas con content controls; replantear promesa de producto |
| **H1b** | Fin 1B | ¿El render PDF y las fuentes cubren las necesidades de la web? | Diferir la vista previa PDF; exportar solo DOCX temporalmente |
| **H2** | Fin Fase 2 | ¿La API y los jobs soportan el flujo completo con historial? | Simplificar jobs; mantener modo local síncrono |
| **H3** | Fin Fase 3 | ¿Un no técnico completa el flujo solo? | Invertir en UX antes de añadir PDF |
| **H4** | Fin Fase 5 | ¿0 hallazgos críticos y 10 betas sin bloqueos? | Retrasar lanzamiento; no abrir al público |

> **H1** no puede celebrarse mientras AC-14 siga pendiente por falta de corpus (D-16).

---

## Estado y siguiente fase

**Fase 0:** cerrada el 2026-12-03. CI en verde en los runs `47005055026` y
`47005523417`; informes en `docs/PHASE-0-REPORT.md` y `docs/PHASE-0-FINAL-AUDIT.md`.

**Siguiente:** **Fase 1A**. El alcance está aprobado y el plan detallado vive en
`docs/PHASE-1A-PLAN.md`. La implementación (T0–T17) **no comienza** hasta recibir
autorización expresa; las dependencias (`python-docx`, `lxml`, `hypothesis`) tampoco se
instalan hasta entonces.

---

## Historial de cambios del roadmap

### v0.2 — 2026-12-03

- Fase 0 marcada como **cerrada** con los entregables reales y las desviaciones
  documentadas (sin `worker`, `office` en perfil `tools`, `just` opcional, ADRs hasta
  `0014`, sin conversión en Fase 0). Resuelve el hallazgo **F-12** de la auditoría.
- Fase 1 **dividida** en 1A (núcleo DOCX) y 1B (render y PDF) por **D-15**. Los
  criterios PDF salen de 1A; la conversión y la exportación pasan a 1B.
- Añadidos los criterios de rechazo de cambios registrados (**D-17**) y documentos
  protegidos (**D-18**), la preservación de `docProps` (**D-19**), la segmentación de
  cláusulas (**D-20**) y el ancla híbrida (**D-10**).
- AC-14 marcada como **pendiente** por falta de corpus (**D-16**); H1 queda
  condicionado a ese corpus.
- Fase 4 reducida a importación y experiencia completa: la exportación PDF ya se
  entrega en 1B.
- Añadido el hito **H1b** y renombrado H2 (antes «motor PDF», ya decidido en D-02).
- Total revisado de 12–19 a **16–24 semanas** por la separación 1A/1B y la medición
  real del alcance DOCX.

### v0.1 — 2026-12-02

- Versión inicial, aprobada junto con `ARCHITECTURE.md`.

---

*Fin del roadmap. Las decisiones D-01 a D-20 están registradas en `docs/DECISIONS.md`.
La implementación de la Fase 1A requiere autorización expresa.*
