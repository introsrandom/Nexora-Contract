# nexora-api

Adaptador HTTP de NEXORA Contract. Orquesta el núcleo (`nexora_core`); no
contiene lógica de procesamiento de documentos.

## Ejecutar en local

```powershell
# desde la raíz del repositorio, con el venv activo
.\.venv\Scripts\python.exe -m uvicorn nexora_api.main:app --reload --host 127.0.0.1 --port 8000
```

- Documentación interactiva: http://127.0.0.1:8000/api/docs
- OpenAPI: http://127.0.0.1:8000/api/openapi.json
- Salud: `/api/v1/health/live`, `/api/v1/health/ready`
- Información del sistema y límites: `/api/v1/system/info`

En la Fase 0 no hay base de datos, autenticación ni procesamiento de documentos:
solo el esqueleto verificable.
