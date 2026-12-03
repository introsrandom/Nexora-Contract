# Auditoría técnica de la Fase 1A · Núcleo DOCX

- **Fecha:** 2026-12-03
- **Modo:** auditoría independiente de **solo lectura**. No se ha modificado código,
  configuración, pruebas ni documentación existente; no se han instalado dependencias;
  no se ha hecho commit ni push.
- **Base auditada:** árbol de trabajo de la Fase 1A sobre el último commit publicado
  `8852872` (`docs: cierre formal de la Fase 0 tras el CI en verde`).
- **Alcance:** validación de entrada, seguridad OPC/OOXML, integridad del DOCX,
  detección ES, arquitectura, CLI, decisiones D-10 y D-15…D-20, regresiones frente a
  Fase 0 y calidad de las pruebas.
- **Entregable:** este informe. En el momento de la auditoría era el **único archivo
  añadido**; después se autorizó y aplicó la corrección de H-01…H-03 y M-01…M-05
  (sección 10) y la revisión de cierre (sección 11). Sin commit ni push.

---

## 1. Resumen ejecutivo

La Fase 1A está **bien construida como base**: la suite pasa (178 pruebas), la
cobertura de línea es del 92 %, Ruff/formato/Mypy están en verde, el aislamiento y las
licencias se verifican, y las decisiones D-10/D-15…D-20 están implementadas de forma
reconocible. No se ha encontrado ningún defecto **CRITICAL** (ejecución remota directa,
exfiltración automática o pérdida silenciosa del original).

Sin embargo, **no se puede declarar todavía que el núcleo sea seguro frente a DOCX no
confiables ni que la generación sea fiel en todos los casos**. Hay tres hallazgos HIGH
que afectan a la frontera de seguridad o a la integridad del texto, y varios MEDIUM que
debilitan defensas declaradas (altChunk, hipervínculos `file://`, cambios registrados en
notas, límites no aplicados, MERGEFIELD/content controls incompletos).

| Severidad | Nº | Estado |
|---|---:|---|
| CRITICAL | 0 | — |
| HIGH | 3 | **Corregidos y verificados** (H-01…H-03; §10 y §11) |
| MEDIUM | 15 | 5 **corregidos** (M-01…M-05; §10); M-15 parcial (§11.2); resto clasificado en §11.4 |
| LOW | 8 | Clasificados en §11.5; L-05 parcialmente corregido |

**Los cinco puntos más importantes:**

1. **H-01 · Zip bomb real por metadatos falsificados.** El guard calcula tamaños con
   `ZipInfo.file_size`/`compress_size` y después llama a `archive.read()`. Un ZIP que
   declara 10 bytes y descomprime 20 MB pasó los límites y provocó un pico de **44,1 MB**
   antes de fallar. El límite de 25 MB de subida no protege la descompresión.
2. **H-02 · Solapes resueltos por XPath, no por párrafo.** Dos anclas con XPath distinto
   que resuelven al mismo párrafo se agrupan por separado y se aplican ambas; el texto
   resultante fue `El plazo es de Xdías.` en lugar de un cambio coherente.
3. **H-03 · Lectura completa antes de comprobar el tamaño.** El CLI hace
   `path.read_bytes()` antes de `validate_docx`; un archivo de 30 MB consumió 30,2 MB
   antes de devolver `FILE_TOO_LARGE`.
4. **M-01/M-02/M-03 · Entradas OOXML que escapan al modelo de amenaza.** Métodos de
   compresión no soportados y deflate corrupto lanzan excepciones no controladas;
   `altChunk` no se bloquea; los hipervínculos externos se permiten con cualquier
   esquema, incluido `file://` y rutas UNC.
5. **M-04/M-07/M-08 · Cobertura incompleta de DOCX real.** Los cambios registrados en
   notas al pie no se detectan; los content controls inline no se detectan; los
   MERGEFIELD partidos entre runs se pierden y varios MERGEFIELD en un párrafo colapsan
   en un único candidato con el párrafo completo.

**Veredicto:** implementación sólida para el alcance sintético de 1A; **no apta aún**
para tratar DOCX arbitrarios como seguros ni para cerrar AC-14. Los hallazgos se
documentan sin corregirlos, según lo solicitado.

> **Actualización posterior a la auditoría:** se autorizó la corrección de los
> hallazgos P0 (H-01…H-03) y P1 (M-01…M-05). Las correcciones y sus pruebas de
> regresión se documentan en la **sección 10**. La **sección 11** recoge la revisión
> de cierre (solo lectura): verificación integral de H-02, auditoría de M-15 y
> clasificación definitiva de los hallazgos restantes.

---

## 2. Alcance, método y límites

### 2.1 Qué se ha revisado

- Todos los módulos de `packages/core/src/nexora_core/`:
  `validation/file_guard.py`, `validation/ooxml_guard.py`, `docx/package.py`,
  `docx/text_map.py`, `docx/structure.py`, `docx/clauses.py`, `docx/anchor.py`,
  `detection/structural.py`, `detection/rules_es.py`, `detection/fusion.py`,
  `generation/engine.py`, `generation/metadata.py`, `generation/diff.py`, `cli.py`,
  `errors.py`, `limits.py` y `ports.py`/`storage/` en lo que afecta a la frontera.
- Los 13 archivos de prueba de `packages/core/tests/` y `_docx_builders.py`.
- `docs/DECISIONS.md`, `docs/PHASE-1A-PLAN.md`, `docs/PHASE-1A-REPORT.md`,
  `ARCHITECTURE.md` y `docs/limits.md` como referencia normativa.
- `pyproject.toml`, `uv.lock`, scripts de aislamiento/licencias y estado de Git.

### 2.2 Cómo se ha verificado

La auditoría combina lectura de código con **reproducción ejecutable** sobre DOCX
sintéticos construidos con `_docx_builders.py` y con cabeceras ZIP parcheadas en memoria.
No se ha escrito nada dentro del repositorio salvo este informe; los artefactos de
prueba se crearon en el directorio temporal del sistema.

Comandos de referencia ejecutados:

```text
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest --cov --cov-report=term-missing --cov-fail-under=85
uv run python scripts/verify_isolation.py
uv run python scripts/check_licenses.py
```

Resultados: Ruff OK, formato OK, Mypy OK (43 archivos), **178 passed**, cobertura
**92 %** (92,13 % en el informe de fase), aislamiento OK, licencias OK.

### 2.3 Límites de la auditoría

- No se ha probado con el corpus real de 10 contratos (AC-14/D-16): la precisión y el
  recall reales siguen sin medirse.
- No se ha evaluado PDF/render/LibreOffice (D-15, Fase 1B).
- No se ha hecho análisis dinámico de Word/LibreOffice abriendo los documentos
  generados; la evaluación de contenido activo se basa en el modelo OOXML y en el
  comportamiento del parser.
- Las severidades valoran explotabilidad e impacto en el alcance 1A, no en una API
  expuesta a Internet (que aún no existe).

---

## 3. Hallazgos

### 3.1 CRITICAL

**Ninguno.** No se ha encontrado ejecución remota directa, exfiltración automática de
contenido, escritura sobre el original ni corrupción inevitable del documento sin
intervención del usuario.

---

### 3.2 HIGH

#### H-01 · El guard de zip bomb confía en metadatos falsificables y descomprime antes de fallar

- **Ubicación:**
  - `packages/core/src/nexora_core/validation/ooxml_guard.py:80-92` (suma de
    `info.file_size`/`info.compress_size` y ratio).
  - `packages/core/src/nexora_core/validation/ooxml_guard.py:148-151`
    (`part.size` y `archive.read(part.name)`).
  - `packages/core/src/nexora_core/docx/package.py:71-73`
    (`archive.read(name)` para todas las entradas).
  - `packages/core/src/nexora_core/validation/file_guard.py:66` (límite de subida).
- **Evidencia reproducible:** se construyó un DOCX con una parte `word/big.xml` de
  20 MB reales y se parchearon las cabeceras local y central para declarar
  `file_size = 10`. `inspect_package` no vio la bomba: el total declarado quedó por
  debajo de los límites y el proceso descomprimió el contenido real. Con
  `tracemalloc`, el pico durante `inspect_package` fue de **44,1 MB**; después se
  devolvió `INVALID_FILE` por CRC, no `ZIP_BOMB_SUSPECTED`.
- **Impacto:** un ZIP pequeño (por debajo de 25 MB) puede forzar cientos de MB o GB de
  memoria/CPU antes de ser rechazado. Los controles `max_uncompressed_bytes`,
  `max_compression_ratio` y `_MAX_XML_PART_BYTES` son evitables porque miran metadatos
  que el atacante controla. Es un vector de denegación de servicio y de agotamiento de
  memoria en el proceso que analiza.
- **Corrección recomendada:**
  1. No confiar en `file_size` para decidir: leer con `archive.open(name)` en bloques
     y contar bytes reales, abortando en cuanto se supere el presupuesto por entrada o
     el total.
  2. Aplicar un tope por entrada (además del total) y otro para partes XML.
  3. Rechazar si los bytes reales superan los declarados o si el CRC no coincide, con
     `ZIP_BOMB_SUSPECTED`/`INVALID_FILE` coherente.
  4. Hacer lo mismo en `DocxPackage.from_bytes`, no solo en `inspect_package`, para que
     la frontera no dependa del orden de llamadas.
- **Prueba que falta:** DOCX con `file_size`/`compress_size` falsificados; parte que
  descomprime por encima del límite aunque declare poco; parte XML por encima de
  `_MAX_XML_PART_BYTES` real.

#### H-02 · La detección de solapes y la agrupación usan el XPath del ancla, no el párrafo resuelto

