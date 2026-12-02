# NEXORA Contract — Roadmap de Desarrollo

> **Versión:** 0.1 · **Fecha:** 2026-12-02 · **Estado:** pendiente de aprobación
> Acompaña a `ARCHITECTURE.md`. Las duraciones son rangos para **un desarrollador a tiempo completo**; se ajustan si hay más personas.
> **Regla del roadmap:** no se abre una fase hasta que la anterior cumple sus criterios de salida. No se acumula deuda de pruebas entre fases.

---

## Vista general

| Fase | Nombre | Duración | Resultado verificable |
|---|---|---|---|
| 0 | Fundaciones | 1–2 sem | Repo, CI, esqueleto, contrato OpenAPI, Docker con LibreOffice |
| 1 | Núcleo DOCX (el corazón) | 3–4 sem | Importar → detectar → generar un DOCX fiel, sin web |
| 2 | API y persistencia | 2–3 sem | Plantillas, análisis, campos, documentos y jobs por HTTP |
| 3 | Web MVP (DOCX) | 3–4 sem | Flujo completo en navegador: importar → editar → previsualizar → exportar DOCX |
| 4 | PDF y exportación completa | 2–3 sem | Importación PDF asistida, export PDF y preview fiel |
| 5 | Endurecimiento y beta | 2–3 sem | Seguridad, accesibilidad, rendimiento, límites, aviso legal |
| 6 | Despliegue y operación | 1–2 sem | Entorno productivo, backups, monitorización, beta privada |
| — | Futuro (fuera de este roadmap) | — | OCR, escritorio (Tauri), equipos, Postgres gestionado, firma |

**Ruta crítica:** Fase 1 → Fase 3. La detección y la edición OOXML son el riesgo técnico real; la UI es la parte predecible. Por eso **no se empieza por pantallas**.

**Total hasta beta privada:** 12–19 semanas.

---

## Fase 0 — Fundaciones

**Objetivo:** que cualquier línea de código futura tenga un lugar claro, se pruebe sola y se despliegue igual en todas las máquinas.

### Entregables
- Monorepo con la estructura de `ARCHITECTURE.md` §7 (`apps/web`, `apps/api`, `packages/core`, `packages/api-client`).
- `pyproject.toml` (uv) y `package.json` con versiones fijadas y lockfiles.
- Esqueleto FastAPI con `/health/live`, `/health/ready`, manejo de errores RFC 9457 y `request_id`.
- Esqueleto React + Vite + TS `strict` + Tailwind con tokens de diseño y layout base.
- `docker-compose.yml`: `api`, `worker`, `web`, `libreoffice` (red interna, sin egress), volúmenes de `storage/`.
- CI: `ruff`, `mypy`, `pytest`, `tsc`, ESLint, `vitest`, `verify_isolation.py`, escaneo de licencias.
- `docs/limits.md`, `.env.example`, `justfile`, plantilla de PR.
- ADRs 0001–0012 volcadas desde `ARCHITECTURE.md`.

### Criterios de salida
- `just dev` levanta API + web en local con un solo comando.
- CI en verde en un commit vacío de funcionalidad.
- Un endpoint de prueba devuelve un error con formato RFC 9457 y `request_id`.
- `verify_isolation.py` detecta correctamente una importación prohibida en `core` (test del propio guardián).
- LibreOffice convierte un DOCX de prueba a PDF **dentro del contenedor** y el test lo verifica.

### Riesgos de la fase
- Configurar LibreOffice headless en Windows (dev) y Linux (CI) de forma consistente → documentar la ruta y usar contenedor para CI.

---

## Fase 1 — Núcleo DOCX (la fase decisiva)

**Objetivo:** demostrar, sin interfaz web, que se puede importar un contrato real, detectar sus campos y generar una copia fiel con los valores cambiados.

> Si esta fase no alcanza sus criterios, **no se continúa**: se replantea el alcance (p. ej. solo DOCX con content controls) antes de invertir en UI.

