"""Almacén local content-addressed.

Propiedades:
- El nombre del blob es su SHA-256: deduplicación automática.
- Los originales se escriben una vez y quedan en solo lectura.
- Las claves son relativas y validadas: nunca se acepta una ruta del usuario.
- La escritura es atómica (temporal + `os.replace`).
"""

from __future__ import annotations

import hashlib
import os
import stat
import tempfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from nexora_core.errors import ErrorCode, NexoraError

_ALLOWED_ORIGINAL_SUFFIXES = frozenset({".docx", ".pdf"})
_KNOWN_AREAS = frozenset({"originals", "derived", "outputs", "tmp"})
_CHUNK_SIZE = 1024 * 1024


@dataclass(frozen=True, slots=True)
class StoredObject:
    """Referencia a un blob guardado."""

    key: str
    sha256: str
    size: int


class LocalFileStore:
    """Implementación de `FileStore` sobre el sistema de archivos local."""

    def __init__(self, root: Path | str) -> None:
        self._root = Path(root).expanduser().resolve()
        self._root.mkdir(parents=True, exist_ok=True)
        for area in _KNOWN_AREAS:
            (self._root / area).mkdir(exist_ok=True)

    @property
    def root(self) -> Path:
        """Raíz del almacén. Solo para infraestructura y tests; no se expone por API."""
        return self._root

    def put_original(self, data: bytes, suffix: str) -> StoredObject:
        suffix = suffix.lower()
        if suffix not in _ALLOWED_ORIGINAL_SUFFIXES:
            raise NexoraError(
                code=ErrorCode.UNSUPPORTED_FORMAT,
                title="Formato no admitido",
                detail=f"Extensión no admitida para un original: {suffix or '(sin extensión)'}",
            )
        if not data:
            raise NexoraError(
                code=ErrorCode.INVALID_FILE,
                title="Archivo vacío",
                detail="El archivo no contiene datos.",
            )

        digest = hashlib.sha256(data).hexdigest()
        relative = PurePosixPath("originals", digest[:2], f"{digest}{suffix}")
        destination = self._resolve(relative.as_posix())
        destination.parent.mkdir(parents=True, exist_ok=True)

        if destination.exists():
            if (
                destination.stat().st_size != len(data)
                or not self._hash_file(destination) == digest
            ):
                raise NexoraError(
                    code=ErrorCode.ORIGINAL_HASH_MISMATCH,
                    title="Archivo dañado en el almacén",
                    detail="El contenido guardado no coincide con su huella.",
                )
        else:
            self._atomic_write(destination, data)
            _set_read_only(destination)

        return StoredObject(key=relative.as_posix(), sha256=digest, size=len(data))

    def read(self, key: str) -> bytes:
        return self._resolve(key).read_bytes()

    def exists(self, key: str) -> bool:
        return self._resolve(key).is_file()

    def verify(self, key: str, expected_sha256: str) -> bool:
        path = self._resolve(key)
        if not path.is_file():
            return False
        return self._hash_file(path) == expected_sha256.lower()

    def delete(self, key: str, *, allow_original: bool = False) -> None:
        """Elimina un blob.

        Un original solo se borra con `allow_original=True`, que la capa de
        aplicación usa únicamente en la purga autorizada (Fase 2/5).
        """
        path = self._resolve(key)
        area = path.relative_to(self._root).parts[0]
        if area == "originals" and not allow_original:
            raise NexoraError(
                code=ErrorCode.INVALID_STORAGE_KEY,
                title="Borrado no autorizado",
                detail="Los originales solo se eliminan mediante la purga autorizada.",
            )
        if not path.exists():
            raise NexoraError(
                code=ErrorCode.ORIGINAL_NOT_FOUND,
                title="Archivo no encontrado",
                detail="El archivo solicitado no existe en el almacén.",
            )
        _set_writable(path)
        path.unlink()

    def _resolve(self, key: str) -> Path:
        pure = PurePosixPath(key)
        if (
            not key
            or pure.is_absolute()
            or ".." in pure.parts
            or not pure.parts
            or pure.parts[0] not in _KNOWN_AREAS
        ):
            raise NexoraError(
                code=ErrorCode.INVALID_STORAGE_KEY,
                title="Referencia no válida",
                detail="La referencia al archivo no es válida.",
            )
        candidate = (self._root / Path(*pure.parts)).resolve()
        if candidate != self._root and self._root not in candidate.parents:
            raise NexoraError(
                code=ErrorCode.INVALID_STORAGE_KEY,
                title="Referencia no válida",
                detail="La referencia al archivo no es válida.",
            )
        return candidate

    @staticmethod
    def _hash_file(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            while chunk := handle.read(_CHUNK_SIZE):
                digest.update(chunk)
        return digest.hexdigest()

    @staticmethod
    def _atomic_write(destination: Path, data: bytes) -> None:
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=".tmp-", suffix=".part", dir=destination.parent
        )
        temporary = Path(temporary_name)
        try:
            with os.fdopen(descriptor, "wb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, destination)
        finally:
            temporary.unlink(missing_ok=True)


def _set_read_only(path: Path) -> None:
    path.chmod(stat.S_IREAD)


def _set_writable(path: Path) -> None:
    if os.name == "nt":  # pragma: no cover - específico de Windows
        path.chmod(stat.S_IWRITE | stat.S_IREAD)
    else:  # pragma: no cover - específico de POSIX
        path.chmod(0o644)