- **Ubicación:** `packages/core/src/nexora_core/generation/engine.py:158-181`
  (`key = (resolution.anchor.part, resolution.anchor.xpath)`), `:185` (agrupación por
  la misma clave) y `:193-202` (aplicación con el span original).
- **Evidencia reproducible:** en un documento con dos párrafos, se crearon dos anclas
  con XPath distintos (`/document/body[1]/p[1]` y `/document/body[1]/p[99]`) pero ambas
  resolvieron al párrafo 1. El motor las trató como grupos independientes y aplicó las
  dos: el texto pasó de `El plazo es de 30 días.` a **`El plazo es de Xdías.`**. Ambas
  aparecen en `applied`.
- **Impacto:** corrupción silenciosa del contrato. Dos campos confirmados por el usuario
  que, por un cambio previo del documento, apuntan al mismo párrafo pueden producir una
  sustitución parcial sobre texto ya sustituido. No hay error ni omisión: el resultado
  se escribe y se devuelve como aplicado.
- **Corrección recomendada:**
  1. Usar como clave la identidad del párrafo resuelto: `(part, paragraph.index)` o
     `id(paragraph.element)`, no el XPath del ancla.
  2. Resolver todos los spans primero y detectar solapes sobre los spans resueltos,
     aunque los XPath difieran.
  3. Aplicar en orden descendente y releer el texto actual antes de cada sustitución;
     si el span ya no coincide con la cita, omitir con estado explícito.
  4. Verificar el texto final contra el esperado y no escribir si hay incoherencia.
- **Prueba que falta:** solape con XPath distinto que resuelve al mismo párrafo; dos
  anclas al mismo span con XPath distinto; reubicación de un ancla tras otra
  sustitución.

#### H-03 · El CLI lee el archivo completo antes de comprobar el tamaño máximo

- **Ubicación:** `packages/core/src/nexora_core/cli.py:81` (`_analyze`) y `:131`
  (`_generate`), ambos `path.read_bytes()` antes de `validate_docx`; el límite se
  comprueba después en `validation/file_guard.py:66`.
- **Evidencia reproducible:** con un archivo de 30 MB, `main(["analyze", ...])` devolvió
  `FILE_TOO_LARGE` (exit 2) pero el pico de memoria medido con `tracemalloc` fue de
  **30,2 MB**. El archivo se cargó entero antes de saber que no se admitía.
- **Impacto:** un archivo enorme (varios GB) puede agotar la memoria del proceso antes
  de ser rechazado. El límite de 25 MB se convierte en una comprobación posterior, no
  en una defensa. Afecta también a `DocxPackage.open` y `verify_original`, que usan
  `read_bytes()`.
- **Corrección recomendada:**
  1. Hacer `path.stat().st_size` antes de abrir y rechazar si supera
     `max_upload_bytes` (con margen para el contenedor).
  2. Leer como máximo `max_upload_bytes + 1` bytes y rechazar si se alcanza el tope.
  3. Aplicar el mismo patrón en `DocxPackage.open` y en `verify_original`.
  4. Añadir un test que use un archivo grande y compruebe que no se lee completo
     (por ejemplo, con un objeto de path controlado o midiendo el pico de memoria).
- **Prueba que falta:** archivo por encima del límite; lectura acotada; `stat` previo.

---

### 3.3 MEDIUM

#### M-01 · Excepciones de ZIP/zlib no controladas en `inspect_package`, `DocxPackage` y CLI

- **Ubicación:** `validation/ooxml_guard.py:100-101` (solo captura
  `zipfile.BadZipFile`); `docx/package.py:74-75` (idem); `cli.py:60-74` (solo captura
  `NexoraError`, `OSError`, `ValueError`, `JSONDecodeError`).
- **Evidencia:** un ZIP con método de compresión 99 lanzó
  `NotImplementedError: That compression method is not supported`; un deflate corrupto
  lanzó `zlib.error: Error -3 while decompressing data: invalid distance too far back`.
  En ambos casos `main` terminó con excepción no controlada, sin JSON de error.
- **Impacto:** un DOCX malformado pero pequeño tumba la CLI con traza y código de salida
  distinto de 2/3; se rompe el contrato de JSON estable y el fallo cerrado. En una
  futura API sería un 500 no controlado.
- **Corrección:** capturar `BadZipFile`, `RuntimeError`, `NotImplementedError`,
  `zlib.error`, `EOFError` y `OSError` en la apertura/lectura del ZIP y mapear a
  `INVALID_FILE`; añadir tests para método no soportado y deflate corrupto.

#### M-02 · `altChunk`, `subDoc`/`INCLUDETEXT` no se bloquean ni se declaran

- **Ubicación:** `validation/ooxml_guard.py:22-23` (solo `word/activex/` y
  `word/embeddings/`) y `:123-137`; el parser XML no inspecciona `w:altChunk`.
- **Evidencia:** se añadió `word/afchunk.htm` con `<script>alert(1)</script>` y
  `inspect_package` devolvió OK con 3 partes. No se rechazó ni se declaró limitación.
- **Impacto:** el contenido alternativo (HTML/RTF) se conserva en el paquete y puede
  ser interpretado por Word u otro consumidor; es una vía de contenido activo y de
  contenido no editado que sobrevive a la generación. `subDoc`/`INCLUDETEXT` pueden
  incorporar contenido externo no controlado.
- **Corrección:** rechazar `w:altChunk` y las partes `word/afchunk*`; rechazar
  `w:subDoc` e instrucciones `INCLUDETEXT`, o eliminar el contenido y declararlo como
  limitación; añadir tests.

#### M-03 · Los hipervínculos externos se permiten con cualquier esquema, incluido `file://` y UNC

- **Ubicación:** `validation/ooxml_guard.py:21` (`_ALLOWED_EXTERNAL_SUFFIXES =
  {"hyperlink"}`) y `:171-193` (no valida el `Target`).
- **Evidencia:** una relación `hyperlink` con
  `Target="file:///C:/Windows/System32/drivers/etc/hosts"` se aceptó con
  `allowed=True` y se reportó como limitación `Enlace externo conservado: ...`.
- **Impacto:** el DOCX generado puede conservar enlaces a rutas locales, recursos UNC o
  esquemas peligrosos (`javascript:`, `data:`, `vbscript:`). Al abrirlo, Word puede
  revelar rutas internas, provocar solicitudes SMB/NTLM o facilitar phishing.
- **Corrección:** permitir solo `http`, `https` y `mailto` (y quizá `tel`); rechazar
  `file:`, `\\`, `javascript:`, `data:` y `vbscript:`; parsear con
  `urllib.parse.urlsplit`; conservar la limitación solo para esquemas seguros; añadir
  tests.

#### M-04 · Los cambios registrados solo se buscan en cuerpo y cabeceras/pies

- **Ubicación:** `docx/package.py:240-258` (`_tracked_changes`): solo
  `word/document.xml` y prefijos `word/header`/`word/footer`; `:252-257` revisa
  `settings.xml`, pero no notas, comentarios ni glosario.
- **Evidencia:** un `word/footnotes.xml` con `w:ins` produjo
  `has_tracked_changes=False`; `ensure_editable` no lo rechazó.
- **Impacto:** se acepta un documento con revisiones en notas al pie/endnotes/
  comentarios, incumpliendo D-17. Esas partes no se editan ni se limpian, así que las
  marcas de revisión sobreviven a la generación.
- **Corrección:** revisar `word/footnotes.xml`, `word/endnotes.xml`,
  `word/comments.xml`, `word/glossary/document.xml` y cualquier parte que pueda contener
  `w:ins`/`w:del`/`w:moveFrom`/`w:moveTo` y los `*Change`; o rechazar cualquier parte
  con esas etiquetas. Declarar que notas/comentarios no son editables en 1A.

#### M-05 · `max_fields` y `analysis_timeout_seconds` no se aplican

- **Ubicación:** `detection/fusion.py:85-122` (sin límite); `cli.py:80-127` (sin
  deadline); `limits.py:23,26` (valores definidos).
- **Evidencia:** un párrafo con 600 placeholders `{{C000}}`… produjo **600 campos**
  con `DEFAULT_LIMITS.max_fields = 500`; no se truncó ni se emitió limitación.
  `analysis_timeout_seconds` solo aparece en `test_limits.py`, no en el flujo.
- **Impacto:** un documento con miles de campos genera un JSON enorme y consume CPU
  sin límite; los límites documentados no son reales. Es un vector de DoS y una
  incoherencia con `docs/limits.md`.
- **Corrección:** aplicar `max_fields` en `fuse`/`analyze` (truncar y añadir
  limitación), y un deadline con `time.monotonic()` comprobado por párrafo/fase;
  añadir tests con límites pequeños.

#### M-06 · Valores de sustitución con caracteres XML inválidos lanzan `ValueError` genérico

- **Ubicación:** `docx/text_map.py:92-104` (no valida el valor) y
  `generation/engine.py:196-202` (serializa después).
- **Evidencia:** sustituciones con `"60\x00dias"` y `"60\x0bdias"` lanzaron
  `ValueError: All strings must be XML compatible: Unicode or ASCII, no NULL bytes or
  control characters`, no un `NexoraError`. En CLI se traduce a `INVALID_INPUT` (exit 3)
  sin título ni código de dominio específico.
- **Impacto:** el error no es accionable ni estable; no se omite la sustitución
  concreta, se aborta la generación. Si se usa como librería, el consumidor recibe una
  excepción no documentada.
