# ADR-0003 · Edición quirúrgica OOXML

- **Fecha:** 2026-12-02
- **Estado:** Aceptada

## Contexto

Un `.docx` es un ZIP de partes XML. El texto de un párrafo se reparte en *runs*
(`w:r`) con formato propio. Un marcador como `{{NOMBRE}}` puede estar dividido en
varios runs. Sustituir sobre el texto plano o regenerar el documento con una
plantilla Jinja (`docxtpl`) destruye formato, numeración, tablas y encabezados.

## Decisión

Editar el OOXML original de forma localizada:

1. Construir un mapa carácter → `(run, offset)`.
2. Localizar el rango exacto del campo.
3. Dividir los runs en los límites del rango, clonando `rPr`.
4. Sustituir solo el texto objetivo; conservar el formato del primer run.
5. No reconstruir el documento; no tocar lo que no se ha confirmado.

`python-docx` se usa para estructura y lectura; `lxml` para la edición fina.

## Consecuencias

- Se preservan tablas, encabezados, pies, numeración y secciones por construcción.
- Aumenta la complejidad del núcleo: exige tests *golden* y property-based.
- Los objetos no textuales (cuadros de texto, SmartArt, firmas) se detectan y se
  comunican como limitaciones; no se promete soporte.
- La generación puede ser determinista y verificable por hash.
