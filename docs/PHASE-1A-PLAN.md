# Plan de la Fase 1A · Núcleo DOCX

> **Versión:** 1.0 · **Fecha:** 2026-12-03 · **Estado:** T0–T17 implementadas; resultados en
> [`PHASE-1A-REPORT.md`](PHASE-1A-REPORT.md). AC-14 pendiente del corpus real (D-16).
>
> **Alcance:** un núcleo Python independiente que importa, analiza, detecta campos y
> cláusulas, y genera un DOCX fiel. Sin web, sin API y **sin PDF**.
> **Decisiones aplicadas:** D-10, D-15, D-16, D-17, D-18, D-19 y D-20
> (`docs/DECISIONS.md` §2). Las decisiones siguen siendo la referencia normativa.

---

## 1. Objetivo y no objetivos

**Objetivo.** Demostrar, sin interfaz, que NEXORA puede tomar un contrato DOCX real,
localizar sus campos y cláusulas, y producir un documento nuevo con los valores
cambiados **sin tocar nada fuera de los rangos confirmados** y sin modificar el
original.

**No objetivos de 1A**

- Render o exportación PDF (D-15, pasa a 1B).
- Invocar LibreOffice desde el núcleo o la API.
- Interfaz web, endpoints nuevos o cambios en el contrato OpenAPI.
- Persistencia en base de datos, jobs, cuentas o autenticación (Fase 2).
- Detección por IA, OCR o servicios externos (ADR-0008).
- Aceptar cambios registrados, quitar protecciones o limpiar metadatos (D-17…D-19).

**Principio rector.** El original es inmutable y ninguna sustitución se aplica sin
confirmación. Si una garantía no se puede demostrar con un test, no se promete.

---

## 2. Estructura prevista dentro de `nexora_core`

```
packages/core/src/nexora_core/
├─ validation/
│  ├─ file_guard.py        # extensión, magic bytes, tamaño, cifrado, macros
│  └─ ooxml_guard.py       # zip bomb, entradas, relaciones externas, parsing seguro
├─ docx/
│  ├─ package.py           # OPC: partes, cambios registrados, protección, docProps
│  ├─ text_map.py          # carácter → (run, offset)
│  ├─ structure.py         # párrafos, tablas, secciones, headers/footers, numeración
│  ├─ clauses.py           # segmentación por estilos y numeración (D-20)
│  └─ anchor.py            # ancla híbrida y resolución (D-10)
├─ detection/
│  ├─ structural.py        # placeholders, content controls, campos de formulario
│  ├─ rules_es.py          # fechas, importes, NIF/NIE/CIF, IBAN, teléfono, email, CP
│  └─ fusion.py            # deduplicación, puntuación y confianza
├─ generation/
│  ├─ engine.py            # sustitución quirúrgica y escritura atómica
│  ├─ metadata.py          # preservación de docProps (D-19)
│  └─ diff.py              # resumen legible de cambios
└─ cli.py                  # `python -m nexora_core.cli analyze|generate`
```

`nexora_core` sigue sin importar FastAPI, SQLAlchemy, `requests` ni red
(`scripts/verify_isolation.py` lo comprueba).

---

## 3. Criterios de aceptación

Cada criterio debe quedar demostrado por un test automatizado o por evidencia
versionada. AC-14 es el único que no puede cerrarse en 1A (D-16).

