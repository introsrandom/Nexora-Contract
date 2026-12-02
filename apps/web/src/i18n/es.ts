/**
 * Textos de la interfaz en español.
 *
 * Se centralizan aquí (D-06) para poder añadir otro idioma sin tocar los
 * componentes. No se usa una librería de i18n en la Fase 0: sería una
 * dependencia sin uso real todavía.
 */
export const es = {
  brand: {
    name: "NEXORA",
    product: "Contract",
  },
  nav: {
    home: "Inicio",
    system: "Sistema",
    aria: "Navegación principal",
  },
  footer: {
    phase: "Fase 0 · Fundaciones",
    privacy: "Los documentos no salen de tu equipo.",
  },
  status: {
    checking: "Comprobando",
    ok: "Sistema operativo",
    degraded: "Revisar sistema",
    offline: "API sin conexión",
  },
  home: {
    eyebrow: "Fase 0 · Fundaciones",
    title: "El documento original no se toca.",
    lead: "NEXORA Contract convierte tus plantillas en contratos nuevos. Esta fase deja lista la base técnica; la importación, la detección de campos y el editor llegan en las siguientes fases.",
    principles: [
      {
        title: "Original inmutable",
        body: "Cada plantilla se guarda con su huella SHA-256 y solo se lee. Todo resultado es un archivo nuevo.",
      },
      {
        title: "Nada automático",
        body: "El sistema propone campos con un nivel de confianza. Tú confirmas, editas o rechazas antes de generar.",
      },
      {
        title: "Límites visibles",
        body: "Tamaños, formatos y tiempos están definidos desde el primer día y se comunican antes de subir un archivo.",
      },
    ],
    readyTitle: "Qué está verificado en esta fase",
    ready: [
      "Núcleo aislado de la web, la base de datos y la red",
      "Almacén local content-addressed con originales de solo lectura",
      "Contrato OpenAPI y cliente TypeScript generado",
      "API de salud, límites y política de retención",
      "Pruebas, tipos y lint como puertas de calidad",
    ],
    cta: "Ver estado del sistema",
    docs: "Documentación de la API",
    note: "Sin cuentas, sin telemetría y sin envío de documentos a terceros.",
  },
  system: {
    eyebrow: "Sistema",
    title: "Estado real, sin adornos.",
    lead: "Estos datos vienen de la API local. En la Fase 0 no hay documentos ni base de datos: solo el esqueleto que las fases siguientes usarán.",
    apiTitle: "Servicio",
    checks: "Comprobaciones",
    limitsTitle: "Límites vigentes",
    retentionTitle: "Retención de datos",
    loading: "Consultando la API…",
    errorTitle: "No se pudo consultar la API",
    errorHint: "Comprueba que el servidor esté en marcha en 127.0.0.1:8000.",
    uploadLimit: "Tamaño máximo de subida",
    formats: "Formatos admitidos",
    pdfPages: "Páginas máximas en PDF",
    fieldValue: "Longitud máxima de un valor",
    original: "Original y documentos (tras borrado)",
    previews: "Vistas previas",
    temporary: "Temporales de trabajo",
    logs: "Logs de aplicación",
    audit: "Auditoría (sin contenido)",
    backups: "Copias de seguridad",
    days: "días",
    hours: "horas",
    auth: "Autenticación",
    authNone: "Ninguna (MVP local)",
    version: "Versión",
    engine: "Motor",
    environment: "Entorno",
  },
} as const;
