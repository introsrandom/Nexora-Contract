# Privacidad, retención y eliminación

**Fase 0.** Esta política describe cómo está diseñado el sistema. La aplicación
efectiva del borrado y de la purga llega en las fases 2 y 5; lo que ya existe es
el modelo de datos, los plazos publicados y el almacén de solo lectura.

## Qué se guarda

| Dato | Dónde | Para qué |
|---|---|---|
| Plantilla original | `storage/originals/` | Reproducir el documento y verificar integridad |
| DOCX normalizado desde PDF | `storage/derived/` | Edición asistida (Fase 4) |
| Vistas previas | `storage/derived/previews/` | Mostrar el resultado sin regenerar |
| Documentos y exportaciones | `storage/outputs/` | Descarga e historial |
| Metadatos y auditoría | Base de datos local | Historial y trazabilidad, sin contenido |

No se guarda telemetría con contenido de documentos. No hay envío a servicios
externos de IA, OCR o analítica.

## Plazos

| Dato | Retención |
|---|---|
| Original y documentos (tras borrado) | 30 días de gracia, luego purga |
| Vistas previas | 7 días desde la última visualización |
| Temporales de trabajo | 24 horas |
| Logs de aplicación | 30 días |
| Auditoría (sin contenido) | 12 meses |
| Copias de seguridad | 30 días móviles |

Los valores se exponen en `GET /api/v1/system/info` y están definidos en
`RetentionPolicy`.

## Borrado

1. El usuario borra: el recurso pasa a `deleted` y es recuperable durante 30 días.
2. La purga programada elimina filas dependientes y blobs **sin referencias**.
   El almacén es content-addressed: un mismo archivo puede estar referenciado por
   varias versiones, así que nunca se borra un blob en uso.
3. La operación queda registrada como `purged`, sin contenido del documento.

Borrar una plantilla no borra los documentos ya generados (son independientes),
pero impide regenerarlos. La interfaz debe advertirlo antes.

## Eliminación segura: lo que sí y lo que no

- **Sí:** volumen dedicado, cifrado del volumen (recomendado), destrucción de la
  clave y borrado lógico verificable.
- **No se promete:** sobrescritura irrecuperable en SSD. El *wear leveling* y los
  snapshots hacen que sobrescribir un archivo no garantice su desaparición
  física. Se documenta la limitación en lugar de fingir una garantía.

## Minimización y acceso

- El nombre original del archivo es un metadato, nunca una ruta.
- Los metadatos internos del documento (`docProps`) **se conservan** al generar: autor,
  empresa, título y propiedades personalizadas no se limpian automáticamente (D-19).
  Si en el futuro se ofrece limpieza, será una acción explícita y avisada.
- La API escucha en `127.0.0.1` y no tiene autenticación en el MVP local (D-01).
  Exponerla en red exige activar autenticación primero.
- Los logs redactan contenido, valores de campos, nombres de archivo y secretos.
- Los errores no incluyen rutas internas ni trazas.
