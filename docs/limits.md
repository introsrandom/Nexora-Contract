# Límites de NEXORA Contract

**Fase 0.** Los valores están definidos en `packages/core/src/nexora_core/limits.py`
y expuestos por `GET /api/v1/system/info`. La interfaz debe mostrarlos **antes**
de que el usuario suba un archivo.

| Elemento | Límite | Comportamiento |
|---|---|---|
| Tamaño de subida | 25 MB (26 214 400 bytes) | `413 FILE_TOO_LARGE` |
| Páginas de PDF | 150 | Rechazo con mensaje |
| Entradas de ZIP (DOCX) | 10 000 | Rechazo (posible zip bomb) |
| Tamaño descomprimido | 250 MB | Rechazo |
| Ratio de compresión | 100:1 | Rechazo |
| Campos por plantilla | 500 | Aviso y bloqueo de nuevos |
| Cláusulas por plantilla | 300 | Aviso |
| Longitud de un valor | 2 000 caracteres | Validación de formulario |
| Tiempo de análisis | 60 s | Job `failed` |
| Tiempo de render/export | 120 s | Job `failed`; el DOCX sigue disponible |
| Conversiones simultáneas | 2 | Cola |
| Formatos admitidos | `.docx`, `.pdf` | Ver tabla siguiente |
| PDF cifrado | — | Rechazo con instrucciones |

## Formatos rechazados

| Extensión | Mensaje |
|---|---|
| `.doc` | Formato antiguo de Word. Guarda el documento como `.docx`. |
| `.docm` | Los documentos con macros no están permitidos. |
| `.dotm` | Las plantillas con macros no están permitidas. |
| `.dotx` | Abre la plantilla y guárdala como documento `.docx`. |
| `.rtf` | Convierte el archivo a `.docx` antes de importarlo. |
| `.odt` | Convierte el archivo a `.docx` antes de importarlo. |

Los límites se aplican en tres capas: proxy (tamaño), API (tipo y tamaño) y
parser (estructura profunda del archivo). En la Fase 0 solo están definidos y
publicados; su aplicación efectiva llega con la importación (Fases 1–2).