### Entregables
1. `validation/file_guard.py`: magic bytes, tamaño, cifrado, macros, `.doc`/`.docm`.
2. `validation/ooxml_guard.py`: zip bomb, entradas, relaciones externas, parsing seguro con lxml.
3. `docx/package.py`: abrir/inspeccionar OPC; detectar cambios registrados, objetos incrustados, cuadros de texto.
4. `docx/text_map.py`: mapa carácter → `(run, offset)`; manejo de `w:sdt`, `w:instrText`, tabulaciones y saltos.
5. `docx/structure.py`: párrafos, tablas, secciones, headers/footers, numeración.
6. `docx/clauses.py`: segmentación por estilos y patrones de numeración.
7. `detection/`: capas estructural, reglas ES (fechas, importes, NIF/NIE/CIF, IBAN, teléfono, email, CP, direcciones) y fusión con confianza.
8. `generation/engine.py`: sustitución preservando `rPr`, atómica, determinista; verificación de hash del original.
9. `generation/diff.py`: resumen legible de cambios.
10. `render/converter.py`: DOCX→PDF con LibreOffice (perfil aislado, timeout).
11. CLI interna (`python -m nexora_core.cli`) para ejecutar el pipeline sobre un archivo y volcar un JSON de análisis — permite probar sin web.
12. Corpus de fixtures (20–30 documentos) + golden files + tests con `hypothesis`.

### Criterios de salida
- 10 contratos reales anonimizados: análisis correcto de estructura en ≥ 95 %; detección con ≥ 90 % recall en campos estructurales y ≥ 80 % en reglas.
- **Cero** modificaciones fuera de los rangos confirmados (verificado por test de integridad: texto y XML fuera de rango idénticos).
- Generación determinista: dos ejecuciones ⇒ mismo SHA-256.
- Tablas, headers/footers, numeración y márgenes intactos en los golden files.
- Rechazo del 100 % del corpus malicioso (macros, zip bomb, cifrado, XXE).
- Conversión a PDF correcta para ≥ 95 % del corpus; limitaciones reportadas en el resto.
- Cobertura de `core` ≥ 85 %.

### Riesgos de la fase
- Runs partidos y content controls anidados (R-06) → presupuesto explícito de investigación; tests property-based.
- Fidelidad de fuentes (R-04/R-05) → fijar familias con licencia libre desde el inicio.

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
- Decisión de licencia PDF (R-01) **debe estar tomada** al cerrar esta fase si se va a implementar `pdf/` en la Fase 4.

---

## Fase 3 — Web MVP (DOCX)

**Objetivo:** que una persona sin conocimientos técnicos complete el flujo entero en el navegador.

### Entregables
- **Dashboard:** acción primaria de importación, recientes, borradores, estados vacíos útiles.
- **Biblioteca de plantillas:** listado, búsqueda, detalle, versiones, archivar.
- **Importador:** drag & drop, límites visibles antes de subir, progreso por etapas, resultado del análisis con limitaciones.
- **Revisión de análisis:** campos agrupados por confianza; aceptar/editar/rechazar; añadir campo manual; definir cláusulas.
- **Editor:** formulario generado por tipo de campo; panel de cláusulas; validación en vivo; autosave con *optimistic locking*; recuperación local ante fallo de red.
- **Vista previa:** diff lateral + render PDF con marca de agua, zoom y navegación.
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

## Fase 4 — PDF y exportación completa

**Objetivo:** cumplir el requisito de importar PDF y exportar PDF, con expectativas honestas. **DOCX sigue siendo el único formato editable (D-03).**

