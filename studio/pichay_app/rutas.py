"""pichay_app/rutas.py — rutas canónicas de la ventana de Pichay.

Las propias (qml/, recursos/) cuelgan de studio/; el programa de terminal y su configuración, de la raíz del repo.
"""

from pathlib import Path

STUDIO_DIR = Path(__file__).resolve().parents[1]          # pichay/studio
REPO = STUDIO_DIR.parent                                   # pichay
APP_DIR = STUDIO_DIR / "pichay_app"
QML_DIR = APP_DIR / "qml"
RECURSOS_DIR = APP_DIR / "recursos"

PROGRAMA = REPO / "main.sh"                                # el motor; la ventana no reimplementa lo que borra
CONFIG = REPO / "config.sh"                                # la fuente de ENTRADAS, NIVELES_DISCO y las unidades
