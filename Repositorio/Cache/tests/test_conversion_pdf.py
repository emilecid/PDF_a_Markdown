import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pymupdf


class ConversionPdfTests(unittest.TestCase):
    def test_convierte_pdf_generado_a_markdown(self):
        from src.conversor_pdf import Convertir_Pdf_A_Markdown, Crear_Pdf_Prueba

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
        from src.conversor_pdf import Crear_Pdf_Prueba

        with tempfile.TemporaryDirectory() as Carpeta_Temporal:
            Ruta_Temporal = Path(Carpeta_Temporal)
            Ruta_Pdf = Ruta_Temporal / "entrada.pdf"
            Ruta_Salida = Ruta_Temporal / "salida"
            Crear_Pdf_Prueba(Ruta_Pdf, "Titulo CLI", "Contenido desde CLI.")

            with patch("sys.argv", ["cli", "--entrada", str(Ruta_Pdf), "--salida", str(Ruta_Salida), "--sin-gui"]):
                Codigo = main()

            self.assertEqual(Codigo, 0)
            self.assertTrue((Ruta_Salida / "entrada.md").exists())

    def test_cli_sin_gui_convierte_multiples_pdf_al_mismo_output(self):
        from src.cli import main
        from src.conversor_pdf import Crear_Pdf_Prueba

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

    def test_heuristicas_de_titulo_y_ecuacion(self):
        from src import conversor_pdf

        self.assertTrue(conversor_pdf._Es_Titulo("1. Algebra lineal"))
        self.assertTrue(conversor_pdf._Es_Titulo("TITULO GENERAL"))
        self.assertTrue(conversor_pdf._Es_Titulo("Titulo corto"))
        self.assertFalse(conversor_pdf._Es_Titulo("Esta linea es demasiado larga para ser considerada titulo por el conversor local y debe quedar como parrafo normal"))
        self.assertFalse(conversor_pdf._Es_Titulo("texto normal."))
        self.assertTrue(conversor_pdf._Es_Ecuacion("A = B + C"))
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
