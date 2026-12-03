# Registro de decisiones · NEXORA Contract

> **Versión:** 1.0 · **Fecha:** 2026-12-03 · **Estado:** vigente
>
> Este documento es el **índice normativo** de las decisiones del producto y de la
> técnica. No sustituye a `ARCHITECTURE.md` ni a las ADR: los resuelve y los enlaza.
> Una decisión cerrada solo cambia con otra decisión que la sustituya de forma
> explícita; las decisiones no se renumeran, no se borran y no se reescriben.

## Cómo se relaciona con el resto de la documentación

| Documento | Qué contiene | Autoridad |
|---|---|---|
| `docs/DECISIONS.md` (este) | Registro completo D-01…D-20, estado y resolución | Normativa sobre **qué** se decidió |
| `ARCHITECTURE.md` §21 | Tabla resumida de decisiones cerradas y abiertas | Vista de arquitectura |
| `docs/adr/` | ADR con contexto, alternativas y consecuencias | Detalle de las decisiones estructurales |
| `docs/PHASE-1A-PLAN.md` | Plan de ejecución de la Fase 1A | Aplicación de D-10 y D-15…D-20 |
| `ROADMAP.md` | Fases, entregables y criterios de salida | Planificación |

**Convención de identificadores:** `D-xx` es una decisión de producto/arquitectura;
`ADR-xx` es su desarrollo documental cuando aporta contexto propio. Un `D-xx` puede
tener ADR o no. Los identificadores `D-11` a `D-14` **no se abrieron nunca** y quedan
reservados: no se reutilizan para evitar referencias ambiguas.

---

## 1. Registro completo

### 1.1 Decisiones cerradas

| ID | Decisión | Resolución | Fecha | Detalle |
|---|---|---|---|---|
| D-01 | Modelo de acceso | Sin cuentas en el MVP; workspace local único; `owner_id` reservado | 2026-12-02 | `ADR-0013`, `ARCHITECTURE.md` §15.3 |
| D-02 | Motor PDF | Sin PyMuPDF; `pdfplumber` + `pypdf` (BSD) | 2026-12-02 | `ADR-0011` |
| D-03 | Importación PDF en v1 | DOCX editable; PDF = importación limitada + exportación; sin promesa de conversión perfecta | 2026-12-02 | `ADR-0004`, `ARCHITECTURE.md` §11 |
| D-06 | Idioma inicial | Español, con textos externalizados | 2026-12-02 | `ADR-0014` |
| — | Política de retención y privacidad | Retención por tipo, borrado en dos pasos, purga verificable, sin egress | 2026-12-02 | `docs/privacy.md`, `ADR-0012` |
| **D-10** | **Formato interno de `anchor`** | **Ancla híbrida (carácter + XPath + cita + hash de párrafo)** | **2026-12-03** | §2.1 |
| **D-15** | **Alcance de PDF en la Fase 1** | **Diferido a Fase 1B, con autorización separada** | **2026-12-03** | §2.2 |
| **D-16** | **Corpus de contratos reales** | **Se aportará después; AC-14 queda pendiente y no bloquea el código de 1A** | **2026-12-03** | §2.3 |
| **D-17** | **Cambios registrados** | **Rechazar el documento; nunca aceptarlos en silencio** | **2026-12-03** | §2.4 |
| **D-18** | **Documentos protegidos** | **Rechazar el documento; no intentar quitar la protección** | **2026-12-03** | §2.5 |
| **D-19** | **Metadatos `docProps`** | **Preservar; no limpiar automáticamente** | **2026-12-03** | §2.6 |
| **D-20** | **Segmentación de cláusulas** | **Incluida en la Fase 1A** | **2026-12-03** | §2.7 |

### 1.2 Decisiones abiertas

| ID | Decisión | Estado | Bloquea |
|---|---|---|---|
| D-04 | Cifrado en reposo | Abierta; recomendación (a) disco cifrado en MVP | Fase 2 |
| D-05 | Multiusuario y organizaciones | Abierta; recomendación (a) un usuario, con `owner_id` presente | Etapa online |
| D-07 | Destino de despliegue | Abierta; recomendación (a) VPS + Compose | Fase 6 |
| D-08 | OCR | Abierta; recomendación (a) Tesseract local con consentimiento | Fase futura |
| D-09 | Gracia tras borrado | Implementada como 30 días por defecto; **falta confirmación explícita** | Fase 2 |
| — | Dominio definitivo de las URLs de error | Abierta; se usa `https://nexora.app/errors/…` de forma provisional | Sin bloqueo |
| — | Estrategia de fuentes para PDF (licencia y empaquetado) | Abierta; se decide en Fase 1B o 4 | 1B / Fase 4 |

