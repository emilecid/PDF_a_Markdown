from __future__ import annotations

import re
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import dataclass
from io import StringIO
from pathlib import Path

import pymupdf


@dataclass(frozen=True)
class ResultadoConversion:
    Ruta_Markdown: Path | None
    Total_Paginas: int
    Paginas_Generables: int
    Paginas_Perdidas: list[int]
    Total_Palabras: int
    Total_Lineas: int
    Mensaje_Error: str | None = None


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
        Paginas: list[list[str]] = [_Extraer_Elementos_Pagina(Pagina) for Pagina in Documento]
    finally:
        Documento.close()

    Paginas_Perdidas: list[int] = [
        Numero_Pagina
        for Numero_Pagina, Elementos in enumerate(Paginas, start=1)
        if not Elementos
    ]
    Paginas_Generables: int = len(Paginas) - len(Paginas_Perdidas)

    if Paginas_Generables == 0:
        return ResultadoConversion(
            Ruta_Markdown=None,
            Total_Paginas=len(Paginas),
            Paginas_Generables=0,
            Paginas_Perdidas=Paginas_Perdidas,
            Total_Palabras=0,
            Total_Lineas=0,
            Mensaje_Error="No se pudo identificar texto generable en el PDF.",
        )

    Texto_Markdown: str = _Formatear_Markdown(Paginas, Ruta_Pdf.stem)
    Texto_Markdown = _Reparar_Cortes_Palabras(Texto_Markdown)
    Ruta_Markdown.write_text(Texto_Markdown, encoding="utf-8")
    Total_Palabras: int = len(re.findall(r"\b\w+\b", Texto_Markdown, flags=re.UNICODE))
    Total_Lineas: int = len([Linea for Linea in Texto_Markdown.splitlines() if Linea.strip()])

    return ResultadoConversion(
        Ruta_Markdown=Ruta_Markdown,
        Total_Paginas=len(Paginas),
        Paginas_Generables=Paginas_Generables,
        Paginas_Perdidas=Paginas_Perdidas,
        Total_Palabras=Total_Palabras,
        Total_Lineas=Total_Lineas,
    )


def _Extraer_Elementos_Pagina(Pagina) -> list[str]:
    Elementos: list[str] = []
    Elementos.extend(_Extraer_Tablas_Pagina(Pagina))
    Lineas: list[str] = _Extraer_Lineas_Pagina(Pagina)
    Elementos.extend(_Formatear_Tablas_No_Detectadas(Lineas))
    return Elementos


def _Extraer_Tablas_Pagina(Pagina) -> list[str]:
    if not hasattr(Pagina, "find_tables"):
        return []

    try:
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            Buscador_Tablas = Pagina.find_tables()
    except Exception:
        return []

    Tablas: list = list(getattr(Buscador_Tablas, "tables", []) or [])
    Markdown_Tablas: list[str] = []
    for Tabla in Tablas:
        Markdown_Tabla: str = ""
        if hasattr(Tabla, "to_markdown"):
            Markdown_Tabla = str(Tabla.to_markdown()).strip()
        if not Markdown_Tabla and hasattr(Tabla, "extract"):
            Markdown_Tabla = _Convertir_Filas_A_Markdown(Tabla.extract())
        if Markdown_Tabla:
            Markdown_Tablas.append(Markdown_Tabla)
    return Markdown_Tablas


def _Extraer_Lineas_Pagina(Pagina) -> list[str]:
    Bloques: list = Pagina.get_text("blocks", sort=True) or []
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
    if not Texto.startswith("#"):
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
    Tiene_Simbolo: bool = any(
        Simbolo in Linea
        for Simbolo in ("=", "∑", "∫", "√", "≤", "≥", "\\sum", "\\int", "\\frac", "^", "_")
    )
    Pocas_Palabras: bool = len(Linea.split()) <= 12
    return Tiene_Simbolo and Pocas_Palabras


def _Formatear_Tablas_No_Detectadas(Lineas: list[str]) -> list[str]:
    Elementos: list[str] = []
    Indice: int = 0
    while Indice < len(Lineas):
        if not _Parece_Fila_Tabla(Lineas[Indice]):
            Elementos.append(Lineas[Indice])
            Indice += 1
            continue

        Filas_Tabla: list[list[str]] = []
        while Indice < len(Lineas) and _Parece_Fila_Tabla(Lineas[Indice]):
            Filas_Tabla.append(_Separar_Columnas(Lineas[Indice]))
            Indice += 1

        if len(Filas_Tabla) >= 2 and _Columnas_Similares(Filas_Tabla):
            Elementos.append(_Convertir_Filas_A_Aviso_Pipes(Filas_Tabla))
        else:
            Elementos.extend([" | ".join(Fila) for Fila in Filas_Tabla])
    return Elementos


def _Parece_Fila_Tabla(Linea: str) -> bool:
    Columnas: list[str] = _Separar_Columnas(Linea)
    return len(Columnas) >= 2


def _Separar_Columnas(Linea: str) -> list[str]:
    Linea = Linea.strip().strip("|")
    if "|" in Linea:
        return [Columna.strip() for Columna in Linea.split("|") if Columna.strip()]
    if ";" in Linea:
        return [Columna.strip() for Columna in Linea.split(";") if Columna.strip()]
    if "," in Linea:
        return [Columna.strip() for Columna in Linea.split(",") if Columna.strip()]
    return [Columna.strip() for Columna in re.split(r"\s{2,}", Linea) if Columna.strip()]


def _Columnas_Similares(Filas: list[list[str]]) -> bool:
    Cantidades: list[int] = [len(Fila) for Fila in Filas]
    return max(Cantidades) - min(Cantidades) <= 1


def _Convertir_Filas_A_Aviso_Pipes(Filas: list[list[str]]) -> str:
    return "Nota: Aquí va una tabla con el contenido:\n\n" + _Convertir_Filas_A_Markdown(Filas)


def _Convertir_Filas_A_Markdown(Filas: list[list[str]]) -> str:
    Filas_Limpias: list[list[str]] = [
        [str(Celda or "").strip() for Celda in Fila]
        for Fila in Filas
        if any(str(Celda or "").strip() for Celda in Fila)
    ]
    if not Filas_Limpias:
        return ""

    Total_Columnas: int = max(len(Fila) for Fila in Filas_Limpias)
    Filas_Normalizadas: list[list[str]] = [
        Fila + [""] * (Total_Columnas - len(Fila))
        for Fila in Filas_Limpias
    ]
    Encabezado: list[str] = Filas_Normalizadas[0]
    Separador: list[str] = ["---"] * Total_Columnas
    Cuerpo: list[list[str]] = Filas_Normalizadas[1:]
    Filas_Markdown: list[list[str]] = [Encabezado, Separador, *Cuerpo]
    return "\n".join("| " + " | ".join(Fila) + " |" for Fila in Filas_Markdown)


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
