"""studio/muestra.py — los datos de muestra de la ventana: un motor de pega y un árbol de carpetas inventado.

Las capturas y las pruebas de pulsación no pueden depender del disco del autor (las cifras cambiarían de una captura
a otra y la ruta de su carpeta de inicio saldría en la imagen), ni mucho menos lanzar el motor de verdad. Aquí hay un
`main.sh` que imprime un JSON fijo con el contrato de `lib/datos.sh`, simula una limpieza sin tocar nada y anota cada
orden que recibe (`ordenes.log`), y un árbol pequeño y determinista para el mapa del espacio.

No lo usa la ventana de verdad: solo `capturar.py` y `tests/`.
"""

from __future__ import annotations

import json
from pathlib import Path

GB, MB, KB = 2**30, 2**20, 2**10

DATOS = {
    "version": 1,
    "generado": "2026-12-24T06:00:00Z",
    "disco": {"libre_bytes": 22 * GB, "usado_pct": 91, "umbral_gb": 15, "aviso": None},
    "entradas": [
        {"id": "vm-bundles", "tipo": "contenido", "actua": False, "libera_bytes": 0, "elementos": 0,
         "que": "imágenes de máquina virtual que la aplicación de escritorio descarga y nunca limpia",
         "motivo": "no existe (todavía no se llenó)"},
        {"id": "navegador", "tipo": "contenido", "actua": True, "libera_bytes": 1016 * MB, "elementos": 4,
         "que": "la caché del navegador (flatpak)", "motivo": None},
        {"id": "cache-usuario", "tipo": "contenido", "actua": True, "libera_bytes": 412 * MB, "elementos": 11,
         "que": "~/.cache: modelos descargados, cachés de pytest y de los proyectos", "motivo": None},
        {"id": "registros", "tipo": "contenido", "actua": False, "libera_bytes": 0, "elementos": 0,
         "que": "los registros de la aplicación de escritorio", "motivo": "nada que retirar"},
        {"id": "paquetes-cli", "tipo": "versiones", "actua": True, "libera_bytes": 96 * MB, "elementos": 2,
         "que": "los paquetes de la CLI por versión: se guarda la más nueva", "motivo": None},
        {"id": "cache-js", "tipo": "contenido", "actua": False, "libera_bytes": 0, "elementos": 0,
         "que": "caché de JavaScript compilado de la aplicación de escritorio",
         "motivo": "ocupa 68 MB, menos del mínimo de 100 MB"},
        {"id": "flatpak", "tipo": "flatpak", "actua": False, "libera_bytes": 0, "elementos": 0,
         "que": "los runtimes de flatpak que ya no usa ninguna app", "motivo": "nada que retirar"},
        {"id": "snaps", "tipo": "snaps", "actua": True, "libera_bytes": 640 * MB, "elementos": 3,
         "que": "las revisiones viejas (deshabilitadas) de los snaps; pide root", "motivo": None},
        {"id": "bleachbit", "tipo": "bleachbit", "actua": False, "libera_bytes": 0, "elementos": 0,
         "que": "lo que BleachBit limpia y esta suite no: miniaturas y caché de KDE",
         "motivo": "BleachBit no está instalado o nunca se abrió (no tiene su bleachbit.ini)"},
        {"id": "papelera", "tipo": "papelera", "actua": False, "libera_bytes": 0, "elementos": 0,
         "que": "la papelera, pasados los días de gracia", "motivo": "nada que retirar"},
    ],
    "total_bytes": (1016 + 412 + 96 + 640) * MB,
    "entradas_que_actuan": 4,
    "unidades": [
        {"nombre": "pichay-limpiar.timer", "que": "retira las entradas de la carpeta de inicio",
         "calendario": "weekly", "instalada": True, "habilitada": "enabled",
         "ultima": "2026-12-21T11:04:27-05:00", "proxima": "2026-12-28T01:26:28-05:00",
         "saltadas": 0, "motivo_salto": "", "ambito": "usuario"},
        {"nombre": "pichay-aviso.timer", "que": "mira el espacio libre y avisa; solo lee",
         "calendario": "*:0/30", "instalada": True, "habilitada": "enabled",
         "ultima": "2026-12-24T01:02:05-05:00", "proxima": "2026-12-24T01:30:04-05:00",
         "saltadas": 0, "motivo_salto": "", "ambito": "usuario"},
        {"nombre": "pichay-snaps.timer", "que": "retira las revisiones viejas de los snaps (root)",
         "calendario": "weekly", "instalada": True, "habilitada": "enabled",
         "ultima": "2026-12-07T09:02:07-05:00", "proxima": "2026-12-28T00:17:59-05:00",
         "saltadas": 2, "motivo_salto": "el equipo no estaba enchufado a la corriente", "ambito": "sistema"},
    ],
}

