"""Lectura acotada de entradas ZIP.

Los tamaños de `ZipInfo` son metadatos que controla quien crea el archivo y
pueden no coincidir con el contenido real. Este módulo descomprime en bloques,
cuenta los bytes reales y comprueba el CRC y el tamaño declarado antes de dar
una entrada por válida.
"""

from __future__ import annotations

import copy
import zipfile
import zlib
from collections.abc import Iterator

from nexora_core.errors import ErrorCode, NexoraError

_CHUNK_SIZE = 64 * 1024


def iter_entry_chunks(
    archive: zipfile.ZipFile,
    info: zipfile.ZipInfo,
    *,
    max_bytes: int,
    chunk_size: int = _CHUNK_SIZE,
) -> Iterator[bytes]:
    """Itera una entrada descomprimida sin confiar en `info.file_size`.

    `ZipExtFile` trunca la salida al `file_size` declarado. Para evitarlo se
    abre una copia del `ZipInfo` con un tamaño artificial suficientemente
    grande; así se leen los bytes reales y se puede comparar su longitud con
    la declarada. La lectura se corta en cuanto se supera `max_bytes`.
    """
    if info.flag_bits & 0x1:
        raise NexoraError(
            code=ErrorCode.FILE_ENCRYPTED,
            title="Documento cifrado",
            detail="El documento está cifrado; quita la protección y vuelve a subirlo.",
        )
    if info.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}:
        raise _invalid("La entrada usa un método de compresión no soportado.")

    # `file_size` puede ser falso. El límite artificial evita que zipfile
    # trunque la salida antes de que podamos medirla. Se añade un bloque de
    # margen para que el corte por límite ocurra antes del chequeo de CRC.
    probe = copy.copy(info)
    probe.file_size = max(1, max_bytes + chunk_size + 1)
    total = 0
    try:
        with archive.open(probe, "r") as handle:
            while True:
                chunk = handle.read(chunk_size)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    raise _zip_bomb("El contenido descomprimido supera el límite.")
                yield chunk
    except NexoraError:
        raise
    except (
        zipfile.BadZipFile,
        RuntimeError,
        NotImplementedError,
        zlib.error,
        EOFError,
        OSError,
    ) as exc:
        # Si ya se superó el presupuesto, el fallo de CRC es consecuencia de la
        # bomba, no de un ZIP corrupto cualquiera.
        if total >= max_bytes:
            raise _zip_bomb("El contenido descomprimido supera el límite.") from exc
        raise _invalid("El documento está dañado o no es un ZIP válido.") from exc

    if total != info.file_size:
        raise _invalid("El tamaño declarado de una parte no coincide con su contenido.")


def _zip_bomb(detail: str) -> NexoraError:
    return NexoraError(
        code=ErrorCode.ZIP_BOMB_SUSPECTED, title="Documento sospechoso", detail=detail
    )


def _invalid(detail: str) -> NexoraError:
    return NexoraError(code=ErrorCode.INVALID_FILE, title="Archivo no válido", detail=detail)


__all__ = ["iter_entry_chunks"]
