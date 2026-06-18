from __future__ import annotations

from pathlib import Path
import sys

RAIZ_PROYECTO = Path(__file__).resolve().parents[2]
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

import argparse

from src.reporte_revision import Generar_Reporte_Revision


def main() -> int:
    Parser = argparse.ArgumentParser(description="Genera reporte local de revision para Markdown.")
    Parser.add_argument("markdown", type=Path)
    Argumentos = Parser.parse_args()

    Ruta_Markdown: Path = Argumentos.markdown.resolve()
    Texto: str = Ruta_Markdown.read_text(encoding="utf-8")
    Total_Palabras: int = len(Texto.split())
    Total_Lineas: int = len([Linea for Linea in Texto.splitlines() if Linea.strip()])
    Reporte = Generar_Reporte_Revision(Ruta_Markdown, 0, 0, Total_Palabras, Total_Lineas)
    print(Reporte.Texto_Reporte, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
