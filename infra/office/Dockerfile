# syntax=docker/dockerfile:1
# Imagen de conversión aislada. La Fase 0 solo la construye y verifica su versión;
# la API todavía no la invoca (eso pertenece a las fases 1 y 4).
FROM debian:bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libreoffice-writer-nogui \
        fonts-liberation \
        fonts-crosextra-carlito \
        fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --system --uid 10002 --create-home office \
    && mkdir -p /work \
    && chown -R office:office /work

USER office
WORKDIR /work

ENTRYPOINT ["soffice", "--headless", "--norestore", "--nolockcheck", "--nodefault", "--nofirststartwizard"]