| ID | Criterio | Verificación |
|---|---|---|
| AC-1 | **Original inmutable.** El hash del archivo de entrada no cambia tras analizar ni generar; nunca se escribe in-place; la salida es un archivo nuevo con hash propio | Test que compara SHA-256 antes/después y detecta cualquier escritura sobre el original |
| AC-2 | **Rechazo de archivos no admitidos.** `.doc`, `.docm`, `.dotm`, cifrados, con macros o que no son ZIP/OPC válidos se rechazan con código estable y sin traza | Corpus malicioso + tabla de códigos esperados |
| AC-3 | **Rechazo de cambios registrados y documentos protegidos** (D-17, D-18), con mensaje humano y sin intentar modificarlos | Fixtures con `w:ins`/`w:del`, `w:documentProtection` y contraseña |
| AC-4 | **Defensas OPC.** Zip bomb, exceso de entradas, ratio de compresión, relaciones externas y XML con entidades/red se bloquean | Fixtures adversariales; `lxml` con `resolve_entities=False`, `no_network=True` |
| AC-5 | **Mapa de texto correcto** con runs partidos, tabulaciones, saltos, `w:sdt`, `w:instrText` y campos de formulario | Fixtures + property-based tests con `hypothesis` |
| AC-6 | **Estructura preservada.** Párrafos, tablas (anidadas), secciones, headers/footers y numeración se detectan y sobreviven a la generación | Comparación estructural y golden files |
| AC-7 | **Segmentación de cláusulas** (D-20) con confianza, extracto y límites redefinibles | Fixtures con estilos, numeración multinivel y cláusulas sin estilo |
| AC-8 | **Detección con confianza.** Capas estructural y de reglas ES fusionadas, deduplicadas y sin aplicar nada automáticamente | Corpus etiquetado (sintético) con precisión/recall medidos |
| AC-9 | **Sustitución quirúrgica.** Se conservan `rPr`/`pPr`, estilos, numeración, tablas, bordes, headers/footers y `sectPr`; el contenido fuera de rango es idéntico | Comparación carácter a carácter fuera de rango + inspección XML |
| AC-10 | **Determinismo y metadatos.** Dos ejecuciones con la misma entrada y valores producen el mismo SHA-256; `docProps` se conserva (D-19) | Doble ejecución + igualdad de `core.xml`, `app.xml` y `custom.xml` |
| AC-11 | **Ancla duradera** (D-10): reancla tras reanálisis; si es ambigua, exige confirmación y no aplica | Tests de reanclaje válido, desplazado y ambiguo |
| AC-12 | **Diff y limitaciones.** Se produce un resumen legible de cambios y una lista de limitaciones antes de exportar | Golden de diff + casos con cuadros de texto y fuentes ausentes |
| AC-13 | **CLI offline.** `python -m nexora_core.cli analyze <docx>` y `... generate <docx> <json>` funcionan sin red y emiten JSON estable | Test de extremo a extremo con fixture y comparación de esquema |
| AC-14 | **Corpus real (pendiente, D-16).** 10 contratos anonimizados: estructura ≥ 95 %, recall estructural ≥ 90 %, recall de reglas ≥ 80 % | Se medirá cuando el corpus se aporte; bloquea H1, no el código de 1A |

**Puertas de calidad permanentes:** Ruff y Mypy limpios, cobertura de `nexora_core`
≥ 85 %, aislamiento verificado y ninguna dependencia con licencia bloqueada.

---

## 4. Tareas

Estimación para un desarrollador a tiempo completo. Total ≈ **24 días laborables**
(4–5 semanas), sin contar 1B.

| ID | Tarea | Entregable | AC | Días |
|---|---|---|---|---|
| T0 | Cerrar documentación y decisiones | `docs/DECISIONS.md`, este plan, roadmap v0.2 | — | 1 |
| T1 | Preparar dependencias y andamiaje | `python-docx`, `lxml`, `hypothesis` en `pyproject`; paquete `validation/`; fixtures base | — | 1 |
| T2 | Guarda de archivo | `file_guard.py`: extensión, magic bytes, tamaño, cifrado, macros | AC-2 | 2 |
| T3 | Guarda OOXML | `ooxml_guard.py`: zip bomb, entradas, ratio, relaciones externas, parsing seguro | AC-4 | 2 |
| T4 | Inspección del paquete | `package.py`: partes, cambios registrados, protección, inventario de `docProps` | AC-3, AC-10 | 2 |
| T5 | Mapa de texto | `text_map.py`: carácter → `(run, offset)`, `sdt`, `instrText`, tabs, saltos | AC-5 | 3 |
| T6 | Estructura | `structure.py`: párrafos, tablas anidadas, secciones, headers/footers, numeración | AC-6 | 2 |
| T7 | Cláusulas | `clauses.py`: estilos, numeración, mayúsculas, confianza y límites manuales | AC-7 | 2 |
| T8 | Anclas | `anchor.py`: construcción, resolución en cascada y versionado | AC-11 | 2 |
| T9 | Detección estructural | `structural.py`: placeholders, `w:sdt`, `MERGEFIELD`, huecos | AC-8 | 2 |
| T10 | Reglas ES | `rules_es.py`: fechas, importes, NIF/NIE/CIF, IBAN, teléfono, email, CP, direcciones | AC-8 | 3 |
| T11 | Fusión y confianza | `fusion.py`: solapamientos, deduplicación, puntuación y niveles | AC-8 | 1 |
| T12 | Motor de generación | `engine.py`: sustitución por runs, `rPr`, limpieza de runs vacíos, escritura atómica | AC-1, AC-9 | 3 |
| T13 | Metadatos | `metadata.py`: preservación de `docProps` y determinismo | AC-10 | 1 |
| T14 | Diff | `diff.py`: resumen legible por campo y cláusula | AC-12 | 1 |
| T15 | Catálogo de errores | Nuevos códigos (`TRACKED_CHANGES_PRESENT`, `DOCUMENT_PROTECTED`, …) y mensajes | AC-2, AC-3 | 1 |
| T16 | CLI | `cli.py`: `analyze` y `generate` con JSON estable, sin red | AC-13 | 1 |
| T17 | Corpus y golden files | Fixtures sintéticos, golden de salida y suite de integridad | AC-5…AC-12 | 3 |

