# nexora-core

Núcleo de procesamiento de NEXORA Contract.

**Reglas de esta capa (verificadas en CI con `scripts/verify_isolation.py`):**

- No importa FastAPI, Starlette, SQLAlchemy, Alembic, Uvicorn ni clientes HTTP.
- No abre conexiones de red.
- No accede a la base de datos.
- No conoce el formato de los endpoints ni los esquemas HTTP.
- Solo depende de la biblioteca estándar en la Fase 0.

La app de escritorio futura reutilizará este paquete tal cual.
