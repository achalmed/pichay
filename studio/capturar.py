#!/usr/bin/python3
"""studio/capturar.py — una captura de Pichay Studio para la documentación, sin tocar el escritorio ni las
preferencias del autor y, por omisión, sin leer su disco: datos de muestra (`muestra.py`).

    /usr/bin/python3 studio/capturar.py docs/figuras/pichay.png
    /usr/bin/python3 studio/capturar.py salida.png --vista mapa --esquema ~/Documents/lliphi/generado/esquema/LliphiOscuro.colors
    /usr/bin/python3 studio/capturar.py salida.png --tamano 1024x640
    /usr/bin/python3 studio/capturar.py salida.png --real          # el disco y los timers de verdad (solo lee)

El entorno es el común de la familia (`gui_comun.galeria.captura.entorno_de_captura`): configuración, caché y datos
en una carpeta temporal, pero con los iconos y los esquemas del usuario a la vista. Hasta el 2026-12-24 este guion
mandaba `XDG_DATA_HOME` a un temporal sin más, y por eso todos los iconos salían en blanco y la captura «oscura»
salía clara.
"""

import argparse
import os
import shutil
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

VISTAS = ("resumen", "mapa", "extensiones")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("salida")
    ap.add_argument("--esquema", default="", help="archivo .colors del esquema de color")
    ap.add_argument("--espera", type=int, default=1500, help="ms antes de disparar, ya con los datos puestos")
    ap.add_argument("--vista", default="resumen", choices=VISTAS, help="qué pantalla")
    ap.add_argument("--carpeta", default="", help="la carpeta que mide el mapa (por omisión, el árbol de muestra)")
    ap.add_argument("--tamano", default="", help="ANCHOxALTO de la ventana, p. ej. 1024x640")
    ap.add_argument("--elegir", default="", help="el id de la entrada que se deja elegida en el resumen")
    ap.add_argument("--salida-abierta", action="store_true", help="con el panel de salida abierto, tras simular")
    ap.add_argument("--real", action="store_true", help="lee el disco y los timers de verdad en vez de la muestra")
    args = ap.parse_args()

    import pichay_app  # noqa: F401  (localiza gui_comun)
    from gui_comun.galeria.captura import entorno_de_captura

    tmp = Path(tempfile.mkdtemp(prefix="pichay-captura-"))
    # los gráficos de QuickCharts (la vista de extensiones) solo se dibujan sin pantalla con el renderizador rhi
    os.environ.update(entorno_de_captura(tmp, args.esquema or None, graficos=args.vista == "extensiones"))
    os.environ["GUI_COMUN_SIN_NOTIFICACIONES"] = "1"
    if args.real:
        # las unidades de systemd de usuario se copian al config temporal: si no, la captura enseñaría «sin
        # instalar» en todas y documentaría una falsa alarma. Solo se copian archivos; no se arranca nada.
        reales = Path.home() / ".config" / "systemd" / "user"
        destino = tmp / "config" / "systemd" / "user"
        if reales.is_dir():
            destino.mkdir(parents=True, exist_ok=True)
            for u in reales.glob("pichay-*"):
                if u.is_file():
                    shutil.copy2(u, destino / u.name)
        carpeta = args.carpeta
    else:
        import muestra
        from pichay_app.services import motor
        motor.PROGRAMA = muestra.motor_de_muestra(tmp / "motor")
        # la carpeta de inicio pasa a ser la temporal: el mapa abre en «~/Proyectos» y ninguna ruta real sale en la imagen
        os.environ["HOME"] = str(tmp / "inicio")
        carpeta = args.carpeta or str(muestra.arbol_de_muestra(tmp / "inicio" / "Proyectos"))

    from gui_comun.nucleo import Aplicacion
    from gui_comun.qt import QTimer

    from pichay_app.aplicacion import APP_ID, APP_NAME, APP_VERSION, DESCRIPCION, NOMBRE, ORG_NAME, construir
    from pichay_app.rutas import QML_DIR

    app = Aplicacion(APP_ID, NOMBRE, version=APP_VERSION, organizacion=ORG_NAME, nombre_ajustes=APP_NAME)
    piezas = construir(app)
    app.exponer("descripcionStudio", DESCRIPCION)
    app.cargar(QML_DIR / "Main.qml")
    ventana = app.ventana()
    if ventana is None:
        print(app.mensaje_de_fallo(), file=sys.stderr)
        return 1
    if args.tamano:
        ancho, alto = (int(n) for n in args.tamano.lower().split("x"))
        ventana.setWidth(ancho)
        ventana.setHeight(alto)
    ventana.setProperty("vista", args.vista)
    # sin pantalla el puntero está en la esquina, sobre el primer menú, que saldría resaltado: se lleva al centro
    from gui_comun.qt import QPoint
    from PySide6.QtGui import QCursor
    QCursor.setPos(ventana.mapToGlobal(QPoint(ventana.width() // 2, ventana.height() - 4)))
    if carpeta:
        piezas["mapa"].fijarCarpeta(carpeta)
    piezas["panel"].actualizar()
    if args.vista != "resumen":
        piezas["mapa"].analizar()

    tareas = piezas["tareas"]
    pasos = []
    if args.elegir:
        pasos.append(lambda: piezas["panel"].elegir(args.elegir))
    if args.salida_abierta:
        pasos.append(lambda: piezas["acciones"].ejecutar("disco.simular"))

    def cuando_termine() -> None:
        if tareas.activa or tareas.cuantas:
            QTimer.singleShot(200, cuando_termine)
            return
        if pasos:
            pasos.pop(0)()
            QTimer.singleShot(300, cuando_termine)
            return
        app.capturar(args.salida, espera_ms=args.espera)

    QTimer.singleShot(400, cuando_termine)
    codigo = app.app.exec()
    app.cerrar()
    shutil.rmtree(tmp, ignore_errors=True)
    print("CAPTURA", args.salida)
    return codigo


if __name__ == "__main__":
    sys.exit(main())
