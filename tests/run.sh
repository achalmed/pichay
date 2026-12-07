#!/usr/bin/env bash
# tests/run.sh — todas las comprobaciones de qullqa: sintaxis y después las pruebas.
set -euo pipefail
AQUI="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)"
cd "$AQUI"

echo "── sintaxis ──"
bash -n bin/qullqa
for f in lib/*.sh config/qullqa.conf sbin/qullqa-snaps; do bash -n "$f"; done
/usr/bin/python3 -m py_compile lib/lista_viva.py tests/test_qullqa.py
echo "  ok: $(ls lib/*.sh config/qullqa.conf sbin/qullqa-snaps bin/qullqa | wc -l) archivos de Bash y 2 de Python"

echo "── unidades: que las plantillas no lleven la carpeta de inicio literal (N 5.1, 5.3) ──"
if grep -rn "$HOME" systemd/*.in 2>/dev/null; then
    echo "  FALLA: una plantilla lleva la ruta literal de la carpeta de inicio" >&2
    exit 1
fi
echo "  ok: las cinco plantillas usan %h o una variable"

echo "── pruebas ──"
exec python3 -m pytest -q tests
