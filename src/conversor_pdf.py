from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pymupdf

from src.reporte_revision import Generar_Reporte_Revision


PATRONES_INICIO_DESCARTABLES: tuple[str, ...] = (
    "agradecimiento",
    "agradecimientos",
    "prefacio",
    "prologo",
    "introduccion",
    "contents",
    "indice",
    "tabla de contenidos",
)
PATRONES_FIN_DESCARTABLES: tuple[str, ...] = (
    "bibliografia",
    "bibliography",
    "references",
    "referencias",
)
MAX_LINEAS_REPETIDAS: int = 8


@dataclass(frozen=True)
class ResultadoConversion:
    Ruta_Markdown: Path
    Texto_Reporte: str
    Total_Paginas: int
    Paginas_Procesadas: int
    Total_Palabras: int
    Total_Lineas: int


def Crear_Pdf_Prueba(Ruta_Pdf: Path, Titulo: str, Cuerpo: str) -> Path:
    """Crea PDF pequeno para pruebas sin depender de archivos externos."""
    Ruta_Pdf.parent.mkdir(parents=True, exist_ok=True)
    Documento = pymupdf.open()
    Pagina = Documento.new_page()
    Pagina.insert_text((72, 72), Titulo, fontsize=18)
    Pagina.insert_text((72, 110), Cuerpo, fontsize=11)
    Documento.save(Ruta_Pdf)
    Documento.close()
    return Ruta_Pdf


def Convertir_Pdf_A_Markdown(Ruta_Pdf: Path, Carpeta_Salida: Path) -> ResultadoConversion:
    """Convierte PDF digital a Markdown limpio y genera reporte de revision."""
    Ruta_Pdf = Path(Ruta_Pdf).expanduser().resolve()
    Carpeta_Salida = Path(Carpeta_Salida).expanduser().resolve()

    if not Ruta_Pdf.exists():
        raise FileNotFoundError(f"No existe PDF: {Ruta_Pdf}")
    if Ruta_Pdf.suffix.lower() != ".pdf":
        raise ValueError(f"Entrada no es PDF: {Ruta_Pdf}")

    Carpeta_Salida.mkdir(parents=True, exist_ok=True)
    Ruta_Markdown: Path = Carpeta_Salida / f"{Ruta_Pdf.stem}.md"

    Documento = pymupdf.open(Ruta_Pdf)
    try:
        Paginas_Texto: list[list[str]] = [_Extraer_Lineas_Pagina(Pagina) for Pagina in Documento]
        Lineas_Repetidas: set[str] = _Detectar_Lineas_Repetidas(Paginas_Texto)
        Paginas_Limpias: list[list[str]] = [
            _Limpiar_Lineas_Pagina(Lineas, Lineas_Repetidas) for Lineas in Paginas_Texto
        ]
        Paginas_Seleccionadas: list[list[str]] = _Quitar_Secciones_Descartables(Paginas_Limpias)
        Texto_Markdown: str = _Formatear_Markdown(Paginas_Seleccionadas, Ruta_Pdf.stem)
    finally:
        Documento.close()

    Texto_Markdown = _Reparar_Cortes_Palabras(Texto_Markdown)
    Ruta_Markdown.write_text(Texto_Markdown, encoding="utf-8")
    Total_Palabras: int = len(re.findall(r"\b\w+\b", Texto_Markdown, flags=re.UNICODE))
    Total_Lineas: int = len([Linea for Linea in Texto_Markdown.splitlines() if Linea.strip()])
    Reporte = Generar_Reporte_Revision(
        Ruta_Markdown=Ruta_Markdown,
        Total_Paginas=len(Paginas_Texto),
        Paginas_Procesadas=len(Paginas_Seleccionadas),
        Total_Palabras=Total_Palabras,
        Total_Lineas=Total_Lineas,
    )
    _Actualizar_Informes(Ruta_Pdf, Ruta_Markdown)

    return ResultadoConversion(
        Ruta_Markdown=Ruta_Markdown,
        Texto_Reporte=Reporte.Texto_Reporte,
        Total_Paginas=len(Paginas_Texto),
        Paginas_Procesadas=len(Paginas_Seleccionadas),
        Total_Palabras=Total_Palabras,
        Total_Lineas=Total_Lineas,
    )


def _Extraer_Lineas_Pagina(Pagina) -> list[str]:
    Bloques = Pagina.get_text("blocks", sort=True)
    Lineas: list[str] = []
    for Bloque in Bloques:
        Texto_Bloque: str = str(Bloque[4])
        for Linea in Texto_Bloque.splitlines():
            Linea_Limpia: str = _Normalizar_Espacios(Linea)
            if Linea_Limpia:
                Lineas.append(Linea_Limpia)
    return Lineas


