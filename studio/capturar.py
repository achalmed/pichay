#!/usr/bin/python3
"""studio/capturar.py — una captura de Pichay Studio para la documentación, sin tocar el escritorio ni las
preferencias del autor: configuración y caché van a una carpeta temporal.

    /usr/bin/python3 studio/capturar.py docs/figuras/pichay.png
    /usr/bin/python3 studio/capturar.py salida.png --esquema ~/.local/share/color-schemes/LliphiOscuro.colors
"""

import argparse
import os
import shutil
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("salida")
    ap.add_argument("--esquema", default="", help="archivo .colors del esquema de color")
    ap.add_argument("--espera", type=int, default=2500, help="ms antes de disparar (el disco tarda en leerse)")
    ap.add_argument("--vista", default="", choices=["", "resumen", "mapa", "extensiones"], help="qué pantalla")
    ap.add_argument("--carpeta", default="", help="la carpeta que mide el mapa")
    args = ap.parse_args()

    # preferencias y caché aparte: una captura no debe cambiarle nada al autor
    tmp = tempfile.mkdtemp(prefix="pichay-captura-")
    os.environ.update(XDG_CONFIG_HOME=f"{tmp}/config", XDG_CACHE_HOME=f"{tmp}/cache",
                      XDG_DATA_HOME=f"{tmp}/data")
    # ...pero las unidades de systemd sí se copian al config temporal: si no, la captura enseña
    # «no está instalada» en las tres y documenta una falsa alarma. Solo se copian los archivos; no
    # se arranca nada ni se toca el systemd de verdad.
    reales = Path(os.path.expanduser("~/.config/systemd/user"))
    destino = Path(tmp) / "config" / "systemd" / "user"
    if reales.is_dir():
        destino.mkdir(parents=True, exist_ok=True)
        for u in reales.glob("pichay-*"):
            if u.is_file():
                shutil.copy2(u, destino / u.name)
    if args.esquema:
        os.environ["KDE_COLOR_SCHEME_PATH"] = str(Path(args.esquema).expanduser())

    from gui_comun.qt import QTimer

    from pichay_app.aplicacion import APP_ID, APP_NAME, APP_VERSION, DESCRIPCION, NOMBRE, ORG_NAME, construir
    from gui_comun.nucleo import Aplicacion
    from pichay_app.rutas import QML_DIR

    app = Aplicacion(APP_ID, NOMBRE, version=APP_VERSION, organizacion=ORG_NAME, nombre_ajustes=APP_NAME)
    piezas = construir(app)
    app.exponer("descripcionStudio", DESCRIPCION)
    app.cargar(QML_DIR / "Main.qml")
    if args.carpeta:
        piezas["mapa"].fijarCarpeta(args.carpeta)
    if args.vista in ("mapa", "extensiones"):
        for raiz in app.motor.rootObjects():
            raiz.setProperty("vista", args.vista)
        piezas["mapa"].analizar()
    else:
        piezas["panel"].actualizar()

    tareas = piezas["tareas"]

    def cuando_termine() -> None:
        if tareas.activa or tareas.cuantas:
            QTimer.singleShot(200, cuando_termine)
            return
        app.capturar(args.salida, espera_ms=args.espera)

    QTimer.singleShot(400, cuando_termine)
    codigo = app.app.exec()
    app.cerrar()
    print("CAPTURA", args.salida)
    return codigo


if __name__ == "__main__":
    sys.exit(main())
