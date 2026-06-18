import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class ConversionPdfTests(unittest.TestCase):
    def test_s1_convierte_pdf_generado_a_markdown_y_reporte_terminal(self):
        from src.conversor_pdf import Convertir_Pdf_A_Markdown, Crear_Pdf_Prueba

        with tempfile.TemporaryDirectory() as Carpeta_Temporal:
            Ruta_Temporal = Path(Carpeta_Temporal)
            Ruta_Pdf = Ruta_Temporal / "entrada.pdf"
            Ruta_Salida = Ruta_Temporal / "salida"
            Crear_Pdf_Prueba(Ruta_Pdf, "Titulo de prueba", "Contenido academico limpio.")

            Resultado = Convertir_Pdf_A_Markdown(Ruta_Pdf, Ruta_Salida)
            Texto_Markdown = Resultado.Ruta_Markdown.read_text(encoding="utf-8")

            self.assertTrue(Resultado.Ruta_Markdown.exists())
            self.assertFalse((Ruta_Salida / "entrada_reporte_revision.md").exists())
            self.assertIn("Reporte de revision Codex", Resultado.Texto_Reporte)
            self.assertEqual("# Titulo de prueba", Texto_Markdown.splitlines()[0])
            self.assertIn("Contenido academico limpio.", Texto_Markdown)
            self.assertGreater(Resultado.Total_Paginas, 0)
            self.assertGreater(Resultado.Total_Palabras, 0)
            self.assertTrue((Path.cwd() / "Informes" / "FUNCIONALIDADES.yaml").exists())
            self.assertFalse((Path.cwd() / "Contenido").exists())

    def test_genera_reporte_revision_en_terminal(self):
        from src.reporte_revision import Generar_Reporte_Revision

        with tempfile.TemporaryDirectory() as Carpeta_Temporal:
            Ruta_Temporal = Path(Carpeta_Temporal)
            Ruta_Markdown = Ruta_Temporal / "archivo.md"
            Ruta_Reporte = Ruta_Temporal / "reporte.md"
            Ruta_Markdown.write_text("# Titulo\n\nTexto academico suficiente para revisar.\n", encoding="utf-8")

            Reporte = Generar_Reporte_Revision(Ruta_Markdown, 1, 1, 6, 2)

            self.assertFalse(Ruta_Reporte.exists())
            self.assertIn("Reporte de revision Codex", Reporte.Texto_Reporte)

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
            self.assertFalse((Ruta_Salida / "entrada_reporte_revision.md").exists())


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
            self.assertFalse((Ruta_Salida / "entrada_uno_reporte_revision.md").exists())
            self.assertFalse((Ruta_Salida / "entrada_dos_reporte_revision.md").exists())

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

    def test_elimina_lineas_repetidas_largas(self):
        from src import conversor_pdf

        Paginas = [
            ["Encabezado repetido largo", "Contenido 1", "1"],
            ["Encabezado repetido largo", "Contenido 2", "2"],
            ["Encabezado repetido largo", "Contenido 3", "3"],
            ["Encabezado repetido largo", "Contenido 4", "4"],
        ]
        Repetidas = conversor_pdf._Detectar_Lineas_Repetidas(Paginas)
        Limpias = conversor_pdf._Limpiar_Lineas_Pagina(Paginas[0], Repetidas)

        self.assertIn("encabezado repetido largo", Repetidas)
        self.assertNotIn("Encabezado repetido largo", Limpias)
        self.assertNotIn("1", Limpias)

    def test_normaliza_acentos_y_cortes_de_linea_pdf(self):
        from src import conversor_pdf

        Texto = conversor_pdf._Normalizar_Espacios("T´opicos dimen- siones n´umeros")
        Texto_Final = conversor_pdf._Reparar_Cortes_Palabras("dimen-\nsiones")

        self.assertEqual("Tópicos dimensiones números", Texto)
        self.assertEqual("dimensiones", Texto_Final)