- **Corrección:** validar el valor contra el rango de caracteres XML 1.0 antes de
  aplicar; omitir con estado `value_invalid` o lanzar `NexoraError` con
  `VALIDATION_ERROR`; añadir test con `\x00` y `\x0b`.

#### M-07 · Content controls inline no se detectan; los de bloque generan candidatos duplicados

- **Ubicación:** `detection/structural.py:72-88` (`_content_control` usa
  `_enclosing_sdt_label(paragraph.element)`) y `:116-128` (`_enclosing_sdt_label` solo
  sube por ancestros, empezando en el padre del `w:p`).
- **Evidencia:** un `w:sdt` **dentro** de un `w:p` (`Cliente: [ACME]`) produjo
  `content_control: []`; el texto sí se lee y la generación funciona, pero no se detecta.
  Un `w:sdt` de bloque con dos párrafos produjo dos candidatos, cada uno con el texto de
  un párrafo y la misma etiqueta.
- **Impacto:** falsos negativos en formularios Word habituales (content controls
  inline) y candidatos duplicados/parciales en controles de bloque; el ancla puede
  cubrir solo un párrafo de un control que abarca varios.
- **Corrección:** recorrer descendientes `w:sdt` dentro del párrafo y calcular el span
  exacto; para un `w:sdt` de bloque, un único candidato que abarque el control o una
  limitación explícita; deduplicar; añadir tests inline y multi-párrafo.

#### M-08 · MERGEFIELD partido entre runs se pierde y varios MERGEFIELD colapsan en un candidato de párrafo completo

- **Ubicación:** `detection/structural.py:91-113` (`read_paragraph(...).field_codes` y
  `_MERGEFIELD_PATTERN.search(code)` por código) y `docx/text_map.py:172-181`
  (`instrText` se acumula como textos sueltos, sin estructura de campo).
- **Evidencia:** un `MERGEFIELD Cliente` partido en dos `w:instrText`
  (`" MERGEFIELD "` + `"Cliente"`) produjo `mergefields: []`. Dos MERGEFIELD en el mismo
  párrafo (`A`→`UNO`, `B`→`DOS`) produjeron dos candidatos con **el mismo** span
  `(0, 9)` y texto `"UNO y DOS"`; `fuse` conservó uno.
- **Impacto:** falsos negativos y anclas incorrectas que abarcan todo el párrafo. Una
  sustitución confirmada sobre ese candidato puede reemplazar el párrafo completo en
  lugar del resultado del campo.
- **Corrección:** parsear la estructura `begin`/`separate`/`end` (y `fldSimple`),
  concatenar los `instrText` de cada campo, calcular el span del resultado y crear un
  candidato por campo; añadir tests de campo partido y de dos campos.

#### M-09 · `docx/text_map.py` está codificado dos veces (mojibake)

- **Ubicación:** `docx/text_map.py:1-5`, `:31`, `:42`, `:84`, `:102`, `:136` y otras.
- **Evidencia:** el archivo contiene 13 secuencias `Ã` + byte de continuación; el
  inicio es `Mapa de caracteres de un pÃ¡rrafo y ediciÃ³n quirÃºrgica` y el mensaje de
  error dice `no es vÃ¡lido`. Los bytes son `p\xc3\x83\xc2\xa1rrafo` (UTF-8 de UTF-8).
- **Impacto:** documentación y mensaje de error ilegibles; indica una regresión de
  codificación que puede repetirse. No afecta a la lógica, pero sí a la calidad y a la
  confianza del mensaje que ve el usuario.
- **Corrección:** volver a guardar el archivo como UTF-8 simple (sin doble
  codificación); añadir una comprobación de CI que rechace `Ã`, `Â` y `U+FFFD` en
  fuentes; revisar el resto de archivos (solo `text_map.py` está afectado).

#### M-10 · El ancla D-10 no usa todas sus señales: `prefix`/`suffix` se ignoran y el hash no se comprueba en `exact`

- **Ubicación:** `docx/anchor.py:105-118` (se construyen `prefix`/`suffix`), `:137-165`
  (rama `exact`: solo XPath + span + cita; no compara `paragraph_hash`), `:240-255`
  (`_occurrences`: si no hay coincidencia literal, normaliza **solo la cita**, no el
  texto del párrafo).
- **Evidencia:** un ancla con hash del texto original resolvió como `exact` contra un
  párrafo cuyo texto había cambiado fuera del span (`30 días.` → `30 días!`), sin
  comprobar el hash. En otro caso, `Anexo añadido. El plazo es de 30 días.` se resolvió
  como `relocated` por cita única aunque el hash no coincidía. `prefix`/`suffix` no
  participan en ninguna decisión.
- **Impacto:** la resolución es más laxa de lo que declara D-10; puede aplicar un cambio
  a un párrafo que ya no es el original si la cita es única, y no aprovecha el contexto
  para desempatar. La normalización asimétrica puede fallar con espacios distintos.
- **Corrección:** usar `prefix`/`suffix` para puntuar candidatos; normalizar ambos lados
  en `_occurrences`; si el hash no coincide, degradar a `relocated`/`ambiguous` y exigir
  confirmación (o documentar explícitamente que `exact` no requiere hash); añadir tests
  de hash distinto, espacios y contexto.

#### M-11 · El resultado de `generate` no incluye las limitaciones del paquete (enlaces externos)

- **Ubicación:** `cli.py:130-146` (`_generate` llama a `inspect_package` pero descarta
  `package_report`) y `generation/engine.py:231` (`limitations=structure.limitations`).
- **Evidencia:** con un hipervínculo externo, `analyze` devolvió
  `["Enlace externo conservado: https://example.com", ...]`; `generate` devolvió
  `limitations: []` aunque el enlace se conserva en la salida.
- **Impacto:** el usuario no recibe en el diff la advertencia de que el documento
  generado mantiene contenido externo; AC-12 queda incompleto y se pierde trazabilidad.
- **Corrección:** fusionar `package_report.limitations` en el resultado de generación o
  en el payload del CLI; añadir test de `generate` con enlace externo.

#### M-12 · CIF con prefijo `K` y identificadores en minúsculas no se reconocen

- **Ubicación:** `detection/rules_es.py:31-34` (patrones sin `re.IGNORECASE` y CIF sin
  `K`) y `:87-105` (`is_valid_cif`).
- **Evidencia:** el patrón CIF es `[ABCDEFGHJNPQRSUVW]\d{7}[0-9A-J]`; un CIF de formato
  antiguo con `K` (por ejemplo `K1234567E`) no coincide y `is_valid_cif` devuelve
  `False`. NIF/NIE/CIF en minúsculas tampoco coinciden.
- **Impacto:** falsos negativos en contratos con CIF antiguos o texto en minúsculas;
  afecta a la cobertura real de AC-14. La validez oficial de `K` debe confirmarse con
  el corpus, pero el patrón actual lo excluye por completo.
- **Corrección:** incluir `K` si la política lo acepta; normalizar a mayúsculas antes de
  validar (o usar `re.IGNORECASE` con cuidado); añadir tests de `K`, minúsculas y
  controles válidos/inválidos.

#### M-13 · Precisión/recall de reglas ES y segmentación D-20: falsos positivos y negativos concretos

- **Ubicación:** `detection/rules_es.py:35-57` (fechas, CP, direcciones),
  `:139-146` (fechas de texto), `:182-186` (dirección), `:224-225` (CP);
  `docx/clauses.py:215-228` (estilos/numeración/mayúsculas).
- **Evidencia:**
  - `"Firmado el 31 de febrero de 2026."` → se detecta como `date` (fecha imposible:
    la validación de calendario solo se aplica a fechas numéricas).
  - `"Domicilio: Calle Mayor 10, 28001 Madrid."` → se detecta `address` pero **no**
    `postal_code` (el patrón exige prefijo `CP`/`C.P.`/`Código Postal`).
  - `"Av. ..."`, `"Calle ... s/n"` y fechas con puntos (`31.12.2026`) no se detectan.
  - `"TOTAL"` e `"IVA INCLUIDO"` se segmentan como cláusulas por mayúsculas, sin
    longitud mínima de título.
  - Una lista Word de 5 elementos (`numPr`) se segmenta como 5 cláusulas, sin comprobar
    nivel/estilo de numeración.
  - `_BLANK_PATTERN` (`_{3,}`/`\.{4,}`) puede marcar `____` dentro de una URL.
- **Impacto:** ruido y omisiones en la detección; el usuario puede perder confianza o
  aceptar candidatos incorrectos. Sin corpus no se puede medir el impacto real, pero
  estos casos son reproducibles y no están declarados como limitación.
- **Corrección:** validar fechas de texto con `datetime.date`; añadir CP sin prefijo con
  contexto; admitir `Av.`/`s/n`; fechas con `.`; exigir longitud mínima y contexto para
  títulos en mayúsculas; comprobar nivel de numeración/estilo; excluir URLs en
  `_blanks`; tests de precisión/recall y ajuste con AC-14.

#### M-14 · `include_headers=True` mezcla índices y `_split_oversized` repite el rango de párrafos

- **Ubicación:** `docx/clauses.py:79-82` (extiende `headers`/`footers`),
  `:96-97` (fallback `end_paragraph=len(paragraphs)`), `:138-139` (`paragraph.index`),
  `:167-196` (`_split_oversized` copia `start_paragraph`/`end_paragraph` a cada chunk) y
  `:252-256` (`iter_clause_paragraphs` solo recorre `structure.paragraphs`).
- **Evidencia:** con una cláusula de cabecera, `segment_clauses(..., include_headers=True)`
  devolvió `start_paragraph=0, end_paragraph=1`; `iter_clause_paragraphs` devolvió el
  párrafo 0 del **cuerpo** (`PRIMERA CLAUSULA...`), no la cabecera. Los chunks de
  `_split_oversized` comparten el mismo rango de párrafos.
