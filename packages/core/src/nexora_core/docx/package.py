"""Acceso al paquete OPC de un DOCX.

Mantiene las partes como bytes y solo se parsean las que se necesitan. La
serialización es determinista: orden y timestamps fijos, misma compresión.
"""

from __future__ import annotations

import hashlib
import io
import os
import tempfile
import zipfile
import zlib
from dataclasses import dataclass
from pathlib import Path

from lxml import etree

from nexora_core.errors import ErrorCode, NexoraError
from nexora_core.io_safety import read_file_bounded
from nexora_core.limits import DEFAULT_LIMITS, Limits
from nexora_core.zip_safety import iter_entry_chunks

_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_DOCUMENT_PART = "word/document.xml"
_SETTINGS_PART = "word/settings.xml"
_TRACKED_TAGS = (
    "ins",
    "del",
    "moveFrom",
    "moveTo",
    "rPrChange",
    "pPrChange",
    "tblPrChange",
    "trPrChange",
    "tcPrChange",
    "sectPrChange",
    "numberingChange",
)
_HEADER_FOOTER_PREFIXES = ("word/header", "word/footer")
_ZIP_TIMESTAMP = (1980, 1, 1, 0, 0, 0)
_ZIP_EXTERNAL_ATTR = 0o600 << 16
_HASH_CHUNK = 1024 * 1024


@dataclass(frozen=True, slots=True)
class PackageInspection:
    """Hallazgos semánticos del paquete relevantes para la edición."""

    has_tracked_changes: bool
    protected: bool
    docprops_parts: tuple[str, ...]
    header_footer_parts: tuple[str, ...]


class DocxPackage:
    """Paquete DOCX en memoria, apto para inspeccionar y reescribir."""

    def __init__(
        self,
        parts: dict[str, bytes],
        order: list[str],
        *,
        sha256: str,
        source: Path | None = None,
        size: int = 0,
    ) -> None:
        self._parts = parts
        self._order = order
        self._sha256 = sha256
        self._source = source
        self._size = size

    @classmethod
    def from_bytes(
        cls,
        data: bytes,
        *,
        source: Path | None = None,
        limits: Limits = DEFAULT_LIMITS,
    ) -> DocxPackage:
        if len(data) > limits.max_upload_bytes:
            raise _too_large(limits.max_upload_bytes)
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                infos = archive.infolist()
                if len(infos) > limits.max_zip_entries:
                    raise _zip_bomb("El documento contiene demasiadas entradas.")
                order = [info.filename for info in infos]
                parts: dict[str, bytes] = {}
                total = 0
                for info in infos:
                    remaining = max(0, limits.max_uncompressed_bytes - total)
                    payload = bytearray()
                    for chunk in iter_entry_chunks(
                        archive,
                        info,
                        max_bytes=min(limits.max_uncompressed_bytes, remaining),
                    ):
                        total += len(chunk)
                        if total > limits.max_uncompressed_bytes:
                            raise _zip_bomb("El contenido descomprimido supera el límite.")
                        payload.extend(chunk)
                    parts[info.filename] = bytes(payload)
        except (
            zipfile.BadZipFile,
            RuntimeError,
            NotImplementedError,
            zlib.error,
            EOFError,
            OSError,
            ValueError,
        ) as exc:
            raise _invalid("El documento está dañado o no es un ZIP válido.") from exc

        if _DOCUMENT_PART not in parts:
            raise _invalid("El documento no contiene word/document.xml.")
        return cls(
            parts,
            order,
            sha256=hashlib.sha256(data).hexdigest(),
            source=source,
            size=len(data),
        )

    @classmethod
    def open(cls, path: Path | str, *, limits: Limits = DEFAULT_LIMITS) -> DocxPackage:
        resolved = Path(path)
        return cls.from_bytes(
            read_file_bounded(resolved, limits=limits),
            source=resolved,
            limits=limits,
        )

    @property
    def sha256(self) -> str:
        return self._sha256

    @property
    def size(self) -> int:
        return self._size

    @property
    def source(self) -> Path | None:
        return self._source

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(self._order)

    def has(self, name: str) -> bool:
        return name in self._parts

    def get(self, name: str) -> bytes | None:
        return self._parts.get(name)

    def require(self, name: str) -> bytes:
        try:
            return self._parts[name]
        except KeyError as exc:
            raise _invalid(f"Falta la parte obligatoria {name}.") from exc

    def replace(self, name: str, payload: bytes) -> None:
        if name not in self._parts:
            self._order.append(name)
        self._parts[name] = payload

    def copy(self) -> DocxPackage:
        return DocxPackage(
            dict(self._parts),
            list(self._order),
            sha256=self._sha256,
            source=self._source,
            size=self._size,
        )

    def tree(self, name: str) -> etree._Element:
        return _parse(self.require(name))

    def document_tree(self) -> etree._Element:
        return self.tree(_DOCUMENT_PART)

    def inspection(self) -> PackageInspection:
        tracked = _tracked_changes(self._parts)
        protected = _protection(self._parts)
        return PackageInspection(
            has_tracked_changes=tracked,
            protected=protected,
            docprops_parts=tuple(
                name for name in self._order if name.lower().startswith("docprops/")
            ),
            header_footer_parts=tuple(
                name for name in self._order if name.lower().startswith(_HEADER_FOOTER_PREFIXES)
            ),
        )

    def ensure_editable(self) -> None:
        """Rechaza documentos que no se pueden editar con garantías (D-17, D-18)."""
        info = self.inspection()
        if info.has_tracked_changes:
            raise NexoraError(
                code=ErrorCode.TRACKED_CHANGES_PRESENT,
                title="El documento tiene cambios registrados",
                detail="Acepta o rechaza los cambios en Word y vuelve a subir el documento.",
            )
        if info.protected:
            raise NexoraError(
                code=ErrorCode.DOCUMENT_PROTECTED,
                title="El documento está protegido",
                detail="Quita la protección o la contraseña de edición y vuelve a subirlo.",
            )

    def verify_original(self) -> None:
        """Comprueba que el archivo de origen no ha cambiado desde que se abrió."""
        if self._source is None:
            return
        try:
            stat = self._source.stat()
        except OSError as exc:
            raise NexoraError(
                code=ErrorCode.ORIGINAL_NOT_FOUND,
                title="Original no disponible",
                detail="El archivo original ya no está accesible.",
            ) from exc
        if stat.st_size != self._size:
            raise NexoraError(
                code=ErrorCode.ORIGINAL_HASH_MISMATCH,
                title="El original ha cambiado",
                detail="El archivo original no coincide con el que se analizó.",
            )

        digest = hashlib.sha256()
        try:
            with self._source.open("rb") as handle:
                while chunk := handle.read(_HASH_CHUNK):
                    digest.update(chunk)
        except OSError as exc:
            raise NexoraError(
                code=ErrorCode.ORIGINAL_NOT_FOUND,
                title="Original no disponible",
                detail="El archivo original ya no está accesible.",
            ) from exc
        if digest.hexdigest() != self._sha256:
            raise NexoraError(
                code=ErrorCode.ORIGINAL_HASH_MISMATCH,
                title="El original ha cambiado",
                detail="El archivo original no coincide con el que se analizó.",
            )

    def to_bytes(self) -> bytes:
        buffer = io.BytesIO()
        with zipfile.ZipFile(
            buffer, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
        ) as archive:
            for name in self._order:
                info = zipfile.ZipInfo(name, date_time=_ZIP_TIMESTAMP)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = _ZIP_EXTERNAL_ATTR
                archive.writestr(info, self._parts[name])
        return buffer.getvalue()

    def save_atomic(self, path: Path | str, *, expected_source_sha256: str | None = None) -> str:
        """Escribe el paquete en una ruta nueva y devuelve su SHA-256.

        Nunca sobrescribe el original: si la ruta destino es el origen, falla.
        """
        destination = Path(path)
        if self._source is not None and destination.resolve() == self._source.resolve():
            raise NexoraError(
                code=ErrorCode.INVALID_STORAGE_KEY,
                title="Destino no válido",
                detail="El resultado no puede escribirse sobre el original.",
            )
        if expected_source_sha256 is not None and expected_source_sha256 != self._sha256:
            raise NexoraError(
                code=ErrorCode.ORIGINAL_HASH_MISMATCH,
                title="El original ha cambiado",
                detail="El archivo original no coincide con el que se analizó.",
            )
        self.verify_original()

        payload = self.to_bytes()
        destination.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=".tmp-", suffix=".docx", dir=destination.parent
        )
        temporary = Path(temporary_name)
        try:
            with os.fdopen(descriptor, "wb") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, destination)
        finally:
            temporary.unlink(missing_ok=True)
        return hashlib.sha256(payload).hexdigest()