---

## 2. Decisiones aprobadas el 2026-12-03

Las siete decisiones siguientes fueron aprobadas expresamente por el responsable
del producto para cerrar la documentación de la Fase 0 y preparar la Fase 1A.

### 2.1 D-10 · Ancla híbrida para localizar texto

**Contexto.** Un campo o una cláusula necesita una referencia estable a una posición
del documento. Los índices de carácter son exactos para editar pero frágiles: si el
documento se reanaliza o se regenera, los desplazamientos cambian. Un XPath OOXML
sobrevive mejor a los cambios de texto, pero no dice qué caracteres editar ni detecta
que el contenido cambió.

**Decisión.** El `anchor` guarda **cuatro** datos y se resuelve en cascada:

| Campo | Contenido | Para qué |
|---|---|---|
| `char_span` | `start`/`end` sobre el mapa de caracteres del párrafo | Editar sin ambigüedad |
| `xpath` | Ruta al párrafo y a los runs en el XML | Reencontrar la posición tras reanalizar |
| `quote` | Texto original normalizado (espacios colapsados) | Comprobar que sigue siendo el mismo texto |
| `paragraph_hash` | SHA-256 del texto normalizado + identificador de estilo | Detectar deriva del párrafo |

**Regla de resolución.**

1. Si coinciden `xpath` + `quote` + `paragraph_hash`, el ancla es válida y se edita.
2. Si el `xpath` ya no existe pero `quote` aparece **una sola vez** en el documento y
   el hash del párrafo coincide, se reancla y se registra el cambio.
3. Si el hash no coincide pero `quote` es única, se reancla **marcando el ancla como
   revisada**; el usuario debe confirmar antes de aplicar.
4. Si `quote` es ambigua o no aparece, el ancla queda inválida: se presenta el campo
   como «no localizado» y **nunca** se aplica un cambio automático.

**Consecuencias.** El ancla es más grande que un índice simple; el modelo debe
versionarse si cambia (`anchor_version`). Se aplica igual a campos y a cláusulas.
Ningún reanclaje ambiguo modifica el documento sin confirmación (RN-01, RN-02).

### 2.2 D-15 · PDF diferido a la Fase 1B

**Contexto.** La Fase 1 original mezclaba el núcleo DOCX con el render a PDF. El
render depende de LibreOffice, de fuentes con licencia y de tolerancias de fidelidad
que no condicionan la edición quirúrgica.

**Decisión.** La Fase 1 se divide:

- **1A — Núcleo DOCX:** validación, análisis, detección, anclas, generación y CLI.
  **No** invoca LibreOffice, **no** convierte a PDF y **no** genera vistas previas.
- **1B — Render y PDF:** conversión DOCX→PDF, verificación de fidelidad, fuentes y
  exportación PDF. Requiere **autorización separada**.

**Consecuencias.** El puerto `PdfEngine` y el servicio `office` del compose se
mantienen tal cual, sin uso en 1A. El criterio de conversión a PDF sale de los
criterios de 1A y pasa a 1B. `ROADMAP.md` y `docs/PHASE-1A-PLAN.md` reflejan la
división. No se adelanta ninguna dependencia de render.

### 2.3 D-16 · Corpus real aportado más adelante

**Contexto.** AC-14 exige medir precisión sobre 10 contratos reales anonimizados. Ese
corpus todavía no existe y no puede fabricarse de forma honesta.

**Decisión.** El corpus se aportará **posteriormente**. Mientras tanto:

- AC-14 queda **pendiente** y **no bloquea** la implementación ni el cierre técnico
  de 1A; sí bloquea el hito **H1** (go/no-go de fidelidad real) y cualquier promesa
  pública de precisión.
- 1A se valida con corpus sintético y fixtures versionados, etiquetados como tales.
- Las métricas sobre corpus real se reportarán con el corpus que se reciba, sin
  extrapolar y sin presentar resultados sintéticos como reales.

**Consecuencias.** El informe de 1A distinguirá siempre «fixtures» de «corpus real».
No se declara validada la precisión en contratos reales hasta disponer de ellos.

### 2.4 D-17 · Rechazar documentos con cambios registrados

**Contexto.** Con cambios registrados (`w:ins`/`w:del`, movimientos) el texto visible
no coincide con el texto almacenado. El mapa de caracteres y las anclas se vuelven
ambiguos, y aceptar los cambios automáticamente alteraría el documento sin
autorización.

**Decisión.** Se **rechaza** el documento si contiene cambios registrados o si el
control de cambios está activado en la configuración del documento. El mensaje pide
al usuario que acepte o rechace los cambios en Word y vuelva a subirlo.