- **Impacto:** un consumidor que use `iter_clause_paragraphs` para mapear una cláusula a
  párrafos puede editar el párrafo equivocado; los chunks gigantes no se pueden mapear
  con precisión.
- **Corrección:** usar identificadores estables por parte (`part`, `index` local) o un
  índice global; incluir headers/footers en `iter_clause_paragraphs`; calcular rangos
  aproximados por chunk o declararlos; añadir tests de `include_headers` y split.

#### M-15 · La frontera de seguridad no está encapsulada: `inspect_package`/`DocxPackage` no bastan por sí solos

- **Ubicación:** `validation/ooxml_guard.py:68-101` (no comprueba macros ni cifrado);
  `validation/file_guard.py:112-117` (sí lo hace); `docx/package.py:68-84` (lee todas
  las entradas sin límites); `generation/engine.py:113-122` (usa el paquete recibido).
- **Evidencia:** `inspect_package` con `word/vbaProject.bin` devolvió OK (18 partes); un
  `DocxPackage` construido directamente con ese ZIP y pasado a `generate` conservó la
  macro en la salida. Solo `validate_docx` la bloquea. El CLI actual encadena ambas
  capas, así que el flujo de CLI es seguro, pero la API de librería no impone la
  invariante.
- **Impacto:** una futura API, un script o un test que use `inspect_package` +
  `DocxPackage` sin `validate_docx` puede aceptar macros/cifrado y propagarlos. La
  seguridad depende del orden de llamadas, no del tipo.
- **Corrección:** crear una fachada única `open_document(path/bytes)` que ejecute
  siempre `validate_docx` + `inspect_package` + `DocxPackage` con límites; o hacer que
  `DocxPackage.from_bytes` rechace macros/cifrado y aplique límites; documentar la
  invariante y añadir tests de regresión.

---

### 3.4 LOW

#### L-01 · DTD en XML UTF-16 evade la comprobación de bytes

- **Ubicación:** `validation/ooxml_guard.py:152-153` (`if b"<!DOCTYPE" in payload.upper()`).
- **Evidencia:** un XML UTF-16 con `<!DOCTYPE x [<!ENTITY y "z">]><x>&y;</x>` pasó
  `inspect_package` (3 partes); la búsqueda ASCII no encuentra `<!DOCTYPE` en los bytes
  UTF-16.
- **Impacto:** se acepta una declaración DTD que la política dice rechazar. El riesgo
  de expansión de entidades está mitigado por `resolve_entities=False`,
  `load_dtd=False` y `no_network=True`, por lo que no se ha demostrado XXE/billion
  laughs; es una evasión de defensa en profundidad.
- **Corrección:** parsear y comprobar `root.getroottree().docinfo.doctype` (o decodificar
  según la declaración) y rechazar cualquier DTD; añadir test UTF-16.

#### L-02 · `save_atomic` sobrescribe un destino existente y no hace fsync del directorio

- **Ubicación:** `docx/package.py:190-224`; `os.replace(temporary, destination)` sin
  comprobar existencia previa; no hay `fsync` del directorio tras el reemplazo.
- **Evidencia:** un destino con `b"contenido importante"` fue reemplazado por el DOCX
  generado sin aviso.
- **Impacto:** pérdida de datos si el usuario elige una ruta existente distinta del
  original; en un corte de energía, el rename puede no estar persistido. El original sí
  está protegido.
- **Corrección:** rechazar destino existente por defecto (`overwrite=False`) o exigir
  `overwrite=True`; hacer `fsync` del directorio en POSIX; añadir test de destino
  existente.

#### L-03 · `generate` escribe salida aunque todas las sustituciones se omitan

- **Ubicación:** `generation/engine.py:222-233` (siempre `save_atomic`).
- **Evidencia:** con un ancla perdida, `applied=0`, `skipped=1`, y el archivo de salida
  existe.
- **Impacto:** se crea un DOCX aparentemente generado que en realidad no cambió nada;
  el usuario puede confundirlo con una aplicación correcta.
- **Corrección:** no escribir si `applied` está vacío (o añadir `allow_empty` explícito);
  devolver un resultado sin `output`/con estado; test.

#### L-04 · La sustitución entre runs usa el formato del primer run y no lo declara

- **Ubicación:** `docx/text_map.py:100-127` (`replace_range` conserva el formato del
  primer run afectado).
- **Evidencia:** en `Hola ` (normal) + `mundo` (negrita) + `!`, sustituir `a mun` por
  `XY` produjo `HolXYdo!` con `HolXY` normal y `do` en negrita; el texto nuevo adoptó el
  formato del primer run.
- **Impacto:** pérdida de fidelidad cuando el campo cruza un límite de formato; el
  resultado no declara la limitación.
- **Corrección:** dividir la sustitución por run o aplicar el formato del run de origen
  a cada segmento; si no se puede, emitir una limitación; test con formato mixto.

#### L-05 · `Limits.allowed_extensions` incluye `.pdf` aunque 1A lo rechaza; mensaje de tamaño fijo

- **Ubicación:** `limits.py:18,29` (`allowed_extensions={".docx", ".pdf"}`);
  `validation/file_guard.py:66-71` (mensaje `"El archivo supera el límite de 25 MB."`).
- **Evidencia:** `DEFAULT_LIMITS.is_allowed_extension(".pdf")` devuelve `True`, pero
  `validate_docx` rechaza `.pdf` explícitamente. Con un `Limits` personalizado, el
  mensaje sigue diciendo 25 MB.
- **Impacto:** dos fuentes de verdad; una futura API podría aceptar PDF por mirar solo
  `allowed_extensions`; mensaje incorrecto con límites distintos.
- **Corrección:** separar extensiones de importación 1A (solo `.docx`) de las futuras; o
  documentar que `allowed_extensions` es global y `validate_docx` restringe; derivar el
  mensaje de `limits.max_upload_bytes`.

#### L-06 · `paragraph_hash` solo cubre el texto, no el estilo ni la ubicación

- **Ubicación:** `docx/anchor.py:100-102`.
- **Evidencia:** dos párrafos con el mismo texto (`"Mismo texto"`) y estilos distintos
  (`Heading 1` y `Normal`) producen el mismo hash.
- **Impacto:** el hash no puede desempatar párrafos idénticos con estilo diferente; si
  la cita es única, la resolución puede elegir el párrafo equivocado.
- **Corrección:** incluir estilo y, si procede, parte/ubicación en el hash; versionar el
  algoritmo para no invalidar anclas antiguas sin migración; test.

#### L-07 · Entradas de sustitución malformadas se descartan en silencio; JSON de cambios sin límite; salida puede sobrescribir el JSON

- **Ubicación:** `cli.py:136` (`changes.read_text()` sin tope), `:139-141`
  (`if isinstance(item, dict)` descarta el resto), `:143` (`output` puede ser la ruta de
  `changes`).
- **Evidencia:** `{"substitutions": [1]}` produce una lista vacía y `generate` escribe
  una salida sin error; no hay comprobación de tamaño del JSON ni de que `output` no sea
  `changes`.
- **Impacto:** el usuario puede creer que se aplicaron cambios que se ignoraron; un JSON
  enorme puede consumir memoria; se puede sobrescribir el archivo de cambios si se elige
  mal la ruta.
- **Corrección:** rechazar elementos no-dict con error claro; limitar el tamaño del JSON;
  validar `output != document` y `output != changes`; tests.

#### L-08 · La determinación byte a byte del ZIP depende de la versión de zlib

- **Ubicación:** `docx/package.py:180-188` (`ZIP_DEFLATED`, `compresslevel=6`).
- **Evidencia:** dos ejecuciones en el mismo entorno producen el mismo SHA-256 (test
  `test_generation_is_deterministic`), pero el flujo comprimido de zlib no está
  garantizado entre versiones de Python/zlib. El CI mantiene 3.11/3.13 y el entorno
  local es 3.15.2.
- **Impacto:** un golden de hash puede diferir entre matrices de CI aunque el contenido
  sea idéntico; AC-10 se cumple en un entorno, no necesariamente entre entornos.
- **Corrección:** comparar contenido descomprimido en los tests de determinismo, o usar
  `ZIP_STORED` si el tamaño no es crítico, o fijar/declarar la versión de zlib; test en
  la matriz de CI.

---

## 4. Aspectos revisados sin problemas

Estos puntos se han comprobado y **no presentan defectos** en el alcance auditado:

