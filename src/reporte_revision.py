from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ReporteRevision:
    Texto_Reporte: str
    Advertencias: list[str]


def Generar_Reporte_Revision(
    Ruta_Markdown: Path,
    Total_Paginas: int,
    Paginas_Procesadas: int,
    Total_Palabras: int,
    Total_Lineas: int,
) -> ReporteRevision:
    """Genera texto de reporte para mostrar en terminal."""
    Texto: str = Ruta_Markdown.read_text(encoding="utf-8")
    Advertencias: list[str] = []

    if Total_Palabras < 100:
        Advertencias.append("El documento convertido tiene menos de 100 palabras.")
    if "bibliografia" in Texto.lower() or "references" in Texto.lower():
        Advertencias.append("Puede quedar una seccion bibliografica en el Markdown.")
    if any(Marca in Texto for Marca in ("[IMAGE]", "<image", "![")):
        Advertencias.append("Puede quedar una referencia a imagen.")
    if Total_Lineas > 0 and Texto.count("#") == 0:
        Advertencias.append("No se detectaron titulos Markdown.")

    Estado: str = "requiere_revision" if Advertencias else "apto_para_revision_final"
    Lineas: list[str] = [
        "# Reporte de revision Codex",
        "",
        f"- markdown: {Ruta_Markdown}",
        f"- paginas_pdf: {Total_Paginas}",
        f"- paginas_procesadas: {Paginas_Procesadas}",
        f"- palabras: {Total_Palabras}",
        f"- lineas: {Total_Lineas}",
        f"- estado: {Estado}",
        "",
        "## Checklist",
        "",
        "- Verificar que no queden portada, prefacio, agradecimientos ni bibliografia.",
        "- Verificar que encabezados y pies repetitivos hayan sido eliminados.",
        "- Verificar que titulos, ecuaciones y tablas sean legibles.",
        "- Verificar que el Markdown sea comodo para lectura y audio.",
        "",
        "## Advertencias",
        "",
    ]
    if Advertencias:
        Lineas.extend(f"- {Advertencia}" for Advertencia in Advertencias)
    else:
        Lineas.append("- Sin advertencias automaticas.")

    return ReporteRevision(Texto_Reporte="\n".join(Lineas) + "\n", Advertencias=Advertencias)
