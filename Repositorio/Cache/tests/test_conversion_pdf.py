import tempfile
import unittest
import shutil
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import pymupdf


RUTA_RAIZ: Path = Path(__file__).resolve().parents[3]
RUTA_INPUT: Path = RUTA_RAIZ / "Main" / "Input"
RUTA_CACHE_TEST: Path = RUTA_RAIZ / "Repositorio" / "Cache" / "Test"


def Crear_Pdf_Prueba(Ruta_Pdf: Path, Titulo: str, Cuerpo: str) -> Path:
    Ruta_Pdf.parent.mkdir(parents=True, exist_ok=True)
    Documento = pymupdf.open()
    Pagina = Documento.new_page()
    Pagina.insert_text((72, 72), Titulo, fontsize=18)
    Pagina.insert_text((72, 110), Cuerpo, fontsize=11)
    Documento.save(Ruta_Pdf)
    Documento.close()
    return Ruta_Pdf


class ConversionPdfTests(unittest.TestCase):
    def test_convierte_pdf_generado_a_markdown(self):
        from src.conversor_pdf import Convertir_Pdf_A_Markdown

        with tempfile.TemporaryDirectory() as Carpeta_Temporal:
            Ruta_Temporal = Path(Carpeta_Temporal)
            Ruta_Pdf = Ruta_Temporal / "entrada.pdf"
            Ruta_Salida = Ruta_Temporal / "salida"
            Crear_Pdf_Prueba(Ruta_Pdf, "Titulo de prueba", "Contenido academico limpio.")

            Resultado = Convertir_Pdf_A_Markdown(Ruta_Pdf, Ruta_Salida)
            Texto_Markdown = Resultado.Ruta_Markdown.read_text(encoding="utf-8")

            self.assertTrue(Resultado.Ruta_Markdown.exists())
            self.assertEqual("# Titulo de prueba", Texto_Markdown.splitlines()[0])
            self.assertIn("Contenido academico limpio.", Texto_Markdown)
            self.assertEqual(1, Resultado.Total_Paginas)
            self.assertEqual(1, Resultado.Paginas_Generables)
            self.assertEqual([], Resultado.Paginas_Perdidas)
            self.assertGreater(Resultado.Total_Palabras, 0)

    def test_no_recorta_paginas_secciones_lineas_repetidas_ni_numeros(self):
        from src.conversor_pdf import Convertir_Pdf_A_Markdown

        with tempfile.TemporaryDirectory() as Carpeta_Temporal:
            Ruta_Temporal = Path(Carpeta_Temporal)
            Ruta_Pdf = Ruta_Temporal / "entrada_larga.pdf"
            Documento = pymupdf.open()
            Textos = [
                ["Prefacio que debe conservarse", "1"],
                ["Indice que debe conservarse", "2"],
                ["Encabezado repetido largo", "Capitulo con references dentro del contenido", "3"],
                ["Encabezado repetido largo", "Bibliografia comentada que debe conservarse", "4"],
                ["Encabezado repetido largo", "Cierre que tambien debe conservarse", "5"],
            ]
            for Lineas in Textos:
                Pagina = Documento.new_page()
                Posicion_Y = 72
                for Linea in Lineas:
                    Pagina.insert_text((72, Posicion_Y), Linea, fontsize=12)
                    Posicion_Y += 24
            Documento.save(Ruta_Pdf)
            Documento.close()

            Resultado = Convertir_Pdf_A_Markdown(Ruta_Pdf, Ruta_Temporal / "salida")
            Texto_Markdown = Resultado.Ruta_Markdown.read_text(encoding="utf-8")

            self.assertEqual(5, Resultado.Total_Paginas)
            for Lineas in Textos:
                for Linea in Lineas:
                    self.assertIn(Linea, Texto_Markdown)

    def test_cli_sin_gui_convierte_pdf(self):
        from src.cli import main

        with tempfile.TemporaryDirectory() as Carpeta_Temporal:
            Ruta_Temporal = Path(Carpeta_Temporal)
            Ruta_Pdf = Ruta_Temporal / "entrada.pdf"
            Ruta_Salida = Ruta_Temporal / "salida"
            Crear_Pdf_Prueba(Ruta_Pdf, "Titulo CLI", "Contenido desde CLI.")

            Salida_Consola: StringIO = StringIO()
            with patch("sys.argv", ["cli", "--entrada", str(Ruta_Pdf), "--salida", str(Ruta_Salida), "--sin-gui"]):
                with patch("sys.stdout", Salida_Consola):
                    Codigo = main()

            Texto_Consola: str = Salida_Consola.getvalue()
            Lineas_Consola: list[str] = [Linea for Linea in Texto_Consola.splitlines() if Linea.strip()]

            self.assertEqual(Codigo, 0)
            self.assertTrue((Ruta_Salida / "entrada.md").exists())
            self.assertEqual(1, len(Lineas_Consola))
            self.assertEqual(
                "Nombre del documento PDF: entrada.pdf - "
                "Cantidad de paginas del archivo: 1 - "
                "Cantidad de paginas procesadas: 1 - "
                "Porcentaje de paginas procesadas: 100.00% - "
                "Paginas faltantes: ninguna - "
                "Cantidad de palabras: 5",
                Lineas_Consola[0],
            )

    def test_cli_informa_pdf_sin_paginas_detectables(self):
        from src.cli import main

        with tempfile.TemporaryDirectory() as Carpeta_Temporal:
            Ruta_Temporal = Path(Carpeta_Temporal)
            Ruta_Pdf = Ruta_Temporal / "vacio.pdf"
            Ruta_Salida = Ruta_Temporal / "salida"
            Documento = pymupdf.open()
            Documento.new_page()
            Documento.save(Ruta_Pdf)
            Documento.close()

            Salida_Consola: StringIO = StringIO()
            with patch("sys.argv", ["cli", "--entrada", str(Ruta_Pdf), "--salida", str(Ruta_Salida), "--sin-gui"]):
                with patch("sys.stdout", Salida_Consola):
                    Codigo = main()

            Texto_Consola: str = Salida_Consola.getvalue()
            Lineas_Consola: list[str] = [Linea for Linea in Texto_Consola.splitlines() if Linea.strip()]

            self.assertEqual(Codigo, 0)
            self.assertFalse((Ruta_Salida / "vacio.md").exists())
            self.assertEqual(["vacio.pdf -> No se pudo procesar"], Lineas_Consola)

    def test_cli_sin_gui_convierte_multiples_pdf_al_mismo_output(self):
        from src.cli import main

        with tempfile.TemporaryDirectory() as Carpeta_Temporal:
            Ruta_Temporal = Path(Carpeta_Temporal)
            Ruta_Pdf_1 = Ruta_Temporal / "entrada_uno.pdf"
            Ruta_Pdf_2 = Ruta_Temporal / "entrada_dos.pdf"
            Ruta_Salida = Ruta_Temporal / "salida"
            Crear_Pdf_Prueba(Ruta_Pdf_1, "Titulo Uno", "Contenido uno.")
            Crear_Pdf_Prueba(Ruta_Pdf_2, "Titulo Dos", "Contenido dos.")

            with patch(
                "sys.argv",
                [
                    "cli",
                    "--entrada",
                    str(Ruta_Pdf_1),
                    str(Ruta_Pdf_2),
                    "--salida",
                    str(Ruta_Salida),
                    "--sin-gui",
                ],
            ):
                Codigo = main()

            self.assertEqual(Codigo, 0)
            self.assertTrue((Ruta_Salida / "entrada_uno.md").exists())
            self.assertTrue((Ruta_Salida / "entrada_dos.md").exists())

    def test_pdf_real_de_main_input_se_convierte_en_cache_test(self):
        from src.conversor_pdf import Convertir_Pdf_A_Markdown

        Archivos_Pdf: list[Path] = sorted(RUTA_INPUT.glob("*.pdf"))
        self.assertTrue(Archivos_Pdf, "Debe existir al menos un PDF en Main/Input para testing.")

        Ruta_Salida: Path = RUTA_CACHE_TEST / "salida_pdf_real"
        if Ruta_Salida.exists():
            shutil.rmtree(Ruta_Salida)

        Resultado = Convertir_Pdf_A_Markdown(Archivos_Pdf[0], Ruta_Salida)
        Texto_Markdown: str = Resultado.Ruta_Markdown.read_text(encoding="utf-8")

        self.assertTrue(Resultado.Ruta_Markdown.exists())
        self.assertGreater(Resultado.Total_Paginas, 0)
        self.assertGreater(Resultado.Total_Palabras, 20)
        self.assertIn("#", Texto_Markdown)

    def test_heuristicas_de_titulo_y_ecuacion(self):
        from src import conversor_pdf

        self.assertTrue(conversor_pdf._Es_Titulo("1. Algebra lineal"))
        self.assertTrue(conversor_pdf._Es_Titulo("TITULO GENERAL"))
        self.assertTrue(conversor_pdf._Es_Titulo("Titulo corto"))
        self.assertFalse(conversor_pdf._Es_Titulo("Esta linea es demasiado larga para ser considerada titulo por el conversor local y debe quedar como parrafo normal"))
        self.assertFalse(conversor_pdf._Es_Titulo("texto normal."))
        self.assertTrue(conversor_pdf._Es_Ecuacion("A = B + C"))
        self.assertTrue(conversor_pdf._Es_Ecuacion("\\sum_{i=1}^n x_i"))
        self.assertFalse(conversor_pdf._Es_Ecuacion("Esta linea tiene = pero demasiadas palabras para ser tratada como ecuacion corta dentro del Markdown"))

    def test_formatea_dos_titulos_con_niveles_distintos(self):
        from src import conversor_pdf

        Texto = conversor_pdf._Formatear_Markdown(
            [["Titulo uno", "Parrafo inicial.", "Titulo dos", "Parrafo siguiente."]],
            "documento",
        )
        Lineas = Texto.splitlines()

        self.assertIn("# Titulo uno", Lineas)
        self.assertIn("## Titulo dos", Lineas)
        self.assertNotIn("# Titulo dos", Lineas)

    def test_normaliza_acentos_y_cortes_de_linea_pdf(self):
        from src import conversor_pdf

        Texto = conversor_pdf._Normalizar_Espacios("T´opicos dimen- siones n´umeros")
        Texto_Final = conversor_pdf._Reparar_Cortes_Palabras("dimen-\nsiones")

        self.assertEqual("Tópicos dimensiones números", Texto)
        self.assertEqual("dimensiones", Texto_Final)

    def test_tabla_no_detectada_se_deja_como_aviso_pipes(self):
        from src.conversor_pdf import Convertir_Pdf_A_Markdown

        with tempfile.TemporaryDirectory() as Carpeta_Temporal:
            Ruta_Temporal = Path(Carpeta_Temporal)
            Ruta_Pdf = Ruta_Temporal / "tabla_texto.pdf"
            Documento = pymupdf.open()
            Pagina = Documento.new_page()
            Pagina.insert_text((72, 72), "Nombre;Valor;Estado", fontsize=11)
            Pagina.insert_text((72, 92), "A;10;Activo", fontsize=11)
            Pagina.insert_text((72, 112), "B;20;Inactivo", fontsize=11)
            Documento.save(Ruta_Pdf)
            Documento.close()

            Resultado = Convertir_Pdf_A_Markdown(Ruta_Pdf, Ruta_Temporal / "salida")
            Texto_Markdown = Resultado.Ruta_Markdown.read_text(encoding="utf-8")

            self.assertIn("Nota: Aquí va una tabla con el contenido:", Texto_Markdown)
            self.assertIn("| Nombre | Valor | Estado |", Texto_Markdown)
            self.assertIn("| A | 10 | Activo |", Texto_Markdown)

    def test_tabla_por_espacios_repetidos_se_deja_como_aviso_pipes(self):
        from src import conversor_pdf

        Elementos = conversor_pdf._Formatear_Tablas_No_Detectadas(
            [
                "Nombre  Valor  Estado",
                "A  10  Activo",
                "B  20  Inactivo",
            ]
        )

        Texto_Markdown = "\n".join(Elementos)

        self.assertIn("Nota: Aquí va una tabla con el contenido:", Texto_Markdown)
        self.assertIn("| Nombre | Valor | Estado |", Texto_Markdown)
        self.assertIn("| B | 20 | Inactivo |", Texto_Markdown)

    def test_pdf_sin_paginas_generables_no_crea_markdown(self):
        from src.conversor_pdf import Convertir_Pdf_A_Markdown

        with tempfile.TemporaryDirectory() as Carpeta_Temporal:
            Ruta_Temporal = Path(Carpeta_Temporal)
            Ruta_Pdf = Ruta_Temporal / "vacio.pdf"
            Ruta_Salida = Ruta_Temporal / "salida"
            Documento = pymupdf.open()
            Documento.new_page()
            Documento.save(Ruta_Pdf)
            Documento.close()

            Resultado = Convertir_Pdf_A_Markdown(Ruta_Pdf, Ruta_Salida)

            self.assertIsNone(Resultado.Ruta_Markdown)
            self.assertFalse((Ruta_Salida / "vacio.md").exists())
            self.assertEqual([1], Resultado.Paginas_Perdidas)
            self.assertEqual("No se pudo identificar texto generable en el PDF.", Resultado.Mensaje_Error)
