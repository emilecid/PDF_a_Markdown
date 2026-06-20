from __future__ import annotations

import argparse
from pathlib import Path

from src.conversor_pdf import Convertir_Pdf_A_Markdown, ResultadoConversion


RUTA_RAIZ: Path = Path(__file__).resolve().parents[1]
RUTA_INPUT: Path = RUTA_RAIZ / "Main" / "Input"
RUTA_OUTPUT: Path = RUTA_RAIZ / "Main" / "Output"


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
        Carpeta_Salida = RUTA_OUTPUT

    Resultados: list[ResultadoConversion] = []
    for Ruta_Entrada in Rutas_Entrada:
        Resultado = Convertir_Pdf_A_Markdown(Ruta_Entrada, Carpeta_Salida)
        Resultados.append(Resultado)
        _Imprimir_Resultado(Ruta_Entrada, Resultado)
    return 0


def _Imprimir_Resultado(Ruta_Entrada: Path, Resultado: ResultadoConversion) -> None:
    Nombre_Documento: str = Path(Ruta_Entrada).name
    if Resultado.Ruta_Markdown is None:
        print(f"{Nombre_Documento} -> No se pudo procesar")
        return

    Porcentaje_Procesado: float = _Calcular_Porcentaje_Procesado(Resultado)
    if Resultado.Paginas_Perdidas:
        Paginas: str = ", ".join(str(Pagina) for Pagina in Resultado.Paginas_Perdidas)
        Texto_Paginas_Faltantes: str = f"Paginas faltantes: {Paginas}"
    else:
        Texto_Paginas_Faltantes = "Paginas faltantes: ninguna"
    print(
        f"Nombre del documento PDF: {Nombre_Documento} - "
        f"Cantidad de paginas del archivo: {Resultado.Total_Paginas} - "
        f"Cantidad de paginas procesadas: {Resultado.Paginas_Generables} - "
        f"Porcentaje de paginas procesadas: {Porcentaje_Procesado:.2f}% - "
        f"{Texto_Paginas_Faltantes} - "
        f"Cantidad de palabras: {Resultado.Total_Palabras}"
    )


def _Calcular_Porcentaje_Procesado(Resultado: ResultadoConversion) -> float:
    if Resultado.Total_Paginas == 0:
        return 0.0
    return (Resultado.Paginas_Generables / Resultado.Total_Paginas) * 100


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
            initialdir=RUTA_INPUT,
            filetypes=[("PDF", "*.pdf")],
        )
        Rutas_Entrada = [Path(Ruta) for Ruta in Seleccion_Pdf]
    if Carpeta_Salida is None:
        Carpeta_Salida = RUTA_OUTPUT
    Raiz.destroy()
    return Rutas_Entrada, Carpeta_Salida


if __name__ == "__main__":
    raise SystemExit(main())