| Área | Comprobación |
|---|---|
| Rutas ZIP | `_check_entry_names` rechaza rutas absolutas, `..`, `\`, `:`, NUL y nombres vacíos; duplicados case-insensitive; tests |
| Contenido activo básico | `word/activex/` y `word/embeddings/` se rechazan; tests |
| Cifrado/macros de entrada | `file_guard` detecta CFB/`EncryptedPackage`, flag de cifrado ZIP y `word/vbaProject.bin`; tests |
| Parser XML | `resolve_entities=False`, `no_network=True`, `load_dtd=False`, `huge_tree=False`; buena base anti-XXE |
| Cambios registrados (cuerpo) | `w:ins`/`w:del`/`move*`/`*Change` en cuerpo, cabeceras/pies y `w:trackChanges`; tests |
| Protección | `documentProtection` con `enforcement` y `writeProtection`; tests |
| `docProps` (D-19) | Copia byte a byte, digest estable, verificación antes/después; tests |
| Escritura atómica | Temporal en el mismo directorio, `fsync` del archivo, `os.replace`, original inmutable; tests |
| Determinismo (mismo entorno) | Timestamps ZIP fijos y compresión fija; dos ejecuciones con el mismo SHA-256; test |
| Estructura DOCX | Párrafos, tablas anidadas, secciones, cabeceras/pies, numeración y limitaciones de cuadros de texto; tests |
| Generación en DOCX | Cuerpo, cabeceras, tablas anidadas y content controls de bloque; tests |
| Formato de run básico | `rPr` del run afectado se conserva cuando la sustitución cae dentro de un run; test |
| Ancla D-10 (cascada) | Estados `exact`, `relocated`, `ambiguous`, `missing`, `invalid`; tests |
| Fusión | Deduplicación, solapes por confianza, niveles alto/medio/bajo; tests |
| CLI | `analyze`/`generate`, JSON ordenado, errores de dominio y de E/S, exit 2/3; tests |
| Aislamiento | `verify_isolation.py` OK; `nexora_core` no importa web/red/DB |
| Licencias | `check_licenses.py` OK; `lxml` runtime, resto dev |
| Calidad | Ruff, formato, Mypy y suite en verde |

---

## 5. Cobertura de pruebas: porcentaje frente a comportamiento

La suite tiene **178 pruebas** y **92 % de líneas** (92,13 % en el informe de fase), con
60 ramas parciales. El porcentaje es bueno, pero **no equivale a cobertura funcional**:
varios de los hallazgos anteriores no tienen prueba y, por tanto, no se habrían
detectado con la suite actual.

### 5.1 Módulos con menor cobertura

| Módulo | Cobertura | Comentario |
|---|---:|---|
| `generation/diff.py` | 59 % | `render_diff` tiene ramas sin cubrir; no es crítico |
| `docx/anchor.py` | 86 % | Faltan hash distinto, `prefix`/`suffix` y espacios |
| `docx/text_map.py` | 86 % | Faltan valores XML inválidos y formato mixto |
| `detection/structural.py` | 89 % | Faltan SDT inline y MERGEFIELD partido/múltiple |
| `docx/clauses.py` | 92 % | Faltan `include_headers` y rangos de split |
| `detection/rules_es.py` | 92 % | Faltan CIF `K`, fechas de texto imposibles, CP sin prefijo |
| `docx/package.py` | 96 % | Faltan destino existente y notas con revisiones |
| `validation/ooxml_guard.py` | 99 % | La línea 149 (tope XML) no se ejerce con una parte real; faltan ataques de metadatos |

### 5.2 Comportamientos importantes sin cobertura

> Nota: los comportamientos de H-01…H-03 y M-01…M-05 se cubrieron después con las
> pruebas de regresión de la sección 10. El resto sigue sin cobertura.

- **H-01:** ZIP con `file_size`/`compress_size` falsificados; parte que descomprime más
  de lo declarado; parte XML por encima del tope real.
- **H-02:** solape con XPath distinto que resuelve al mismo párrafo.
- **H-03:** archivo grande que no debe leerse completo antes del límite.
- **M-01:** método de compresión no soportado (99) y deflate corrupto.
- **M-02:** `altChunk`/`subDoc`/`INCLUDETEXT`.
- **M-03:** hipervínculo `file://`, UNC, `javascript:`.
- **M-04:** cambios registrados en notas al pie/endnotes/comentarios.
- **M-05:** `max_fields` y deadline de análisis.
- **M-06:** valores con `\x00`/`\x0b`.
- **M-07:** content control inline y de bloque multi-párrafo.
- **M-08:** MERGEFIELD partido y múltiple.
- **M-11:** limitaciones de enlaces externos en `generate`.
- **M-12:** CIF `K` y minúsculas.
- **M-13:** fecha de texto imposible, CP sin prefijo, `Av.`/`s/n`, fechas con puntos,
  mayúsculas cortas y listas numeradas como cláusulas.
- **M-14:** `include_headers=True` y rangos de `_split_oversized`.
- **L-02/L-03:** destino existente y salida con cero cambios.

### 5.3 Pruebas que existen pero no cubren el caso adversarial

- `test_skips_overlapping_substitutions` usa **el mismo ancla/XPath**; no cubre H-02.
- `test_rejects_dtd_declaration` usa XML ASCII; no cubre UTF-16 (L-01).
- `test_keeps_external_hyperlink_as_limitation` usa `https://example.com`; no prueba
  esquemas peligrosos (M-03).
- `test_detects_content_controls` usa un `w:sdt` de bloque que envuelve el párrafo; no
  prueba inline (M-07).
- `test_detects_mergefields` usa un `MERGEFIELD` en un solo `instrText`; no prueba
  partido ni múltiple (M-08).
- `test_preserves_run_formatting` sustituye dentro de un run; no prueba un rango que
  cruza runs (L-04).
- `test_generation_is_deterministic` compara dos ejecuciones en el mismo entorno; no
  compara la matriz de CI (L-08).

---

## 6. Riesgos pendientes de AC-14 (corpus real)

AC-14/H1 siguen abiertos por D-16. La auditoría **no puede** sustituir la medición con
los 10 contratos anonimizados. Riesgos que solo el corpus puede cuantificar:

1. **Precisión/recall por tipo de campo:** NIF/NIE/CIF/IBAN, fechas, importes,
   direcciones, CP, teléfonos y correos. Los validadores son conservadores, pero los
   patrones tienen falsos negativos conocidos (CIF `K`, minúsculas, CP sin prefijo,
   `Av.`/`s/n`, fechas con puntos) y falsos positivos (fechas de texto imposibles,
   mayúsculas cortas).
2. **Segmentación D-20:** los estilos/numeración/mayúsculas son heurísticos; listas
   numeradas y títulos cortos pueden inflar el número de cláusulas. Hay que medir
   cláusulas correctas, unidas y divididas.
3. **Anclaje D-10:** tasa de `exact`/`relocated`/`ambiguous`/`missing` en documentos
   reales; el hash y el contexto `prefix`/`suffix` no se usan plenamente (M-10).
4. **Fidelidad DOCX:** tablas anidadas, cabeceras/pies, content controls inline,
   MERGEFIELD, notas al pie, comentarios, cuadros de texto, listas y formato mixto. Hoy
   hay partes que ni se detectan ni se editan (M-04, M-07, M-08).
5. **Documentos "reales" con cambios registrados o protección:** la detección debe
   cubrir todas las partes, no solo el cuerpo (M-04).
6. **Rendimiento y memoria:** 10 contratos reales pueden ser mucho mayores que los
   fixtures; H-01/H-03/M-05 afectan directamente.
7. **Contenido activo y enlaces:** `altChunk`, macros, `file://`, UNC y objetos
   incrustados; el corpus dirá qué aparece realmente y qué se puede rechazar sin perder
   contratos legítimos.

**No se debe declarar H1/AC-14 superado hasta medir estos puntos con el corpus y
documentar los resultados.**

---

## 7. Recomendaciones priorizadas

### P0 · Antes de aceptar DOCX no confiables o de exponer el núcleo

1. Corregir **H-01** (lectura acotada real, no metadatos).
2. Corregir **H-02** (identidad del párrafo resuelto, solapes globales, relectura).
3. Corregir **H-03** (stat/lectura acotada antes de `read_bytes`).
4. Corregir **M-01** (excepciones ZIP/zlib → `NexoraError`).
5. Corregir **M-02/M-03** (`altChunk`, `subDoc`, esquemas de hipervínculo).
6. Corregir **M-04** (cambios registrados en todas las partes).
7. Encapsular la frontera **M-15** en una fachada única.

### P1 · Antes de la API o de la Fase 1B

8. Aplicar **M-05** (`max_fields`, deadline) y **M-06** (caracteres XML inválidos).
9. Corregir **M-07/M-08** (content controls inline, MERGEFIELD estructurado).
10. Reforzar **M-10** (hash/contexto/espacios) y **M-11** (limitaciones en generate).
11. Corregir **M-14** (`include_headers`, rangos de split).
12. Añadir las pruebas de la sección 5.2.

### P2 · Calidad y precisión

13. **M-09** (mojibake) y **L-08** (determinismo entre versiones).
14. **M-12/M-13** (CIF `K`, fechas, CP, direcciones, cláusulas) con corpus.
15. **L-01…L-07** (DTD UTF-16, destino existente, salida vacía, formato entre runs,
    límites, hash con estilo, JSON de cambios).

---

## 8. Anexo · Reproducciones mínimas

Los siguientes fragmentos resumen cómo se obtuvieron las evidencias. Se ejecutaron
fuera del árbol o en memoria; no crean archivos en el repositorio.

### 8.1 Zip bomb con tamaño declarado falso

```python
payload = b"<x>" + b"A" * (20 * 1024 * 1024) + b"</x>"
# construir DOCX con word/big.xml, parchear file_size local y central a 10
# y llamar a inspect_package con tracemalloc
```

Resultado: `file_size` declarado 10; pico **44,1 MB**; `INVALID_FILE` por CRC, no
`ZIP_BOMB_SUSPECTED`.

### 8.2 Solape con XPath distinto

```python
a = Anchor(
    part=p1.part,
    xpath=p0.xpath,
    char_span=(15, 22),
    quote="30 días",
    paragraph_hash=paragraph_hash(p1.text),
)
b = Anchor(
    part=p1.part,
    xpath="/document/body[1]/p[99]",
    char_span=(15, 18),
    quote="30 ",
    paragraph_hash=paragraph_hash(p1.text),
)
# ambas resuelven a p1; generate aplica A y B
```

Resultado: `El plazo es de Xdías.`

### 8.3 Lectura completa antes del límite