**Orden de ejecución.** T1 → T2/T3 → T4 → T5/T6 → T7/T8 → T9/T10/T11 → T12/T13/T14 →
T15/T16 → T17, con pruebas escritas junto a cada módulo (no al final).

**Riesgo de estimación:** T5 y T12 concentran la incertidumbre real (runs partidos y
preservación de formato). Si T5 supera 4 días, se revisa el plan antes de seguir.

---

## 5. Riesgos OOXML y política

| Riesgo | Ejemplo | Política en 1A |
|---|---|---|
| Runs partidos | `{{NOM` + `BRE}}` con distinto formato | Mapa de caracteres y partición de runs clonando `rPr` |
| Content controls anidados | `w:sdt` dentro de `w:sdt` | Se detectan y rellenan en `w:sdtContent`; anidamiento probado |
| Tablas anidadas | Tabla dentro de celda | Se recorren por profundidad; nunca se aplana |
| Campos en headers/footers | `MERGEFIELD` en el pie | Se incluyen en el análisis y en la sustitución |
| Numeración multinivel | `1.2.3` con `numbering.xml` | Solo se lee para segmentar; **nunca** se reescribe la numeración |
| `w:instrText` / códigos de campo | `PAGE`, `MERGEFIELD` | Se preservan; se rellena el resultado cuando aplica |
| Cuadros de texto, SmartArt, formas | Texto no fiable | Se listan como limitación; no se editan |
| `mc:AlternateContent` | Contenido duplicado por compatibilidad | Se elige la rama soportada y se documenta |
| Notas al pie / finales | Campos en notas | Fuera del alcance de edición en 1A; se listan si aparecen |
| `docProps` | Autor, empresa, propiedades | Se preservan íntegros (D-19) |

**Regla común:** lo que no se comprende no se reescribe. Se conserva y, si afecta al
resultado, se declara como limitación (RN-05).

---

## 6. Validación de la fase

| Comprobación | Cómo |
|---|---|
| Unitarias y property-based | `pytest` + `hypothesis` sobre mapa de texto, anclas y reglas |
| Golden files | DOCX de entrada/salida versionados; comparación estructural y de hash |
| Integridad fuera de rango | Comparación de texto y XML fuera de los rangos confirmados |
| Corpus malicioso | ZIP bomb, macros, cifrado, XXE, relaciones externas |
| Determinismo | Doble ejecución y comparación de SHA-256 |
| Aislamiento | `scripts/verify_isolation.py` |
| Licencias | `scripts/check_licenses.py` |
| Cobertura | ≥ 85 % en `nexora_core` |

**Cierre de 1A.** Todos los AC salvo AC-14, con evidencia en el informe de fase. El
hito **H1** (fidelidad en contratos reales) sigue abierto hasta recibir el corpus.

---

## 7. Bloqueos y dependencias

| Elemento | Estado | Efecto |
|---|---|---|
| Aprobación de las decisiones D-10, D-15…D-20 | ✅ 2026-12-03 | Desbloquea el plan |
| Fase 0 cerrada y CI en verde | ✅ runs `47005055026` y `47005523417` | Sin deuda previa |
| Autorización para implementar T0–T17 | ✅ 2026-12-03 | Implementación completada |
| Corpus real de 10 contratos (D-16) | ⏳ pendiente | Bloquea AC-14 y H1; no bloquea el código |
| Estrategia de fuentes PDF | ⏳ abierta | Solo afecta a 1B |
| Ampliación de dependencias (`python-docx`, `lxml`, `hypothesis`) | ✅ instaladas en T1 | `lxml` 6.2.1, `python-docx` 1.2.0, `hypothesis` 6.170.27 |

---

*Fin del plan. La implementación se ejecutó tras la autorización expresa del 2026-12-03; los resultados están en [`PHASE-1A-REPORT.md`](PHASE-1A-REPORT.md).*
