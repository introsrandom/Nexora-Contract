"""Segunda capa: estructura del paquete OPC y parsing seguro.

Comprueba zip bombs, entradas duplicadas o peligrosas, contenido activo,
relaciones externas y XML con entidades. No interpreta el documento: solo
decide si es seguro abrirlo.
"""

from __future__ import annotations

import io
import zipfile
import zlib
from dataclasses import dataclass
from urllib.parse import urlsplit

from lxml import etree

from nexora_core.errors import ErrorCode, NexoraError
from nexora_core.limits import DEFAULT_LIMITS, Limits
from nexora_core.zip_safety import iter_entry_chunks

_NS_RELATIONSHIPS = "http://schemas.openxmlformats.org/package/2006/relationships"
#: Relaciones externas que no son un simple enlace y pueden traer contenido activo.
_ALLOWED_EXTERNAL_SUFFIXES = frozenset({"hyperlink"})
#: Esquemas seguros para hipervínculos externos. Los relativos se permiten si no
#: son rutas UNC/absolutas de red.
_ALLOWED_HYPERLINK_SCHEMES = frozenset({"http", "https", "mailto", "tel"})
_ACTIVE_ENTRY_PREFIXES = ("word/activex/",)
_EMBEDDED_ENTRY_PREFIXES = ("word/embeddings/",)
_ALTERNATE_ENTRY_PREFIXES = ("word/afchunk",)
_MAX_XML_PART_BYTES = 64 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class PartInfo:
    """Metadatos de una parte del paquete."""

    name: str
    size: int
    compressed_size: int


@dataclass(frozen=True, slots=True)
class ExternalRelationship:
    """Relación externa encontrada en un `.rels`."""

    source_part: str
    relationship_type: str
    target: str
    allowed: bool


@dataclass(frozen=True, slots=True)
class PackageReport:
    """Resultado de la inspección estructural del paquete."""

    parts: tuple[PartInfo, ...]
    external_relationships: tuple[ExternalRelationship, ...]
    total_uncompressed: int
    total_compressed: int

    @property
    def blocked_relationships(self) -> tuple[ExternalRelationship, ...]:
        return tuple(rel for rel in self.external_relationships if not rel.allowed)

    @property
    def limitations(self) -> tuple[str, ...]:
        return tuple(
            f"Enlace externo conservado: {rel.target}"
            for rel in self.external_relationships
            if rel.allowed
        )