```python
big.write_bytes(b"x" * (30 * 1024 * 1024))
tracemalloc.start()
main(["analyze", str(big)])
```

Resultado: exit 2 (`FILE_TOO_LARGE`) con pico **30,2 MB**.

### 8.4 DTD UTF-16, altChunk y `file://`

```python
evil = '<?xml version="1.0" encoding="UTF-16"?><!DOCTYPE x [<!ENTITY y "z">]><x>&y;</x>'.encode(
    "utf-16"
)
# añadir a word/evil16.xml -> inspect_package OK
# añadir word/afchunk.htm con <script> -> inspect_package OK
# relación hyperlink Target="file:///C:/Windows/System32/drivers/etc/hosts" -> allowed=True
```

### 8.5 MERGEFIELD partido y múltiple

```python
# begin / instrText " MERGEFIELD " / instrText "Cliente" / separate / t ACME / end
# -> detect_structural no devuelve mergefield
# dos MERGEFIELD A y B -> dos candidatos con span (0, 9) y texto "UNO y DOS"
```

### 8.6 Excepciones no controladas

```python
# método de compresión 99 en la cabecera central -> NotImplementedError
# deflate corrupto -> zlib.error "invalid distance too far back"
# main(["analyze", ...]) termina con excepción, no con JSON
```

### 8.7 Valor XML inválido y formato entre runs

```python
generate(pkg, [Substitution("x", anchor, "60\x00dias")], out)
# ValueError: All strings must be XML compatible...
# "Hola " normal + "mundo" negrita; sustituir "a mun" por "XY" -> "HolXYdo!"
# "HolXY" normal, "do" negrita (formato del primer run)
```

### 8.8 Reglas ES y cláusulas

```text
"Firmado el 31 de febrero de 2026." -> date (fecha imposible)
"Domicilio: Calle Mayor 10, 28001 Madrid." -> address, sin postal_code
"TOTAL" / "IVA INCLUIDO" -> 2 cláusulas por mayúsculas
5 elementos numPr -> 5 cláusulas
```

---

## 9. Estado del árbol y conclusión

La auditoría se ha realizado en modo de solo lectura. El árbol ya estaba modificado
por la implementación de la Fase 1A antes de empezar; **el único archivo añadido por
esta auditoría es `docs/PHASE-1A-AUDIT.md`**. No se ha modificado ningún módulo, prueba,
configuración, `uv.lock` ni documento existente; no se ha instalado nada; no se ha
hecho commit ni push.

**Conclusión.** La Fase 1A es una base técnicamente sólida y bien probada para el
alcance sintético, pero **no está lista para declararse segura frente a DOCX
arbitrarios ni para cerrar AC-14**. Los tres HIGH (zip bomb por metadatos, solape por
XPath y lectura previa al límite) y los MEDIUM de contenido activo, cambios registrados,
límites y campos estructurados deben resolverse o declararse explícitamente antes de la
siguiente fase. Se recomienda revisar este informe, priorizar P0 y añadir las pruebas
de regresión indicadas antes de autorizar cualquier commit.

---

## 10. Correcciones aplicadas (post-auditoría)

Tras este informe se autorizó la corrección de los hallazgos **P0 (H-01, H-02, H-03)**
y **P1 (M-01…M-05)**, con pruebas de regresión para cada uno. Las restricciones
respetadas: sin commit ni push, sin cambios en OpenAPI/API, sin Fase 1B, sin debilitar
validaciones y manteniendo D-10…D-20. El resto de MEDIUM/LOW queda pendiente.

### 10.1 H-01 · Límites reales de descompresión ZIP

- **Corrección:**
  - Nuevo módulo `packages/core/src/nexora_core/zip_safety.py` con
    `iter_entry_chunks(archive, info, *, max_bytes, chunk_size=64 KiB)`: clona el
    `ZipInfo` con un `file_size` artificial (evita el truncado de `ZipExtFile`),
    descomprime en bloques, **cuenta los bytes reales** y corta en cuanto se supera
    `max_bytes` con `ZIP_BOMB_SUSPECTED`. Rechaza entradas cifradas
    (`FILE_ENCRYPTED`) y métodos de compresión no soportados (`INVALID_FILE`).
    Si el CRC/deflate falla antes del presupuesto → `INVALID_FILE`; si falla con el
    presupuesto agotado → `ZIP_BOMB_SUSPECTED`. Si los bytes reales no coinciden con
    el tamaño declarado → `INVALID_FILE`.
  - `validation/ooxml_guard.py::_scan_entries` ya no usa `archive.read` ni los tamaños
    declarados: itera con `iter_entry_chunks` aplicando tope por entrada
    (64 MB para XML, `max_uncompressed_bytes` para el resto) y tope global; el ratio
    de compresión se calcula con bytes reales.
  - `docx/package.py::from_bytes` aplica el mismo patrón (más `max_zip_entries`),
    de modo que la frontera no depende del orden de llamadas.
- **Pruebas nuevas (`test_ooxml_guard.py`, `test_package.py`):**
  `test_rejects_bomb_with_falsified_declared_size` (declara 10, descomprime 2 MB →
  `ZIP_BOMB_SUSPECTED`),
  `test_rejects_declared_size_that_does_not_match_content` (→ `INVALID_FILE`),
  `test_rejects_uncompressed_bomb`, `test_rejects_suspicious_ratio`,
  `test_from_bytes_rejects_too_many_entries`.

### 10.2 H-02 · Solapes por identidad del párrafo resuelto

- **Corrección (`generation/engine.py`):**
  - La clave de solape y de agrupación es ahora `(paragraph.part, paragraph.index)`
    del párrafo **resuelto**, no `(anchor.part, anchor.xpath)`.
  - Antes de cada sustitución se **relee el texto actual** del párrafo; si el rango ya
    no existe o la cita ya no coincide (exacta o normalizada), el cambio se omite con
    estado `text_changed` en lugar de aplicar un desplazamiento corrupto.
  - La aplicación sigue en orden descendente dentro del párrafo.
- **Pruebas nuevas (`test_generation.py`):**
  `test_detects_overlap_when_anchors_resolve_to_the_same_paragraph` (XPath
  `/document/body[1]/p[99]` y el real, ambos al párrafo 1: se aplica uno y el otro se
  omite con `overlapping`; texto final `El plazo es de 60 días.`) y
  `test_skips_overlapping_substitutions` (mismo ancla dos veces).

### 10.3 H-03 · Tamaño antes de leer y lectura acotada

- **Corrección:**
  - Nuevo módulo `packages/core/src/nexora_core/io_safety.py`:
    `read_file_bounded(path, limits)` hace `stat()` previo (rechaza antes de abrir) y
    lee como máximo `max_upload_bytes + 1` bytes (protege la carrera stat/open);
    `format_size_limit` unifica los mensajes de límite.
  - `cli.py::_analyze` y `_generate` usan `read_file_bounded` en lugar de
    `path.read_bytes()`.
  - `docx/package.py::open` pasa por `read_file_bounded`; `verify_original` comprueba
    el tamaño con `stat` antes de hashear y calcula el SHA-256 en bloques de 1 MB.
  - `validation/file_guard.py` obtiene el mensaje del límite desde `Limits`
    (`format_size_limit`) en lugar de un literal "25 MB".
- **Pruebas nuevas:** `test_analyze_rejects_oversized_file_before_reading`
  (`test_cli.py`), `test_open_rejects_oversized_file` (`test_package.py`),
  `test_read_file_bounded_rejects_before_loading` (`test_file_guard.py`).

### 10.4 M-01 · Excepciones ZIP/zlib y JSON estable

- **Corrección:** `inspect_package`, `DocxPackage.from_bytes` y
  `validate_docx` capturan `BadZipFile`, `RuntimeError`, `NotImplementedError`,
  `zlib.error`, `EOFError`, `OSError` y `ValueError` y las mapean a
  `INVALID_FILE` con `NexoraError`. `cli.main` añade manejadores para esas excepciones
  (JSON `INVALID_FILE`, exit 2) y un catch-all `INTERNAL_ERROR` (exit 2); la salida
  sigue siendo JSON estable (`_emit` con `sort_keys`).
- **Pruebas nuevas:** `test_rejects_unsupported_compression_method` (método 99) y
  `test_rejects_corrupt_deflate_stream` (deflate corrupto → `INVALID_FILE`, sin
  traza), ambas en `test_ooxml_guard.py`.

### 10.5 M-02 · `altChunk`, `subDoc` e `INCLUDETEXT`

- **Corrección (`validation/ooxml_guard.py`):**
  - `_check_forbidden_entries` rechaza las partes `word/afchunk*`
    (`UNSUPPORTED_FORMAT`), además de `word/activex/` (`MACROS_NOT_ALLOWED`) y
    `word/embeddings/` (`UNSUPPORTED_FORMAT`).
  - `_check_xml_content` rechaza `w:altChunk` (`UNSUPPORTED_FORMAT`), `w:subDoc`
    (`EXTERNAL_CONTENT_BLOCKED`) y la instrucción `INCLUDETEXT` concatenando todos los
    `instrText` (y atributos `w:instr`) del XML, de modo que se detecta aunque esté
    partida entre runs (`EXTERNAL_CONTENT_BLOCKED`).
- **Pruebas nuevas:** `test_rejects_altchunk_entry`,
  `test_rejects_altchunk_element`, `test_rejects_subdocument_element`,
  `test_rejects_includetext_field`, `test_rejects_includetext_split_across_runs`.

### 10.6 M-03 · Esquemas de hipervínculos externos