### Entregables
- `pdf/extract.py`: palabras, líneas y cajas con coordenadas mediante `pdfplumber`; detección de PDF escaneado (sin capa de texto).
- `pdf/normalize.py`: PDF→DOCX vía LibreOffice, marcado `imported_from_pdf`, revisión visual obligatoria.
- Flujo de UI específico: aviso de conversión limitada, comparación lado a lado original/conversión, confirmación explícita.
- Exportación PDF desde el DOCX generado: job, verificación de páginas y fuentes, fallback claro a DOCX.
- Vista previa PDF completa con `pdf.js` y caché por hash.
- Catálogo de limitaciones ampliado (texto no editable, fuentes, firmas, formularios).
- Todo el acceso PDF detrás de `ports.PdfEngine` con implementación `pdfplumber` + `pypdf` (sin PyMuPDF, D-02).
- Tests de integración con PDFs reales: 1 página, 20 páginas, 100 páginas, escaneado, con formulario, cifrado.

### Criterios de salida
- PDF con texto seleccionable: conversión y análisis en < 90 s con limitaciones reportadas.
- PDF escaneado: mensaje claro, sin intento de procesamiento silencioso.
- Export PDF válido en ≥ 95 % del corpus; cuando falla, el usuario recibe el DOCX y una explicación.
- El PDF exportado conserva paginación y estructura del DOCX en la práctica totalidad del corpus probado (documentado con porcentaje real, no prometido).
- La UI nunca afirma que el resultado es “idéntico al original”.

### Riesgos de la fase
- Layout PDF→DOCX (R-03) → comunicación explícita y posibilidad de subir el DOCX original.
- Licencia (R-01) → bloqueante si no se resolvió en Fase 2.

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
| 0 | Healthchecks, errores RFC 9457, aislamiento de `core`, conversión LibreOffice en contenedor |
| 1 | Golden files, determinismo, integridad fuera de rango, corpus malicioso, precisión de detección, PDF render |
| 2 | Contrato OpenAPI, autorización cruzada, concurrencia de jobs, SQLite+PostgreSQL, cliente generado |
| 3 | Componentes, E2E completo, accesibilidad, responsive, recuperación de red/autosave |
| 4 | PDFs límite (escaneado, cifrado, 100 páginas), calidad de conversión, fallback de export |
| 5 | Seguridad, egress, redacción de logs, rendimiento p95, restauración de backup |
| 6 | Despliegue desde cero, rollback, alertas, staging → producción |

---

## Hitos de decisión (go/no-go)

| Hito | Cuándo | Pregunta | Si la respuesta es “no” |
|---|---|---|---|
| **H1** | Fin Fase 1 | ¿La fidelidad DOCX es suficiente para contratos reales? | Reducir alcance a plantillas con content controls; replantear promesa de producto |
| **H2** | Fin Fase 2 | ¿El motor PDF BSD (`pdfplumber`+`pypdf`) cubre extracción y exportación sin pérdidas inaceptables? | Mantener DOCX como único importador y reducir PDF a exportación |
| **H3** | Fin Fase 3 | ¿Un no técnico completa el flujo solo? | Invertir en UX antes de añadir PDF |
| **H4** | Fin Fase 5 | ¿0 hallazgos críticos y 10 betas sin bloqueos? | Retrasar lanzamiento; no abrir al público |

---

## Primera fase recomendada

**Fase 1 (Núcleo DOCX), precedida por una Fase 0 de 1–2 semanas.**

Motivo: el valor del producto depende de una sola promesa — *generar un documento fiel sin romper el original*. Eso se demuestra con código y un corpus, no con pantallas. Si la edición OOXML falla, ningún dashboard lo salva; si funciona, la web es trabajo conocido y de bajo riesgo.

**Primer entregable concreto de la Fase 0:** repositorio con CI, contenedor con LibreOffice y `/health` funcionando. **Primer entregable de la Fase 1:** un comando que, dado un DOCX y un JSON de valores, produce un DOCX nuevo, fiel y con hash verificado.

---

*Fin del roadmap. Requiere aprobación de `ARCHITECTURE.md`, de las decisiones D-01 a D-10 y del alcance de la Fase 1 antes de iniciar la implementación.*
