# ADR-0013 · MVP local sin autenticación

- **Fecha:** 2026-12-02
- **Estado:** Aceptada

## Contexto

La primera etapa prioriza que el flujo funciona de punta a punta. Añadir cuentas
desde el día 1 introduce login, sesiones, recuperación de contraseña, CSRF y
gestión de identidad antes de haber validado el núcleo documental. También
aumenta la superficie de ataque de un producto que maneja contratos.

## Decisión

- El MVP es local y monousuario: la API escucha en `127.0.0.1`.
- No hay login, sesiones ni recuperación de contraseña.
- Todos los recursos conservan `owner_id` con valor `"local"` para migrar a
  cuentas sin reescribir repositorios.
- Exponer la API en red o en Internet exige aprobar antes la etapa de
  autenticación (D-05).

## Consecuencias

- Menos código y menos superficie de ataque en la fase inicial.
- La interfaz no debe prometer sincronización ni acceso desde otros dispositivos.
- El modelo de datos y las consultas ya filtran por propietario, así que la
  migración será incremental.
- La política de privacidad debe decir con claridad que no hay cuentas.