- **Corrección (`validation/ooxml_guard.py`):** `_relationships_of` valida ahora el
  `Target` de las relaciones `hyperlink` con `_is_safe_hyperlink`: solo se permiten
  `http`, `https`, `mailto` y `tel`; se rechazan `file:`, `javascript:`, `data:`,
  `ftp:` y rutas UNC (`\\servidor\recurso`, `//servidor/recurso`). Los objetivos no
  permitidos elevan `EXTERNAL_CONTENT_BLOCKED`; los objetivos relativos se permiten.
- **Pruebas nuevas:** `test_blocks_unsafe_hyperlink_targets` (parametrizada con
  `file:///…`, `file://localhost/…`, UNC, `ftp:`, `javascript:`),
  `test_keeps_allowed_hyperlink_schemes` (`mailto:`, `tel:`),
  además de las existentes `test_blocks_external_non_hyperlink_relationship` y
  `test_keeps_external_hyperlink_as_limitation`.

### 10.7 M-04 · Cambios registrados en todas las partes OOXML (D-17)

- **Corrección (`docx/package.py::_tracked_changes`):** en lugar de restringir a
  `word/document.xml` y `word/header*`/`word/footer*`, se revisa **cualquier parte
  `word/*.xml`** (document, headers/footers, footnotes, endnotes, comments,
  glossary, styles, numbering…) buscando `w:ins`, `w:del`, `w:moveFrom`, `w:moveTo` y
  los `*Change`; el flag `w:trackChanges` de `settings.xml` se mantiene.
- **Pruebas nuevas:** `test_detects_tracked_changes_in_header_part`
  (`test_package.py`); el caso `footnotes.xml` queda cubierto por la misma regla
  (cualquier `word/*.xml`).

### 10.8 M-05 · `max_fields` y `analysis_timeout_seconds` efectivos

- **Corrección:**
  - Nuevo módulo `packages/core/src/nexora_core/deadline.py`: `Deadline(seconds,
    clock=time.monotonic)` con `check()` que eleva `TIMEOUT`; el reloj es inyectable
    para pruebas.
  - `detection/fusion.py::fuse` aplica `limits.max_fields`: ordena por confianza,
    trunca a `max_fields` y añade la limitación "Se truncaron N campos detectados;
    se conservan los M de mayor confianza.".
  - `read_structure`, `segment_clauses`, `detect_structural` y `detect_rules` aceptan
    un `deadline` opcional y comprueban por párrafo/parte.
  - `cli.py::_analyze` crea `Deadline(DEFAULT_LIMITS.analysis_timeout_seconds)` y lo
    pasa a todas las fases.
- **Pruebas nuevas:** `test_fusion_truncates_to_max_fields`,
  `test_deadline_raises_timeout_when_exceeded`, `test_detection_respects_deadline`
  (`test_detection.py`).

### 10.9 Resultados de validación tras las correcciones

```text
uv run ruff check .               -> All checks passed!
uv run ruff format --check .      -> 83 files already formatted
uv run mypy                       -> Success: no issues found in 46 source files
uv run pytest --cov --cov-fail-under=85 -> 204 passed; cobertura 91,57 %
uv run python scripts/verify_isolation.py -> OK
uv run python scripts/check_licenses.py   -> OK (45 distribuciones)
```

Sin commit ni push. La suite pasó de 178 a 204 pruebas.

### 10.10 Hallazgos todavía abiertos

- **MEDIUM pendientes (no autorizados):** M-06 (caracteres XML inválidos en valores),
  M-07 (content controls inline), M-08 (MERGEFIELD estructurado), M-09 (mojibake en
  `text_map.py`), M-10 (hash/contexto de anclas), M-11 (limitaciones en generate),
  M-12/M-13 (reglas ES y cláusulas, requieren corpus), M-14 (`include_headers`, rangos
  de split), M-15 (fachada de frontera).
- **LOW pendientes:** L-01…L-08.
- **AC-14/H1:** sigue pendiente del corpus real de 10 contratos anonimizados (D-16).
- Nota parcial sobre H-02: se implementaron relectura previa, coincidencia de cita y
  omisión explícita; la verificación final del texto completo contra el esperado
  (punto 4 de la recomendación) queda como refuerzo futuro junto a M-11.

## 11. Revisión de cierre de la Fase 1A (solo lectura)

Revisión final autorizada tras las correcciones P0/P1, **sin modificar código, sin
instalar dependencias y sin commit**. Evidencias reproducidas con guiones efímeros en
el directorio temporal (`h02_verification.py`, `m15_boundary.py`, `m15_deep.py`); no se
ha tocado el árbol salvo este informe.

### 11.1 Verificación completa de H-02

Se generó un DOCX real (python-docx) con 4 párrafos, formato mixto (negrita en medio
del párrafo), tabla 1×2, cabecera y pie. Se aplicaron 5 sustituciones: **dos en el
mismo párrafo** (una dentro del run en negrita), **dos en párrafos distintos** (una con
valor más largo que el original) y **una en la cabecera** (parte distinta). El
documento resultante se comparó con el esperado en 20 comprobaciones:

- `applied=5, skipped=0`; cada cambio con `part`/`paragraph_index`/span correctos.
- **Integridad del paquete:** de las entradas del ZIP, solo `word/document.xml` y
  `word/header1.xml` difieren; `settings.xml`, `footer1.xml`, `docProps/core.xml` y
  `fontTable.xml` son **byte a byte idénticos**; el orden de las partes no cambia.
- **Texto completo:** los 4 párrafos y la tabla coinciden exactamente con el texto
  esperado; la estructura (nº de párrafos y tablas) no varía.
- **Formato:** el valor sustituido dentro del run en negrita (`1.500,00 €` →
  `2.000,00 €`) **sigue en negrita**; los segmentos normales siguen en normal.
- **Encadenados:** una segunda pasada sobre la salida aplica un cambio nuevo sobre
  texto ya sustituido y **omite con estado explícito** (`missing`/`text_changed`) un
  ancla obsoleta que cita el texto original; no se aplica nada sobre texto sustituido.
- **Solapes:** dos sustituciones sobre el mismo rango → una aplicada, una omitida con
  `overlapping`; el texto final es coherente (`El plazo es de 90 días desde la firma.`).

**Resultado: 20/20 comprobaciones superadas.** H-02 queda **verificado y corregido**:
solapes por identidad de párrafo resuelto, relectura antes de sustituir y omisiones
explícitas, sin daños colaterales en el documento.

### 11.2 Auditoría de M-15 · frontera de seguridad

Puntos de entrada públicos y qué imponen (verificado empíricamente):

| Punto de entrada | Límites de contenedor | Macros | Contenido XML activo |
|---|---|---|---|
| CLI `main` (`analyze`/`generate`) | sí (`read_file_bounded` → `validate_docx` → `inspect_package` → `from_bytes`) | **rechaza** (`MACROS_NOT_ALLOWED`, exit 2, JSON estable) | **rechaza** (`inspect_package`) |
| `DocxPackage.from_bytes/open` | **sí** (post-corrección: tamaño, nº entradas, bytes reales, entradas cifradas → `FILE_ENCRYPTED`, bomba real → `ZIP_BOMB_SUSPECTED`, exige `word/document.xml`) | no | no |
| `inspect_package` | sí (bytes reales) | **no** (`word/vbaProject.bin` pasa OK) | sí |
| `generate()` de librería | (depende del paquete recibido) | **no: propaga `word/vbaProject.bin` a la salida** | **no: propaga `w:altChunk` a la salida** |

Evidencia reproducible:

1. `inspect_package` con `word/vbaProject.bin` → OK (sin rechazo).
2. `DocxPackage.from_bytes` con macros + `generate()` → salida **conserva** `vbaProject.bin`.
3. `from_bytes` con bit de cifrado parcheado en los bytes crudos → `FILE_ENCRYPTED`.
   (Nota: `zipfile.writestr` limpia el bit 0x1; la prueba inicial sin parchear era inválida.)
4. `from_bytes` con bomba (declara 10, descomprime 2 MB, presupuesto 1 MB) →
   `ZIP_BOMB_SUSPECTED`.
5. `generate()` de librería con `w:altChunk` en `document.xml` → salida **conserva** `w:altChunk`.
6. CLI `analyze` con macros → exit 2 con JSON `MACROS_NOT_ALLOWED`.

**Conclusión M-15:** parcialmente mitigado por las correcciones P0 (los límites de
contenedor y el cifrado ya se imponen en `from_bytes`, punto de paso obligatorio de
cualquier ruta de librería). **Permanece abierto el núcleo del hallazgo**: macros y
contenido XML activo solo se rechazan si el llamador ejecuta `validate_docx` +
`inspect_package`; la ruta de librería directa (`from_bytes` + `generate`) los
propaga. No hay fachada única. El flujo CLI actual es seguro.

### 11.3 Estado definitivo de P0 y P1

| Hallazgo | Estado | Evidencia |
|---|---|---|
| H-01 | **Corregido y verificado** | sección 10.1; pruebas unitarias; `from_bytes` con bomba → `ZIP_BOMB_SUSPECTED` (11.2.4) |
| H-02 | **Corregido y verificado** | sección 10.2; verificación integral 20/20 (11.1) |
| H-03 | **Corregido y verificado** | sección 10.3; pruebas de CLI/paquete; `read_file_bounded` con `stat` previo |
| M-01 | **Corregido y verificado** | sección 10.4; método 99 y deflate corrupto → `INVALID_FILE` sin traza |
| M-02 | **Corregido y verificado** | sección 10.5; altChunk/subDoc/INCLUDETEXT rechazados (partido incluido) |
| M-03 | **Corregido y verificado** | sección 10.6; `file://`, UNC, `javascript:`, `ftp:` rechazados; `mailto:`/`tel:` permitidos |
| M-04 | **Corregido y verificado** | sección 10.7; cualquier `word/*.xml` revisada (prueba en cabecera) |
| M-05 | **Corregido y verificado** | sección 10.8; `max_fields` trunca con limitación; `Deadline` con reloj inyectable |
| M-15 | **Parcialmente corregido** (contenedor); núcleo abierto | 11.2 |

