# Informe de la Fase 1A · Núcleo DOCX

- **Fecha:** 2026-12-03
- **Estado:** **T0–T17 implementadas y verificadas en local**. AC-1…AC-13 demostrados
  con pruebas automatizadas; **AC-14 pendiente** del corpus real (D-16).
- **Alcance ejecutado:** núcleo Python de importación, análisis, segmentación,
  detección, anclaje y generación DOCX. Sin web, sin API, sin PDF y sin LibreOffice.
- **Commit/push:** no realizados; los cambios quedan en el árbol de trabajo.

---

## 1. Qué se ha construido

| Área | Resultado |
|---|---|
| Validación de entrada | Extensión, tamaño, firma ZIP/CFB, cifrado, macros, partes obligatorias |
| Defensas OPC | Zip bomb, número de entradas, ratio, rutas peligrosas, duplicados, ActiveX, incrustados, relaciones externas, DTD y XML inválido |
| Paquete DOCX | Partes en memoria, orden estable, `docProps`, cabeceras/pies, cambios registrados, protección, escritura atómica |
| Mapa de texto | Carácter → `(run, offset)`, runs partidos, `w:sdt`, `w:instrText`, tabulaciones, saltos y campos |
| Estructura | Párrafos, tablas anidadas, secciones, cabeceras/pies, numeración y limitaciones |
| Cláusulas | Segmentación por estilo, numeración y mayúsculas, con confianza y límites redefinibles |
| Anclas | Ancla híbrida (`char_span` + `xpath` + `quote` + `paragraph_hash`) y resolución en cascada |
| Detección | Placeholders, content controls, `MERGEFIELD`, huecos y reglas ES |
| Fusión | Deduplicación, solapamientos por confianza y niveles alto/medio/bajo |
| Generación | Sustitución quirúrgica por runs, conservación de `rPr`/`pPr`, escritura atómica y original inmutable |
| Metadatos | `docProps` preservado byte a byte y serialización determinista |
| Diff y CLI | Resumen legible, limitaciones y comandos `analyze`/`generate` sin red |

### Estructura creada

```
packages/core/src/nexora_core/
├─ validation/
│  ├─ file_guard.py        # extensión, firma, tamaño, cifrado, macros
│  └─ ooxml_guard.py       # zip bomb, entradas, relaciones externas, parsing seguro
├─ docx/
│  ├─ package.py           # OPC, cambios registrados, protección, docProps
│  ├─ text_map.py          # carácter → (run, offset) y sustitución por rangos
│  ├─ structure.py         # párrafos, tablas, secciones, headers/footers, numeración
│  ├─ clauses.py           # segmentación D-20
│  └─ anchor.py            # ancla híbrida y resolución D-10
├─ detection/
│  ├─ structural.py        # placeholders, content controls, MERGEFIELD, huecos
│  ├─ rules_es.py          # fechas, importes, NIF/NIE/CIF, IBAN, teléfono, email, CP, dirección
│  └─ fusion.py            # deduplicación, solapamientos y confianza
├─ generation/
│  ├─ engine.py            # sustitución y escritura atómica
│  ├─ metadata.py          # preservación de docProps (D-19)
│  └─ diff.py              # resumen legible de cambios
└─ cli.py                  # python -m nexora_core.cli analyze|generate
```

`errors.py` se amplió con los códigos estables `TRACKED_CHANGES_PRESENT`,
`DOCUMENT_PROTECTED`, `EXTERNAL_CONTENT_BLOCKED`, `ANCHOR_INVALID` y
`ANCHOR_AMBIGUOUS`.

### Pruebas añadidas

```
packages/core/tests/
├─ _docx_builders.py       # fixtures DOCX válidos y adversariales
├─ test_file_guard.py      # AC-2
├─ test_ooxml_guard.py     # AC-4
├─ test_package.py         # AC-3, AC-10
├─ test_text_map.py        # AC-5
├─ test_structure.py       # AC-6
├─ test_clauses.py         # AC-7
├─ test_anchor.py          # AC-11
├─ test_detection.py       # AC-8
├─ test_generation.py      # AC-1, AC-9, AC-10, AC-12
├─ test_cli.py             # AC-13
└─ test_properties.py      # property-based con hypothesis
```

---

## 2. Dependencias incorporadas

| Dependencia | Versión resuelta | Uso |
|---|---|---|
| `lxml` | 6.2.1 | Parsing OOXML seguro y serialización (runtime) |
| `python-docx` | 1.2.0 | Construcción de fixtures válidos en pruebas (dev) |
| `hypothesis` | 6.170.27 | Property-based tests de mapa de texto y anclas (dev) |
| `lxml-stubs` | 0.5.1 | Tipado de `lxml` para Mypy (dev) |

Todas las licencias pasan `scripts/check_licenses.py`. No se instaló nada de PDF,
OCR, red o servicios externos.

---

## 3. Tareas T0–T17

