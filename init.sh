#!/usr/bin/env bash
set -euo pipefail

export PYTHONPYCACHEPREFIX="Repositorio/Cache/pycache_runtime"
python3 -m py_compile src/conversor_pdf.py src/cli.py Main/Ejecutables/PDF_a_MD.py
python3 -m unittest discover -s Repositorio/Cache/tests -v
test -f Instrucciones/TEST.yaml
test -d Main/Ejecutables
test -d Main/Input
find Main/Input -maxdepth 1 -type f -name '*.pdf' | grep -q .
echo "entorno listo"
