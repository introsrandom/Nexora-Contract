"""Resumen legible de cambios y limitaciones (AC-12)."""

from __future__ import annotations

from typing import Any

from nexora_core.generation.engine import GenerationResult


def diff_payload(result: GenerationResult) -> dict[str, Any]:
    """Representación estable para la CLI y para golden files."""
    return {
        "applied": [
            {
                "field_id": change.field_id,
                "before": change.before,
                "after": change.after,
                "part": change.part,
                "paragraph_index": change.paragraph_index,
            }
            for change in result.applied
        ],
        "skipped": [change.to_dict() for change in result.skipped],
        "limitations": list(result.limitations),
        "totals": {
            "applied": len(result.applied),
            "skipped": len(result.skipped),
        },
    }


def render_diff(result: GenerationResult) -> str:
    """Texto humano, sin rutas absolutas ni contenido no confirmado."""
    lines: list[str] = []
    if result.applied:
        lines.append(f"Cambios aplicados: {len(result.applied)}")
        for applied_change in result.applied:
            lines.append(
                f"- {applied_change.field_id}: «{applied_change.before}» → «{applied_change.after}»"
            )
    else:
        lines.append("Cambios aplicados: 0")

    if result.skipped:
        lines.append(f"Cambios omitidos: {len(result.skipped)}")
        for skipped_change in result.skipped:
            lines.append(
                f"- {skipped_change.field_id} ({skipped_change.status}): {skipped_change.reason}"
            )

    if result.limitations:
        lines.append("Limitaciones:")
        for limitation in result.limitations:
            lines.append(f"- {limitation}")

    return "\n".join(lines)


__all__ = ["diff_payload", "render_diff"]