| ID | Estado | Resultado real |
|---|---|---|
| T0 | ✅ | Documentación y decisiones cerradas antes de esta fase |
| T1 | ✅ | `pyproject` con `lxml`, `python-docx`, `hypothesis`, `lxml-stubs`; lockfile actualizado |
| T2 | ✅ | `file_guard.py` + 12 pruebas de rechazo |
| T3 | ✅ | `ooxml_guard.py` + 16 pruebas adversariales |
| T4 | ✅ | `package.py` + inspección, protección, cambios registrados y escritura atómica |
| T5 | ✅ | `text_map.py` + runs partidos, `sdt`, `instrText`, tabs, saltos y property tests |
| T6 | ✅ | `structure.py` + tablas anidadas, secciones, cabeceras/pies y numeración |
| T7 | ✅ | `clauses.py` + estilos, numeración, mayúsculas, confianza y límites |
| T8 | ✅ | `anchor.py` + cascada exacta, desplazada, hash, ambigua e inválida |
| T9 | ✅ | `structural.py` + placeholders, content controls, `MERGEFIELD` y huecos |
| T10 | ✅ | `rules_es.py` + validadores de dígito de control y reglas ES |
| T11 | ✅ | `fusion.py` + deduplicación, solapamientos y niveles de confianza |
| T12 | ✅ | `engine.py` + sustitución por runs, `rPr`, limpieza, rechazo de solapes y escritura atómica |
| T13 | ✅ | `metadata.py` + `docProps` preservado y determinismo |
| T14 | ✅ | `diff.py` + resumen legible y limitaciones |
| T15 | ✅ | Catálogo de errores ampliado y mensajes humanos |
| T16 | ✅ | `cli.py` + `analyze`/`generate` con JSON estable |
| T17 | ✅ | Fixtures sintéticos, golden de comportamiento y suite de integridad |

---

## 4. Criterios de aceptación

| AC | Estado | Evidencia |
|---|---|---|
| AC-1 | ✅ | `test_generates_a_new_document_without_touching_the_original`: hash del original igual antes/después y salida nueva |
| AC-2 | ✅ | `test_file_guard.py`: `.doc`, `.docm`, `.pdf`, cifrado, macros, ZIP inválido y vacío |
| AC-3 | ✅ | `test_package.py` y `test_generation.py`: `w:ins`, `w:trackChanges`, `documentProtection` y `writeProtection` |
| AC-4 | ✅ | `test_ooxml_guard.py`: bombas, entradas peligrosas, duplicados, ActiveX, incrustados, relaciones externas, DTD y XML roto |
| AC-5 | ✅ | `test_text_map.py` + `test_properties.py`: runs partidos, tabs, saltos, `sdt`, `instrText` y campos |
| AC-6 | ✅ | `test_structure.py`: párrafos, tablas anidadas, secciones, cabeceras/pies, numeración y limitaciones |
| AC-7 | ✅ | `test_clauses.py`: estilos, numeración, mayúsculas, fallback, split y límites |
| AC-8 | ✅ | `test_detection.py`: capas estructural/reglas, validadores, fusión y confianza |
| AC-9 | ✅ | `test_generation.py`: formato de run conservado, cabeceras, tablas anidadas, content controls y texto esperado |
| AC-10 | ✅ | `test_generation.py`: doble ejecución con mismo SHA-256 y `docProps` idéntico |
| AC-11 | ✅ | `test_anchor.py`: exacta, desplazada, hash, ambigua, perdida e inválida |
| AC-12 | ✅ | `test_generation.py`: `diff_payload`, `render_diff` y limitaciones |
| AC-13 | ✅ | `test_cli.py` + ejecución manual de `python -m nexora_core.cli analyze` |
| AC-14 | ⏳ | Pendiente del corpus real de 10 contratos (D-16); no bloquea el código |

---

## 5. Validaciones ejecutadas

| Comprobación | Comando | Resultado |
|---|---|---|
| Ruff lint | `uv run ruff check .` | **OK** |
| Ruff formato | `uv run ruff format --check .` | **78 archivos OK** |
| Mypy | `uv run mypy` | **OK, 43 archivos** |
| Pruebas + cobertura | `uv run pytest --cov --cov-report=term-missing --cov-fail-under=85` | **178 passed**, cobertura **92,13 %** |
| Aislamiento | `uv run python scripts/verify_isolation.py` | **OK** |
| Licencias | `uv run python scripts/check_licenses.py` | **OK, 45 distribuciones** |
| CLI de extremo a extremo | `uv run python -m nexora_core.cli analyze <docx>` | **exit 0**, JSON estable |

Entorno local de ejecución: Python 3.15.2. El CI mantiene la matriz Python
3.11/3.13; el código usa solo APIs disponibles desde 3.11.

---

## 6. Decisiones aplicadas

| Decisión | Aplicación real |
|---|---|
| D-10 | Ancla híbrida con resolución en cascada; la ambigüedad se devuelve como estado y nunca se aplica |
| D-15 | No se invoca LibreOffice ni se genera PDF; el render queda para 1B |
| D-16 | AC-14 y H1 siguen abiertos hasta recibir el corpus real |
| D-17 | Los cambios registrados se rechazan con `TRACKED_CHANGES_PRESENT`; los comentarios no se tocan |
| D-18 | Los documentos protegidos se rechazan con `DOCUMENT_PROTECTED`; no se desprotegen |
| D-19 | `docProps` se copia byte a byte y no se escriben fechas nuevas |
| D-20 | La segmentación de cláusulas incluye estilos, numeración, mayúsculas, confianza y límites redefinibles |

---

## 7. Pendientes y límites

| Elemento | Estado | Efecto |
|---|---|---|
| Corpus real de 10 contratos anonimizados | ⏳ pendiente (D-16) | Bloquea AC-14 y H1; no bloquea el código |
| Medición de precisión/recall real | ⏳ pendiente | Se hará con el corpus |
| PDF/render y LibreOffice | ⏳ Fase 1B | Fuera del alcance de 1A |
| D-04, D-05, D-07, D-08 y D-09 | ⏳ abiertas según fase | No afectan a 1A |
| Commit y push | ⏳ no realizados | Requieren autorización expresa |

**Conclusión.** La Fase 1A queda implementada y verificada en local salvo AC-14,
que depende del corpus real. No se ha modificado el contrato OpenAPI, la API, la
web ni la arquitectura aprobada.

---

*Fin del informe de la Fase 1A.*
