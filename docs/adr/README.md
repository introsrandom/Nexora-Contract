# Registro de decisiones de arquitectura (ADR)

Cada decisión relevante se documenta con contexto, decisión y consecuencias.
Las aprobadas el 2026-12-02 están marcadas como **Aceptada**.

| ADR | Decisión | Estado |
|---|---|---|
| [0001](0001-monolito-modular.md) | Monolito modular con núcleo independiente | Aceptada |
| 0002 | `nexora_core` sin web, base de datos ni red | Aceptada (verificada en CI) |
| [0003](0003-edicion-quirurgica-ooxml.md) | Edición quirúrgica OOXML en lugar de regenerar | Aceptada |
| [0004](0004-pdf-destino-de-render.md) | PDF como destino de render, no como fuente editable | Aceptada |
| 0005 | Jobs persistidos en base de datos | Aceptada |
| 0006 | SQLite con reglas de compatibilidad PostgreSQL | Aceptada |
| 0007 | Cliente TypeScript generado desde OpenAPI | Aceptada |
| 0008 | Sin IA externa en el camino crítico | Aceptada |
| 0009 | LibreOffice headless para conversión y render | Aceptada |
| 0010 | Almacén content-addressed inmutable | Aceptada |
| [0011](0011-pdf-bsd-sin-pymupdf.md) | Sin PyMuPDF; `pdfplumber` + `pypdf` | Aceptada |
| 0012 | Retención y borrado explícitos por diseño | Aceptada |
| [0013](0013-mvp-local-sin-autenticacion.md) | MVP local sin autenticación | Aceptada |
| 0014 | Español inicial con textos externalizados | Aceptada |

Las decisiones posteriores se añadirán como archivos nuevos. Una ADR aceptada
solo cambia con otra ADR que la sustituya explícitamente.

> **Decisiones D-10 y D-15 a D-20 (2026-12-03):** se registran en
> [`docs/DECISIONS.md`](../DECISIONS.md), que resuelve su contexto, reglas y
> consecuencias. No se crean ADR individuales para evitar duplicar el mismo
> contenido; D-10 (ancla híbrida) y D-17/D-18 (rechazos) están desarrollados allí
> con el detalle suficiente para implementarlos.
