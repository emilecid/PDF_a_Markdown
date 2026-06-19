from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import pymupdf


@dataclass(frozen=True)
class ResultadoConversion:
    Ruta_Markdown: Path
    Total_Paginas: int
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
    """Convierte PDF digital a Markdown sin descartar paginas ni secciones."""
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
        Texto_Markdown: str = _Formatear_Markdown(Paginas_Texto, Ruta_Pdf.stem)
    finally:
        Documento.close()

    Texto_Markdown = _Reparar_Cortes_Palabras(Texto_Markdown)
    Ruta_Markdown.write_text(Texto_Markdown, encoding="utf-8")
    Total_Palabras: int = len(re.findall(r"\b\w+\b", Texto_Markdown, flags=re.UNICODE))
    Total_Lineas: int = len([Linea for Linea in Texto_Markdown.splitlines() if Linea.strip()])

    return ResultadoConversion(
        Ruta_Markdown=Ruta_Markdown,
        Total_Paginas=len(Paginas_Texto),
        Total_Palabras=Total_Palabras,
        Total_Lineas=Total_Lineas,
    )


def _Extraer_Lineas_Pagina(Pagina) -> list[str]:
    Bloques = Pagina.get_text("blocks", sort=True) or []
    Lineas: list[str] = []
    for Bloque in Bloques:
        Texto_Bloque: str = str(Bloque[4])
        for Linea in Texto_Bloque.splitlines():
            Linea_Limpia: str = _Normalizar_Espacios(Linea)
            if Linea_Limpia:
                Lineas.append(Linea_Limpia)
    if not Lineas:
        Texto_Plano: str = Pagina.get_text("text", sort=True) or ""
        Lineas = [
            _Normalizar_Espacios(Linea)
            for Linea in Texto_Plano.splitlines()
            if _Normalizar_Espacios(Linea)
        ]
    return Lineas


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
