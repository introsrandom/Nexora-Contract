# ADR-0001 · Monolito modular con núcleo independiente

- **Fecha:** 2026-12-02
- **Estado:** Aceptada

## Contexto

El producto tiene dos etapas (web y escritorio) y un solo equipo. La lógica de
documentos es el activo diferencial; la interfaz y la persistencia son
adaptadores. Los microservicios añadirían latencia, despliegues y operación sin
resolver un problema real de escala.

## Decisión

Un repositorio con tres fronteras:

- `apps/web`: presentación.
- `apps/api`: HTTP, casos de uso, persistencia.
- `packages/core` (`nexora_core`): dominio y procesamiento, sin FastAPI,
  SQLAlchemy, red ni base de datos.

La dependencia va en una sola dirección: web → api → core.

## Consecuencias

- La futura app de escritorio reutiliza `nexora_core` sin reescribirlo.
- El aislamiento se verifica en CI (`scripts/verify_isolation.py`), no por
  convención.
- Un único despliegue; si el worker se satura, se separa consumiendo la misma
  tabla de jobs (ADR-0005).
- Obliga a mantener modelos de dominio propios en lugar de devolver filas de la
  base de datos por la API.