def inspect_package(data: bytes, *, limits: Limits = DEFAULT_LIMITS) -> PackageReport:
    """Inspecciona el ZIP y sus partes XML antes de analizar el documento.

    Los límites se aplican sobre los bytes realmente descomprimidos. Los tamaños
    declarados en `ZipInfo` no se usan como frontera de seguridad.
    """
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            infos = archive.infolist()
            if not infos:
                raise _invalid("El documento no contiene partes.")
            if len(infos) > limits.max_zip_entries:
                raise _zip_bomb("El documento contiene demasiadas entradas.")

            _check_entry_names(infos)
            _check_forbidden_entries(infos)
            parts, relationships = _scan_entries(
                archive,
                infos,
                limits=limits,
                upload_size=len(data),
            )

            total_uncompressed = sum(part.size for part in parts)
            total_compressed = len(data)
            return PackageReport(
                parts=parts,
                external_relationships=relationships,
                total_uncompressed=total_uncompressed,
                total_compressed=total_compressed,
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


def _check_entry_names(infos: list[zipfile.ZipInfo]) -> None:
    seen: set[str] = set()
    for info in infos:
        name = info.filename
        lowered = name.lower()
        if (
            not name
            or name.startswith(("/", "\\"))
            or ".." in name.replace("\\", "/").split("/")
            or "\\" in name
            or ":" in name
            or "\x00" in name
        ):
            raise _invalid("El documento contiene una ruta de entrada no válida.")
        if lowered in seen:
            raise _invalid("El documento contiene entradas duplicadas.")
        seen.add(lowered)


def _scan_entries(
    archive: zipfile.ZipFile,
    infos: list[zipfile.ZipInfo],
    *,
    limits: Limits,
    upload_size: int,
) -> tuple[tuple[PartInfo, ...], tuple[ExternalRelationship, ...]]:
    """Recorre las entradas contando bytes reales y parsea las XML al vuelo."""
    parts: list[PartInfo] = []
    relationships: list[ExternalRelationship] = []
    total = 0

    for info in infos:
        name = info.filename
        lowered = name.lower()
        is_xml = lowered.endswith((".xml", ".rels"))
        max_part = _MAX_XML_PART_BYTES if is_xml else limits.max_uncompressed_bytes
        payload = bytearray()
        actual = 0

        for chunk in iter_entry_chunks(archive, info, max_bytes=max_part):
            actual += len(chunk)
            total += len(chunk)
            if actual > max_part:
                raise _zip_bomb("Una parte del documento es demasiado grande.")
            if total > limits.max_uncompressed_bytes:
                raise _zip_bomb("El contenido descomprimido supera el límite.")
            if is_xml:
                payload.extend(chunk)

        parts.append(PartInfo(name, actual, info.compress_size))
        if is_xml:
            relationships.extend(_inspect_xml_part(name, bytes(payload)))

    if total // max(upload_size, 1) > limits.max_compression_ratio:
        raise _zip_bomb("El documento tiene un ratio de compresión sospechoso.")
    return tuple(parts), tuple(relationships)


def _check_forbidden_entries(infos: list[zipfile.ZipInfo]) -> None:
    for info in infos:
        lowered = info.filename.lower()
        if lowered.startswith(_ACTIVE_ENTRY_PREFIXES):
            raise NexoraError(
                code=ErrorCode.MACROS_NOT_ALLOWED,
                title="El documento contiene contenido activo",
                detail="Quita los controles ActiveX y vuelve a subir el documento.",
            )
        if lowered.startswith(_EMBEDDED_ENTRY_PREFIXES):
            raise NexoraError(
                code=ErrorCode.UNSUPPORTED_FORMAT,
                title="El documento contiene objetos incrustados",
                detail="Elimina los objetos incrustados y vuelve a subir el documento.",
            )
        if lowered.startswith(_ALTERNATE_ENTRY_PREFIXES):
            raise NexoraError(
                code=ErrorCode.UNSUPPORTED_FORMAT,
                title="El documento contiene contenido alternativo",
                detail="Elimina el contenido alternativo (altChunk) y vuelve a subir el documento.",
            )


def _inspect_xml_part(name: str, payload: bytes) -> list[ExternalRelationship]:
    if b"<!DOCTYPE" in payload.upper():
        raise _invalid("El documento contiene una declaración DTD no permitida.")

    parser = etree.XMLParser(
        resolve_entities=False,
        no_network=True,
        load_dtd=False,
        huge_tree=False,
    )
    try:
        root = etree.fromstring(payload, parser=parser)
    except etree.XMLSyntaxError as exc:
        raise _invalid("El documento contiene XML no válido.") from exc

    _check_xml_content(root)
    if name.lower().endswith(".rels"):
        return _relationships_of(name, root)
    return []


def _check_xml_content(root: etree._Element) -> None:
    instructions: list[str] = []
    for element in root.iter():
        if not isinstance(element.tag, str):
            continue
        local = etree.QName(element).localname
        if local == "altChunk":
            raise NexoraError(
                code=ErrorCode.UNSUPPORTED_FORMAT,
                title="El documento contiene contenido alternativo",
                detail="Elimina el contenido alternativo (altChunk) y vuelve a subir el documento.",
            )
        if local == "subDoc":
            raise NexoraError(
                code=ErrorCode.EXTERNAL_CONTENT_BLOCKED,
                title="El documento incorpora un subdocumento externo",
                detail="Elimina el subdocumento externo y vuelve a subir el documento.",
            )
        if local == "instrText":
            instructions.append(element.text or "")
        for key, value in element.attrib.items():
            if etree.QName(key).localname == "instr":
                instructions.append(value if isinstance(value, str) else value.decode())

    # Los campos pueden partir la instrucción entre varios `instrText`; se
    # concatenan sin espacios para detectar `INCLUDETEXT` aunque esté dividido.
    if "INCLUDETEXT" in "".join(instructions).upper():
        raise NexoraError(
            code=ErrorCode.EXTERNAL_CONTENT_BLOCKED,
            title="El documento incluye texto externo",
            detail="Elimina los campos INCLUDETEXT y vuelve a subir el documento.",
        )


def _relationships_of(source_part: str, root: etree._Element) -> list[ExternalRelationship]:
    found: list[ExternalRelationship] = []
    for relationship in root.iter(f"{{{_NS_RELATIONSHIPS}}}Relationship"):
        if relationship.get("TargetMode") != "External":
            continue
        rel_type = relationship.get("Type", "")
        suffix = rel_type.rsplit("/", 1)[-1].lower()
        target = relationship.get("Target", "")
        allowed = suffix in _ALLOWED_EXTERNAL_SUFFIXES and _is_safe_hyperlink(target)
        found.append(
            ExternalRelationship(
                source_part=source_part,
                relationship_type=rel_type,
                target=target,
                allowed=allowed,
            )
        )
    blocked = [rel for rel in found if not rel.allowed]
    if blocked:
        raise NexoraError(
            code=ErrorCode.EXTERNAL_CONTENT_BLOCKED,
            title="El documento enlaza contenido externo",
            detail="Elimina los vínculos externos no permitidos y vuelve a subirlo.",
        )
    return found


def _is_safe_hyperlink(target: str) -> bool:
    """Solo permite enlaces web, correo y teléfono; rechaza rutas locales/UNC."""
    if not target:
        return False
    if target.startswith(("\\\\", "//")):
        return False
    parsed = urlsplit(target)
    if parsed.scheme:
        return parsed.scheme.lower() in _ALLOWED_HYPERLINK_SCHEMES
    return True


def _zip_bomb(detail: str) -> NexoraError:
    return NexoraError(
        code=ErrorCode.ZIP_BOMB_SUSPECTED, title="Documento sospechoso", detail=detail
    )


def _invalid(detail: str) -> NexoraError:
    return NexoraError(code=ErrorCode.INVALID_FILE, title="Archivo no válido", detail=detail)


__all__ = ["ExternalRelationship", "PackageReport", "PartInfo", "inspect_package"]
