#!/usr/bin/env bash
# tests/run.sh — todas las comprobaciones de pichay: sintaxis y después las pruebas.
set -euo pipefail
AQUI="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)"
cd "$AQUI"

echo "── sintaxis ──"
bash -n main.sh
for f in lib/*.sh config.sh sbin/pichay-snaps; do bash -n "$f"; done
/usr/bin/python3 -m py_compile tests/*.py studio/main.py studio/capturar.py studio/muestra.py studio/pichay_app/*.py \
    studio/pichay_app/services/*.py studio/pichay_app/controladores/*.py
echo "  ok: $(ls lib/*.sh config.sh sbin/pichay-snaps main.sh | wc -l) archivos de Bash y $(find studio tests -name '*.py' | wc -l) de Python"

echo "── el contrato de datos: JSON válido y con la versión que la ventana entiende ──"
./main.sh datos | /usr/bin/python3 -c "
import json, sys
d = json.load(sys.stdin)
assert d['version'] == 1, f\"contrato v{d['version']}: la ventana espera la 1\"
for clave in ('disco', 'entradas', 'unidades', 'total_bytes'):
    assert clave in d, f'falta «{clave}» en la salida de datos'
print(f\"  ok: {len(d['entradas'])} entradas y {len(d['unidades'])} unidades\")
"

echo "── unidades: que las plantillas no lleven la carpeta de inicio literal (N 5.1, 5.3) ──"
if grep -rn "$HOME" systemd/*.in 2>/dev/null; then
    echo "  FALLA: una plantilla lleva la ruta literal de la carpeta de inicio" >&2
    exit 1
fi
echo "  ok: las $(ls systemd/*.in | wc -l) plantillas usan %h o una variable"

echo "── pruebas ──"
# Las pruebas son unittest, así que corren con o sin pytest. El intérprete del sistema no siempre
# tiene pytest (basta que una migración de conda se lo lleve), y eso no debe impedir verificarlas.
if python3 -c 'import pytest' 2>/dev/null; then
    exec python3 -m pytest -q tests
fi
echo "  (sin pytest: se corren con unittest)"
exec /usr/bin/python3 -m unittest discover -s tests -p 'test_*.py'