_GUION = r"""#!/usr/bin/env bash
# Motor de pega (studio/muestra.py): imprime datos fijos, no toca nada y anota lo que le piden.
aqui="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
echo "$*" >> "$aqui/ordenes.log"
case "${1-}" in
    datos) cat "$aqui/datos.json" ;;
    limpiar)
        solo=""; aplicar=no
        while [ $# -gt 0 ]; do
            case "$1" in --solo) solo="$2"; shift ;; --aplicar) aplicar=sí ;; esac
            shift
        done
        echo "══ Lo que se puede retirar ══"
        echo "  ${solo:-las cuatro entradas que actúan}"
        if [ "$aplicar" = sí ]; then
            echo "[INFO ] (muestra) se habría retirado; el motor de pega no toca nada."
        else
            echo "[INFO ] simulación: no se tocó nada. Para retirarlas: pichay limpiar --aplicar"
        fi ;;
    *) echo "motor de pega: orden desconocida «${1-}»" >&2; exit 2 ;;
esac
"""


def motor_de_muestra(carpeta: Path, datos: dict | None = None) -> Path:
    """Escribe en `carpeta` un `main.sh` de pega con sus datos y devuelve su ruta."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / "datos.json").write_text(json.dumps(datos or DATOS, ensure_ascii=False), encoding="utf-8")
    guion = carpeta / "main.sh"
    guion.write_text(_GUION, encoding="utf-8")
    guion.chmod(0o755)
    return guion


def ordenes(motor: Path) -> list[str]:
    """Lo que se le pidió al motor de pega, una línea por orden."""
    registro = Path(motor).parent / "ordenes.log"
    return registro.read_text(encoding="utf-8").splitlines() if registro.is_file() else []


# nombre relativo → bytes; inventado, sin nada de nadie
ARBOL = {
    "videos/clase-01.mp4": 9 * MB, "videos/clase-02.mp4": 7 * MB, "videos/borrador.mkv": 3 * MB,
    "fotos/2026/playa.jpg": 2 * MB, "fotos/2026/cerro.jpg": 1800 * KB, "fotos/2026/feria.png": 2400 * KB,
    "fotos/2025/retrato.jpg": 900 * KB, "fotos/escaneos/acta.tiff": 3 * MB,
    "documentos/informe.pdf": 1400 * KB, "documentos/tesis.pdf": 2600 * KB, "documentos/notas.md": 24 * KB,
    "documentos/datos.csv": 700 * KB, "documentos/presupuesto.xlsx": 300 * KB,
    "codigo/app/main.py": 18 * KB, "codigo/app/modelo.py": 42 * KB, "codigo/app/vista.qml": 12 * KB,
    "codigo/node_modules/paquete.js": 1500 * KB, "codigo/node_modules/otro.js": 900 * KB,
    "codigo/compilado/app.bin": 4 * MB,
    "musica/disco/pista-01.flac": 3 * MB, "musica/disco/pista-02.flac": 2800 * KB, "musica/suelta.mp3": 600 * KB,
    "respaldo.zip": 5 * MB, "LEEME": 2 * KB,
}


def arbol_de_muestra(carpeta: Path) -> Path:
    """Crea en `carpeta` el árbol de muestra del mapa (unos 53 MB) y devuelve su raíz."""
    raiz = Path(carpeta)
    for relativo, tamano in ARBOL.items():
        archivo = raiz / relativo
        archivo.parent.mkdir(parents=True, exist_ok=True)
        with open(archivo, "wb") as f:      # disperso: mide lo que dice sin ocupar el disco de verdad
            f.truncate(tamano)
    return raiz