- Código de error propuesto: `TRACKED_CHANGES_PRESENT` (se añadirá al catálogo en 1A,
  con HTTP 422 y mensaje humano).
- **No** se aceptan, rechazan ni ocultan cambios de forma automática.
- Los **comentarios** (`w:comment`) no son cambios registrados: se conservan y se
  listan como limitación.

**Consecuencias.** Se rechazan contratos reales que aún tengan cambios sin aceptar;
es preferible a generar un documento con texto ambiguo. Se elimina la contradicción
de `ARCHITECTURE.md` §10.3, que conservaba «control de cambios» como caso permitido.

### 2.5 D-18 · Rechazar documentos protegidos

**Contexto.** Un documento con protección de edición (`w:documentProtection`) o con
contraseña de apertura no se puede analizar y editar con garantías. Intentar quitar
la protección es una modificación no autorizada del original.

**Decisión.** Se **rechaza** el documento con un mensaje que explica cómo quitar la
protección. No se intenta desproteger, ni siquiera cuando la contraseña es vacía o la
protección es solo de «solo lectura recomendada».

- Código de error propuesto: `DOCUMENT_PROTECTED` (HTTP 422).
- El cifrado de archivo sigue usando `FILE_ENCRYPTED`.
- La detección ocurre en la capa de inspección del paquete OPC, antes de analizar.

**Consecuencias.** Algunos documentos legales protegidos quedan fuera hasta que el
usuario los desproteja de forma explícita. Se documenta en `docs/limits.md`.

### 2.6 D-19 · Preservar los metadatos `docProps`

**Contexto.** La generación copia el paquete OPC y sustituye texto. Limpiar
automáticamente autor, empresa o propiedades personalizadas cambia el documento sin
que el usuario lo haya pedido y puede destruir información que el contrato necesita.

**Decisión.** Se **preservan** las partes `docProps/core.xml`, `docProps/app.xml` y
`docProps/custom.xml`, incluidas las propiedades personalizadas. En concreto:

- No se vacían autor, empresa, título, asunto, palabras clave ni categoría.
- No se eliminan propiedades personalizadas, aunque no se comprendan.
- **No se escribe ningún valor dependiente del reloj**: se conservan las fechas del
  original y, si faltan, se dejan ausentes. Así el resultado sigue siendo
  determinista sin inventar marcas de tiempo.
- Cualquier limpieza de metadatos será una **acción explícita y separada**, nunca un
  efecto secundario de generar.

**Consecuencias.** Se sustituye el paso «limpiar metadatos opcionales» de
`ARCHITECTURE.md` §10.1 y se precisa §10.4. `docs/privacy.md` debe declarar que los
metadatos del original se conservan. Los tests comprueban la igualdad de `docProps`
entre original y salida.

### 2.7 D-20 · Incluir segmentación de cláusulas en 1A

**Contexto.** El producto promete editar cláusulas, no solo campos. Dejar la
segmentación para más adelante obligaría a rediseñar el análisis y las anclas.

**Decisión.** La Fase 1A incluye `docx/clauses.py` y la segmentación por:

1. estilos de encabezado (`Heading 1..9`, `Título`);
2. patrones de numeración (`CLÁUSULA PRIMERA`, `ARTÍCULO`, `1.`, `1.1`, `1.2.3`);
3. mayúsculas sostenidas y espaciado consistente como señales de apoyo.

Cada cláusula guarda rango, extracto, confianza y estilo detectado. El usuario puede
**redefinir los límites manualmente**; el sistema nunca propone ni reescribe texto.

**Consecuencias.** Añade trabajo y pruebas a 1A (fixtures con numeración multinivel y
cláusulas sin estilo). Sin detección automática de texto nuevo (RN-02, ADR-0008).

---

## 3. Trazabilidad de las decisiones con la Fase 1A

| Decisión | Dónde se aplica en 1A | Criterio de aceptación |
|---|---|---|
| D-10 | `docx/anchor.py`, reanclaje tras reanálisis | AC-11 |
| D-15 | Alcance: sin PDF ni LibreOffice | AC-13 (CLI solo DOCX) |
| D-16 | Informe distingue fixtures y corpus real | AC-14 (pendiente) |
| D-17 | `docx/package.py` + código de error | AC-3 |
| D-18 | `docx/package.py` + código de error | AC-3 |
| D-19 | `generation/metadata.py` | AC-10 |
| D-20 | `docx/clauses.py` | AC-7 |

---

*Fin del registro. Las decisiones D-04, D-05, D-07, D-08 y D-09 siguen abiertas y se
resolverán en la fase que indica la tabla §1.2.*
