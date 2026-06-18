#!/usr/bin/env bash
set -euo pipefail

export PYTHONPYCACHEPREFIX="Repositorio/Cache/pycache_runtime"
python3 -m py_compile src/conversor_pdf.py src/reporte_revision.py src/cli.py Main/Ejecutables/convertir_pdf_md.py Main/Ejecutables/generar_reporte_revision.py Repositorio/Cache/tools/mutate.py
python3 -m unittest discover -s Repositorio/Cache/tests -v
test -f Repositorio/Cache/features/conversion_pdf.feature
test -f Instrucciones/TEST.yaml
test -d Informes
test -d Main/Ejecutables
test ! -e Main/Input
test ! -e Main/Output
echo "entorno listo"
