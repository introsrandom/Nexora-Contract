# ADR-0011 · Sin PyMuPDF: motores PDF con licencia BSD

- **Fecha:** 2026-12-02
- **Estado:** Aceptada (sustituye la propuesta inicial de usar PyMuPDF)

## Contexto

PyMuPDF es técnicamente excelente para extraer texto y renderizar páginas, pero
se distribuye bajo AGPL-3.0. Un producto comercial propietario que lo use como
servicio necesitaría una licencia comercial. Asumir esa dependencia sin decisión
explícita habría creado un riesgo legal difícil de revertir.

## Decisión

- Descartar PyMuPDF.
- Extracción: `pdfplumber` (palabras, líneas y cajas con coordenadas).
- Lectura y manipulación de páginas: `pypdf`.
- Conversión y render: LibreOffice headless.
- Todo el acceso PDF detrás de `ports.PdfEngine`, para poder cambiar de motor sin
  tocar el dominio.

## Consecuencias

- Dependencias con licencia permisiva, compatibles con producto propietario.
- `pdfplumber` es más lento que PyMuPDF en documentos grandes; se mitiga con
  límites de páginas y timeout.
- El render de miniaturas se hará con LibreOffice, no con el motor de PDF.
- CI bloquea dependencias AGPL (`scripts/check_licenses.py`).
