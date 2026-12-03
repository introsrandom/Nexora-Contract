"""Primera capa de validación: extensión, tamaño, cifrado y macros.

No abre XML: solo inspecciona el contenedor. La estructura interna la comprueba
`ooxml_guard`. Todas las comprobaciones fallan cerrado: ante la duda, rechazan.
"""

from __future__ import annotations

import hashlib
import io
import zipfile
import zlib
from dataclasses import dataclass
from pathlib import Path

from nexora_core.errors import ErrorCode, NexoraError
from nexora_core.io_safety import format_size_limit
from nexora_core.limits import DEFAULT_LIMITS, Limits

#: Firma ZIP: local file header, central directory vacío y data descriptor.
_ZIP_SIGNATURES = (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")
#: Firma de un contenedor OLE/CFB (`.doc` antiguo o OOXML cifrado).
_CFB_SIGNATURE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
_CFB_ENCRYPTED_MARKER = "EncryptedPackage".encode("utf-16-le")
_MACRO_ENTRIES = frozenset({"word/vbaproject.bin"})
_REQUIRED_ENTRIES = frozenset({"[content_types].xml", "word/document.xml"})


@dataclass(frozen=True, slots=True)
class FileReport:
    """Resultado de la validación superficial de un DOCX."""

    suffix: str
    size: int
    sha256: str

    @property
    def digest(self) -> str:
        return self.sha256


def validate_docx(
    filename: str,
    data: bytes,
    *,
    limits: Limits = DEFAULT_LIMITS,
) -> FileReport:
    """Valida nombre, tamaño, firma, cifrado y macros de un DOCX.

    Lanza `NexoraError` con un código estable cuando el archivo no es apto.
    """
    suffix = Path(filename).suffix.lower()

    if not suffix:
        raise _unsupported("El archivo no tiene extensión; guarda el documento como .docx.")
    reason = limits.rejection_reason(suffix)
    if reason is not None:
        raise _unsupported(reason)
    if suffix != ".docx":
        raise _unsupported("Solo se admiten documentos .docx en la Fase 1A.")

    if not data:
        raise NexoraError(
            code=ErrorCode.INVALID_FILE,
            title="Archivo vacío",
            detail="El archivo no contiene datos.",
        )
    if len(data) > limits.max_upload_bytes:
        raise NexoraError(
            code=ErrorCode.FILE_TOO_LARGE,
            title="Archivo demasiado grande",
            detail=(
                f"El archivo supera el límite de {format_size_limit(limits.max_upload_bytes)}."
            ),
        )

    _check_signature(data)
    _check_zip_contents(data)

    return FileReport(suffix=suffix, size=len(data), sha256=hashlib.sha256(data).hexdigest())


def _check_signature(data: bytes) -> None:
    if data.startswith(_CFB_SIGNATURE):
        # Un .docx cifrado con contraseña se guarda como contenedor OLE.
        if _CFB_ENCRYPTED_MARKER in data:
            raise NexoraError(
                code=ErrorCode.FILE_ENCRYPTED,
                title="Documento cifrado",
                detail="Quita la contraseña del documento y vuelve a subirlo.",
            )
        raise NexoraError(
            code=ErrorCode.UNSUPPORTED_FORMAT,
            title="Formato antiguo o cifrado",
            detail="El archivo no es un .docx válido; guárdalo como .docx sin contraseña.",
        )

    if not data.startswith(_ZIP_SIGNATURES):
        raise NexoraError(
            code=ErrorCode.INVALID_FILE,
            title="Archivo no válido",
            detail="El archivo no es un documento .docx.",
        )


def _check_zip_contents(data: bytes) -> None:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            infos = archive.infolist()
            if not infos:
                raise _invalid("El documento no contiene partes.")
            names = {info.filename.lower() for info in infos}

            if not _REQUIRED_ENTRIES.issubset(names):
                raise _invalid("Faltan partes obligatorias del documento.")
            if _MACRO_ENTRIES & names:
                raise NexoraError(
                    code=ErrorCode.MACROS_NOT_ALLOWED,
                    title="El documento contiene macros",
                    detail="Guarda el documento sin macros (formato .docx, no .docm).",
                )
            for info in infos:
                if info.flag_bits & 0x1:
                    raise NexoraError(
                        code=ErrorCode.FILE_ENCRYPTED,
                        title="Documento cifrado",
                        detail="El documento está cifrado; quita la protección y vuelve a subirlo.",
                    )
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


def _unsupported(detail: str) -> NexoraError:
    return NexoraError(
        code=ErrorCode.UNSUPPORTED_FORMAT,
        title="Formato no admitido",
        detail=detail,
    )


def _invalid(detail: str) -> NexoraError:
    return NexoraError(code=ErrorCode.INVALID_FILE, title="Archivo no válido", detail=detail)


__all__ = ["FileReport", "validate_docx"]
