# TDD conversion_pdf

- @s1 -> test_s1_convierte_pdf_generado_a_markdown_y_reporte_terminal
- multiple_pdf -> test_cli_sin_gui_convierte_multiples_pdf_al_mismo_output
- contrato actual: uno o mas PDFs entran juntos y todos salen como Markdown en la misma carpeta de salida
- reporte: solo terminal, sin `*_reporte_revision.md`
- verde: `PYTHONPYCACHEPREFIX=Repositorio/Cache/pycache_runtime python3 -m unittest discover -s Repositorio/Cache/tests -v` pasa con 8 tests