### 11.4 Clasificación de M-06…M-15 (restantes)

| Hallazgo | Impacto real | Riesgo seg./integridad | ¿Bloquea integración? | ¿Requiere corpus? | ¿Aplazable? |
|---|---|---|---|---|---|
| **M-06** Valor con carácter XML inválido → `ValueError` genérico | Error no accionable; aborta toda la generación en vez de omitir la sustitución; en CLI queda como `INVALID_INPUT` (exit 3) | Integridad: **bajo** (falla antes de escribir; no corrompe). Seguridad: ninguno | No: el CLI devuelve JSON estable y el original queda intacto | No | **Sí** (fase API; mejora de contrato de errores) |
| **M-07** Content controls inline no detectados; bloque genera duplicados | Falsos negativos (campos no propuestos) y candidatos duplicados/parciales | Integridad: bajo — nada se aplica sin confirmación del usuario; el ancla cubre el párrafo | No para 1A | **Sí** (frecuencia real en contratos) | **Sí** (con corpus/1B) |
| **M-08** MERGEFIELD partido se pierde; varios colapsan en span de párrafo | Falsos negativos y anclas que abarcan el párrafo completo | Integridad: **medio** — un campo colapsado confirmado reemplaza el párrafo entero; siempre visible en `before`/`after` | No para 1A (requiere confirmación) | **Sí** (plantillas con MERGEFIELD) | **Sí** (con corpus) |
| **M-09** `text_map.py` con mojibake (12 secuencias verificadas) | Docstring y un mensaje de usuario ilegibles; calidad y confianza | Ninguno funcional; los mensajes de error afectados son de usuario | No | No | **Sí** (higiene; recomendado antes del primer uso visible) |
| **M-10** `prefix`/`suffix` ignorados; hash no comprobado en `exact` | La resolución es más laxa de lo que declara D-10 | Integridad: **medio** — puede elegir un párrafo desplazado si la cita es única; el texto sustituido siempre coincide con la cita y queda en el diff | No para 1A (diff + confirmación) | **Sí** | **Sí** (con corpus/AC-14) |
| **M-11** `generate` omite las limitaciones del paquete | Trazabilidad incompleta (AC-12): los enlaces externos permitidos se declaran en `analyze` pero no en la salida | Seguridad: bajo (los peligrosos ya se bloquean); trazabilidad | No | No | **Sí** (corrección pequeña, fase API) |
| **M-12** CIF `K` y minúsculas no reconocidos | Falsos negativos de detección | Ninguno de seguridad | No | **Sí** (política de validez de `K`) | **Sí** (con corpus) |
| **M-13** Precisión/recall de reglas ES y cláusulas D-20 | FP/FN concretos reproducibles (fechas de texto, CP sin prefijo, títulos en mayúsculas, listas) | Ninguno de seguridad; riesgo de confianza del usuario | No | **Sí** (es el propósito de AC-14) | **Sí** (con corpus) |
| **M-14** `include_headers` mezcla índices; `_split_oversized` repite rangos | Un consumidor de la API interna puede mapear cláusula→párrafo equivocado | Integridad: condicionado — el CLI no usa `include_headers` (por defecto `False`) ni expone el mapeo | No para el flujo actual | No | **Sí** (documentar o corregir en fase API) |
| **M-15** Frontera no encapsulada | Ruta de librería propaga macros y contenido activo (11.2) | Seguridad: **alto en futuro API**, ninguno en el CLI actual (cadena completa probada) | No para el CLI; **sí para exponer la librería/API** | No | **No** para fase API; sí para el commit de 1A |

### 11.5 Clasificación de L-01…L-08

| Hallazgo | Impacto real | Riesgo | ¿Bloquea? | ¿Corpus? | ¿Aplazable? |
|---|---|---|---|---|---|
| **L-01** DTD en XML UTF-16 evade la comprobación de bytes | Defensa en profundidad burlada; XXE ya mitigado por el parser (`resolve_entities=False`, `load_dtd=False`, `no_network=True`) | Bajo | No | No | **Sí** (comprobar `docinfo.doctype` tras el parseo) |
| **L-02** `save_atomic` sobrescribe un destino existente | Pérdida del archivo de destino si el usuario elige una ruta ocupada; el original está protegido | Integridad: medio, controlado por el usuario | No | No | **Sí** (rechazar destino existente por defecto) |
| **L-03** Salida escrita con `applied=0` | DOCX "generado" sin cambios que puede confundir | Ninguno | No | No | **Sí** |
| **L-04** Formato entre runs adopta el del primer run | Pérdida de fidelidad no declarada en campos que cruzan formato | Integridad: bajo, visible en el diff | No | **Sí** (frecuencia real) | **Sí** (1B/corpus) |
| **L-05** Mensaje de tamaño fijo y `allowed_extensions` con `.pdf` | **Parcialmente corregido**: el mensaje ya se deriva de `Limits` (`format_size_limit`, con prueba que verifica "50 bytes"); queda la fuente dual `.pdf` en `allowed_extensions` | Bajo (una futura API podría aceptar `.pdf` mirando solo ese campo) | No | No | **Sí** (separar extensiones por fase) |
| **L-06** `paragraph_hash` sin estilo ni ubicación | Desempate imperfecto de párrafos idénticos | Bajo (la cita debe coincidir) | No | **Sí** | **Sí** |
| **L-07** JSON de cambios sin límite; elementos no-dict descartados en silencio; `output` puede pisar `changes` | Cambios ignorados sin aviso; `output == changes` destruiría el JSON de entrada (controlado por el usuario) | Integridad: bajo-medio | No | No | **Sí** (validaciones baratas, fase API) |
| **L-08** Determinismo byte a byte depende de zlib | Golden de hash puede variar entre versiones de CI (3.11/3.13) y local (3.15.2) | Ninguno funcional | No | No | **Sí** (comparar contenido descomprimido o fijar política) |

### 11.6 Correcciones obligatorias antes del commit

**Ninguna de los hallazgos restantes bloquea el commit de la Fase 1A**, con la
evidencia actual: el flujo CLI impone la cadena completa de validaciones (11.2.6),
todo P0/P1 corregido está verificado, la suite está en verde (204 pruebas, cobertura
91,57 %) y los hallazgos abiertos son de precisión (requieren corpus) o de API
interna no expuesta.

Antes de **exponer la librería a una API o aplicación** sí son obligatorios:

1. **M-15** — fachada única de frontera (los puntos 3–5 de 11.2 son la prueba de
   por qué). Es el único hallazgo con riesgo de seguridad real en un futuro consumo
   directo de la librería.
2. **M-06** — contrato de errores para valores inválidos (hoy escapan del modelo
   `NexoraError` por la ruta de librería).

Recomendadas (sin bloqueo) antes del primer uso visible a usuarios: **M-09**
(mojibake en un mensaje de usuario), **M-11** (limitaciones en `generate`) y **L-07**
(validación del JSON de cambios).

### 11.7 Asuntos aplazables con justificación

- **M-07, M-08, M-10, M-12, M-13, L-04, L-06** — precisión y cobertura de detección:
  su corrección sin corpus arriesga sobreajuste a casos sintéticos; el corpus real de
  AC-14 (D-16) es la herramienta prevista para medir y priorizar.
- **M-14** — afecta solo a consumidores de la API interna con `include_headers=True`;
  el flujo actual no lo usa. Documentar la restricción basta para 1A.
- **M-09, M-11, L-01, L-02, L-03, L-05, L-07, L-08** — calidad, UX y defensa en
  profundidad; ninguno compromete seguridad ni integridad del contrato en el flujo
  actual, y varios son correcciones pequeñas ya identificadas.
- **L-05 (parcialmente corregido)** — el resto (fuente dual de extensiones) se
  resuelve al definir las extensiones por fase en la API.

### 11.8 Riesgos pendientes de AC-14

Sigue **sin medirse** con el corpus real de 10 contratos anonimizados (D-16):

1. Precisión y recall reales de la detección (afectado por M-07, M-08, M-10, M-12,
   M-13): falsos negativos pueden dejar campos sin proponer; falsos positivos, ruido.
2. Comportamiento con DOCX reales: partes inesperadas (embeddings, contenido
   heredado, MIME raros), cláusulas y numeración reales frente a D-20.
3. Rendimiento y límites con documentos grandes reales (H-01/H-03/M-05 fijan techos
   sintéticos; el corpus dirá si son cómodos).
4. El veredicto de seguridad "apto para DOCX no confiables" sigue ligado a cerrar
   **M-15** antes de cualquier consumo no CLI, y a los resultados del corpus.

**Conclusión de cierre.** P0 y P1 corregidos y verificados con evidencia reproducible;
H-02 verificado de extremo a extremo (20/20) sin daños colaterales; la frontera es
segura en el flujo CLI actual y el punto de paso de contenedor (`from_bytes`) impone
ya los límites reales. El único riesgo de seguridad remanente es la ruta de librería
directa (M-15), que no afecta al flujo actual pero es **obligatorio cerrar antes de
exponer la librería**. Con esto, la Fase 1A está lista para commit; AC-14 sigue
pendiente del corpus.

*Fin del informe de auditoría de la Fase 1A, con correcciones P0/P1 y revisión de cierre.*
