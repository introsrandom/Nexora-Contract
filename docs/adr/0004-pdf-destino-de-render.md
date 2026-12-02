# ADR-0004 · PDF como destino de render

- **Fecha:** 2026-12-02
- **Estado:** Aceptada

## Contexto

Un PDF contiene instrucciones de dibujo, no un flujo de texto editable. Si una
cláusula crece dos líneas, el contenido se solapa o se sale de la página. Editar
un PDF in-place solo funciona cuando el texto nuevo mide exactamente lo mismo.

## Decisión

- **DOCX es el único formato editable.**
- Un PDF se importa mediante normalización a DOCX (LibreOffice), se marca como
  `imported_from_pdf` y exige revisión visual obligatoria.
- La exportación a PDF se hace siempre desde el DOCX generado.
- No se promete fidelidad perfecta ni conversión bidireccional sin pérdidas.

## Consecuencias

- La UI debe explicar la limitación antes de importar un PDF.
- El modo overlay posicional queda como mejora posterior y solo para valores de
  longitud fija.
- PDF escaneado (sin capa de texto) se rechaza con un mensaje claro hasta que
  exista OCR.
- Se evita construir un producto sobre una promesa imposible.