def _parse(payload: bytes) -> etree._Element:
    parser = etree.XMLParser(
        resolve_entities=False,
        no_network=True,
        load_dtd=False,
        huge_tree=False,
    )
    try:
        return etree.fromstring(payload, parser=parser)
    except etree.XMLSyntaxError as exc:
        raise _invalid("El documento contiene XML no válido.") from exc


def _tracked_changes(parts: dict[str, bytes]) -> bool:
    for name, payload in parts.items():
        lowered = name.lower()
        # D-17 se aplica a cualquier parte WordprocessingML: cuerpo,
        # cabeceras/pies, notas, comentarios, glosario, estilos y numeración.
        if not (lowered.startswith("word/") and lowered.endswith(".xml")):
            continue
        root = _parse(payload)
        for tag in _TRACKED_TAGS:
            if next(root.iter(f"{{{_W}}}{tag}"), None) is not None:
                return True

    settings = parts.get(_SETTINGS_PART)
    if settings is not None:
        root = _parse(settings)
        track = next(root.iter(f"{{{_W}}}trackChanges"), None)
        if track is not None and _is_on(track.get(f"{{{_W}}}val")):
            return True
    return False


def _protection(parts: dict[str, bytes]) -> bool:
    settings = parts.get(_SETTINGS_PART)
    if settings is None:
        return False
    root = _parse(settings)
    for tag in ("documentProtection", "writeProtection"):
        element = next(root.iter(f"{{{_W}}}{tag}"), None)
        if element is None:
            continue
        if tag == "writeProtection":
            return True
        if _is_on(element.get(f"{{{_W}}}enforcement")):
            return True
    return False


def _is_on(value: str | None) -> bool:
    """En OOXML un elemento on/off presente sin `val` vale `true`."""
    if value is None:
        return True
    return value.strip().lower() not in {"0", "false", "off"}


def _invalid(detail: str) -> NexoraError:
    return NexoraError(code=ErrorCode.INVALID_FILE, title="Archivo no válido", detail=detail)


def _zip_bomb(detail: str) -> NexoraError:
    return NexoraError(
        code=ErrorCode.ZIP_BOMB_SUSPECTED, title="Documento sospechoso", detail=detail
    )


def _too_large(max_bytes: int) -> NexoraError:
    from nexora_core.io_safety import format_size_limit

    return NexoraError(
        code=ErrorCode.FILE_TOO_LARGE,
        title="Archivo demasiado grande",
        detail=f"El archivo supera el límite de {format_size_limit(max_bytes)}.",
    )


__all__ = ["DocxPackage", "PackageInspection"]