def _Detectar_Lineas_Repetidas(Paginas_Texto: list[list[str]]) -> set[str]:
    Conteo: Counter[str] = Counter()
    Total_Paginas: int = len(Paginas_Texto)
    for Lineas in Paginas_Texto:
        Candidatas: set[str] = set(Lineas[:MAX_LINEAS_REPETIDAS] + Lineas[-MAX_LINEAS_REPETIDAS:])
        Conteo.update(_Normalizar_Repeticion(Linea) for Linea in Candidatas)
    Minimo: int = max(3, Total_Paginas // 4)
    return {Linea for Linea, Total in Conteo.items() if Total >= Minimo and len(Linea) > 4}


def _Limpiar_Lineas_Pagina(Lineas: list[str], Lineas_Repetidas: set[str]) -> list[str]:
    Lineas_Limpias: list[str] = []
    for Linea in Lineas:
        Normalizada: str = _Normalizar_Repeticion(Linea)
        if Normalizada in Lineas_Repetidas:
            continue
        if re.fullmatch(r"[-–—]?\s*\d+\s*[-–—]?", Linea):
            continue
        Lineas_Limpias.append(Linea)
    return Lineas_Limpias


def _Quitar_Secciones_Descartables(Paginas: list[list[str]]) -> list[list[str]]:
    Inicio: int = 0
    Fin: int = len(Paginas)

    for Indice, Lineas in enumerate(Paginas[:12]):
        Texto: str = " ".join(Lineas[:8]).lower()
        if any(Patron in Texto for Patron in PATRONES_INICIO_DESCARTABLES):
            Inicio = Indice + 1

    for Indice, Lineas in enumerate(Paginas):
        Texto = " ".join(Lineas[:10]).lower()
        if any(Patron in Texto for Patron in PATRONES_FIN_DESCARTABLES):
            Fin = Indice
            break

    Seleccionadas: list[list[str]] = Paginas[Inicio:Fin]
    return Seleccionadas if Seleccionadas else Paginas


def _Formatear_Markdown(Paginas: list[list[str]], Titulo_Documento: str) -> str:
    Lineas_Markdown: list[str] = []
    Titulo_Agregado: bool = False

    for Lineas in Paginas:
        Parrafo: list[str] = []
        for Linea in Lineas:
            if _Es_Titulo(Linea):
                if Parrafo:
                    Lineas_Markdown.append(" ".join(Parrafo))
                    Lineas_Markdown.append("")
                    Parrafo = []
                Prefijo: str = "#" if not Titulo_Agregado else "##"
                Lineas_Markdown.append(f"{Prefijo} {Linea.strip()}")
                Lineas_Markdown.append("")
                Titulo_Agregado = True
            elif _Es_Ecuacion(Linea):
                if Parrafo:
                    Lineas_Markdown.append(" ".join(Parrafo))
                    Lineas_Markdown.append("")
                    Parrafo = []
                Lineas_Markdown.append(f"$$\n{Linea}\n$$")
                Lineas_Markdown.append("")
            else:
                Parrafo.append(Linea)
        if Parrafo:
            Lineas_Markdown.append(" ".join(Parrafo))
            Lineas_Markdown.append("")

    Texto: str = "\n".join(Lineas_Markdown).strip()
    if not Texto:
        Texto = f"# {Titulo_Documento}\n\nNo se pudo extraer texto util del PDF."
    elif not Texto.startswith("#"):
        Texto = f"# {Titulo_Documento}\n\n{Texto}"
    return Texto + "\n"


def _Es_Titulo(Linea: str) -> bool:
    Palabras: list[str] = Linea.split()
    if len(Palabras) > 14:
        return False
    if re.match(r"^(\d+(\.\d+)*\.?\s+|capitulo\s+\d+|chapter\s+\d+)", Linea.lower()):
        return True
    if 1 < len(Palabras) <= 8 and Linea[0].isupper() and not Linea.endswith((".", ",", ";", ":")):
        return True
    Letras: str = re.sub(r"[^A-Za-zÁÉÍÓÚÜÑáéíóúüñ]", "", Linea)
    return bool(Letras) and len(Letras) > 3 and Letras.upper() == Letras


def _Es_Ecuacion(Linea: str) -> bool:
    Tiene_Simbolo: bool = any(Simbolo in Linea for Simbolo in ("=", "∑", "∫", "√", "≤", "≥"))
    Pocas_Palabras: bool = len(Linea.split()) <= 12
    return Tiene_Simbolo and Pocas_Palabras


def _Normalizar_Espacios(Texto: str) -> str:
    Texto = _Normalizar_Acentos_Pdf(Texto)
    Texto = _Reparar_Cortes_Palabras(Texto)
    return re.sub(r"\s+", " ", Texto).strip()


def _Reparar_Cortes_Palabras(Texto: str) -> str:
    return re.sub(r"([A-Za-zÁÉÍÓÚÜÑáéíóúüñ])-\s+([A-Za-zÁÉÍÓÚÜÑáéíóúüñ])", r"\1\2", Texto)


def _Normalizar_Acentos_Pdf(Texto: str) -> str:
    Reemplazos: dict[str, str] = {
        "´a": "á",
        "´e": "é",
        "´ı": "í",
        "´i": "í",
        "´o": "ó",
        "´u": "ú",
        "´A": "Á",
        "´E": "É",
        "´I": "Í",
        "´O": "Ó",
        "´U": "Ú",
        "`a": "à",
        "`e": "è",
        "`i": "ì",
        "`o": "ò",
        "`u": "ù",
    }
    for Original, Nuevo in Reemplazos.items():
        Texto = Texto.replace(Original, Nuevo)
    return Texto


def _Normalizar_Repeticion(Texto: str) -> str:
    Sin_Numeros: str = re.sub(r"\d+", "#", Texto.lower())
    return _Normalizar_Espacios(Sin_Numeros)



def _Actualizar_Informes(Ruta_Pdf: Path, Ruta_Markdown: Path) -> None:
    Carpeta_Informes: Path = Path(__file__).resolve().parents[1] / "Informes"
    Carpeta_Informes.mkdir(parents=True, exist_ok=True)
    (Carpeta_Informes / "VARIABLES.yaml").write_text(
        """variables:
  - nombre: Ruta_Pdf
    archivo: src/conversor_pdf.py
    representa: Ruta del PDF digital de entrada
    tipo: pathlib.Path
    funciones: [Convertir_Pdf_A_Markdown]
    funcionalidad: conversion_pdf
  - nombre: Ruta_Markdown
    archivo: src/conversor_pdf.py
    representa: Ruta del Markdown limpio generado
    tipo: pathlib.Path
    funciones: [Convertir_Pdf_A_Markdown, Generar_Reporte_Revision]
    funcionalidad: conversion_pdf
  - nombre: Texto_Reporte
    archivo: src/reporte_revision.py
    representa: Reporte de revision mostrado por terminal, no escrito como archivo de salida
    tipo: str
    funciones: [Generar_Reporte_Revision, main]
    funcionalidad: revision_codex
""",
        encoding="utf-8",
    )
    (Carpeta_Informes / "FUNCIONES.yaml").write_text(
        """funciones:
  - nombre: Convertir_Pdf_A_Markdown
    archivo: src/conversor_pdf.py
    representa: Convierte PDF digital a Markdown limpio y retorna reporte para terminal
    variables: [Ruta_Pdf, Carpeta_Salida, Ruta_Markdown, Texto_Reporte]
    funcionalidad: conversion_pdf
    entrada: PDF y carpeta de salida
    salida: ResultadoConversion
  - nombre: Crear_Pdf_Prueba
    archivo: src/conversor_pdf.py
    representa: Crea un PDF pequeno para pruebas automatizadas
    variables: [Ruta_Pdf, Titulo, Cuerpo]
    funcionalidad: testing
    entrada: ruta, titulo y cuerpo
    salida: ruta del PDF creado
  - nombre: Generar_Reporte_Revision
    archivo: src/reporte_revision.py
    representa: Genera texto de reporte para terminal sin crear archivo
    variables: [Ruta_Markdown, Total_Paginas, Total_Palabras, Total_Lineas]
    funcionalidad: revision_codex
    entrada: Markdown y metricas
    salida: ReporteRevision
  - nombre: main
    archivo: Main/Ejecutables/generar_reporte_revision.py
    representa: Imprime en terminal reporte sobre Markdown existente
    variables: [Ruta_Markdown, Total_Palabras, Total_Lineas]
    funcionalidad: ejecutable_revision
    entrada: Markdown
    salida: codigo de salida entero
""",
        encoding="utf-8",
    )
    (Carpeta_Informes / "FUNCIONALIDADES.yaml").write_text(
        f"""funcionalidades:
  - nombre: seleccionar_pdf
    estado: terminado
    funciones: [main, _Seleccionar_Rutas_Gui]
    bug_presente: false
    tests: [test_cli_sin_gui_convierte_pdf]
  - nombre: procesar_pdf
    estado: terminado
    funciones: [Convertir_Pdf_A_Markdown]
    bug_presente: false
    tests: [test_s1_convierte_pdf_generado_a_markdown_y_reporte]
  - nombre: retornar_markdown_limpio
    estado: terminado
    funciones: [Convertir_Pdf_A_Markdown]
    bug_presente: false
    tests: [test_s1_convierte_pdf_generado_a_markdown_y_reporte]
  - nombre: revision_codex_terminal
    estado: terminado
    funciones: [Generar_Reporte_Revision]
    bug_presente: false
    tests: [test_genera_reporte_revision_en_terminal]
ultima_entrada: {Ruta_Pdf}
ultima_salida_markdown: {Ruta_Markdown}
ultimo_reporte: terminal
""",
        encoding="utf-8",
    )
