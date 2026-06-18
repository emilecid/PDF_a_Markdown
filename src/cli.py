from __future__ import annotations

import argparse
from pathlib import Path

from src.conversor_pdf import Convertir_Pdf_A_Markdown, ResultadoConversion


def main() -> int:
    Parser = argparse.ArgumentParser(description="Convierte uno o mas PDF digitales a Markdown limpio.")
    Parser.add_argument("--entrada", type=Path, nargs="+", help="Ruta de uno o mas PDF de entrada.")
    Parser.add_argument("--salida", type=Path, help="Carpeta donde guardar todos los Markdown.")
    Parser.add_argument("--sin-gui", action="store_true", help="No abrir selectores graficos.")
    Argumentos = Parser.parse_args()

    Rutas_Entrada: list[Path] = list(Argumentos.entrada or [])
    Carpeta_Salida: Path | None = Argumentos.salida

    if not Argumentos.sin_gui and (not Rutas_Entrada or Carpeta_Salida is None):
        Rutas_Entrada, Carpeta_Salida = _Seleccionar_Rutas_Gui(Rutas_Entrada, Carpeta_Salida)

    if not Rutas_Entrada:
        raise SystemExit("Falta --entrada o seleccion de PDF.")
    if Carpeta_Salida is None:
        Carpeta_Salida = Path.cwd() / "Main" / "Output"

    Resultados: list[ResultadoConversion] = []
    for Ruta_Entrada in Rutas_Entrada:
        Resultado = Convertir_Pdf_A_Markdown(Ruta_Entrada, Carpeta_Salida)
        Resultados.append(Resultado)
        print(f"Markdown: {Resultado.Ruta_Markdown}")
        print(f"Paginas: {Resultado.Paginas_Procesadas}/{Resultado.Total_Paginas}")
        print(f"Palabras: {Resultado.Total_Palabras}")
        print()
        print(Resultado.Texto_Reporte, end="")
        print()

    _Imprimir_Resumen(Resultados, Carpeta_Salida)
    return 0


def _Seleccionar_Rutas_Gui(
    Rutas_Entrada: list[Path],
    Carpeta_Salida: Path | None,
) -> tuple[list[Path], Path | None]:
    import tkinter as tk
    from tkinter import filedialog

    Raiz = tk.Tk()
    Raiz.withdraw()
    if not Rutas_Entrada:
        Seleccion_Pdf: tuple[str, ...] = filedialog.askopenfilenames(
            title="Seleccionar uno o mas PDF",
            filetypes=[("PDF", "*.pdf")],
        )
        Rutas_Entrada = [Path(Ruta) for Ruta in Seleccion_Pdf]
    if Carpeta_Salida is None:
        Seleccion_Salida: str = filedialog.askdirectory(title="Seleccionar carpeta de salida")
        Carpeta_Salida = Path(Seleccion_Salida) if Seleccion_Salida else None
    Raiz.destroy()
    return Rutas_Entrada, Carpeta_Salida


def _Imprimir_Resumen(Resultados: list[ResultadoConversion], Carpeta_Salida: Path) -> None:
    Total_Paginas: int = sum(Resultado.Total_Paginas for Resultado in Resultados)
    Total_Palabras: int = sum(Resultado.Total_Palabras for Resultado in Resultados)
    print("# Resumen de conversion")
    print(f"- archivos_pdf: {len(Resultados)}")
    print(f"- carpeta_salida: {Carpeta_Salida}")
    print(f"- paginas_totales: {Total_Paginas}")
    print(f"- palabras_totales: {Total_Palabras}")


if __name__ == "__main__":
    raise SystemExit(main())
