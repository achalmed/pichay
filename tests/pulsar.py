#!/usr/bin/python3
"""tests/pulsar.py — abre la ventana sin pantalla, con datos de muestra, y PULSA: cada orden visible, una vez.

La prueba de humo solo ve lo que falla al cargar. Lo que falla al pulsar (un `studio.espacio` que no existe, un
`mostrarEnGestor` que la base no tiene) no hace fallar nada: QML escribe un TypeError y sigue. Este guion pulsa
de verdad (`click()` del control, o la acción del registro) y deja en un JSON lo que pasó, para que
`tests/test_pulsar.py` lo compruebe. Nada sale de aquí: el motor es de pega, Dolphin y la terminal no se lanzan
(se anota la orden que se habría lanzado) y la carpeta de inicio es temporal.

    QT_QPA_PLATFORM=offscreen /usr/bin/python3 tests/pulsar.py CARPETA_TEMPORAL   →   JSON por la salida estándar
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "studio"))


def main(tmp: Path) -> int:
    os.environ.update(QT_QPA_PLATFORM="offscreen", GUI_COMUN_SIN_NOTIFICACIONES="1", HOME=str(tmp / "inicio"),
                      XDG_CONFIG_HOME=str(tmp / "config"), XDG_CACHE_HOME=str(tmp / "cache"),
                      XDG_DATA_HOME=str(tmp / "data"))
    import muestra
    from pichay_app.services import motor
    motor.PROGRAMA = muestra.motor_de_muestra(tmp / "motor")
    arbol = muestra.arbol_de_muestra(tmp / "inicio" / "Proyectos")

    from gui_comun.nucleo import Aplicacion
    from gui_comun.qt import QGuiApplication, QMetaObject, QObject, Qt

    from pichay_app.aplicacion import APP_ID, APP_NAME, APP_VERSION, DESCRIPCION, NOMBRE, ORG_NAME, construir
    from pichay_app.rutas import QML_DIR

    app = Aplicacion(APP_ID, NOMBRE, version=APP_VERSION, organizacion=ORG_NAME, nombre_ajustes=APP_NAME)
    piezas = construir(app)
    app.exponer("descripcionStudio", DESCRIPCION)

    lanzados: list[list[str]] = []
    abiertos: list[str] = []
    app.escritorio._lanzar = lambda argv: (lanzados.append(list(argv)), True)[1]
    app.escritorio._abrir_url = lambda url: (abiertos.append(url.toLocalFile()), True)[1]
    app.escritorio._buscar = lambda nombre: f"/usr/bin/{nombre}"
    if hasattr(piezas["panel"], "_lanzar"):
        piezas["panel"]._lanzar = lambda argv, **_: (lanzados.append(list(argv)), True)[1]
        piezas["panel"]._buscar = lambda nombre: f"/usr/bin/{nombre}" if nombre == "konsole" else None

    if not app.cargar(QML_DIR / "Main.qml") or app.ventana() is None:
        print(app.mensaje_de_fallo(), file=sys.stderr)
        return 1
    ventana = app.ventana()
    panel, mapa, acciones, tareas = piezas["panel"], piezas["mapa"], piezas["acciones"], piezas["tareas"]

    def esperar(ms: int = 150) -> None:
        """Deja correr la interfaz hasta que no quede tarea (y un poco más, para que QML asiente)."""
        fin = time.monotonic() + 20
        while time.monotonic() < fin:
            app.app.processEvents()
            if not tareas.activa and not tareas.cuantas:
                break
            time.sleep(0.01)
        hasta = time.monotonic() + ms / 1000
        while time.monotonic() < hasta:
            app.app.processEvents()
            time.sleep(0.005)

    def buscar(nombre: str) -> QObject | None:
        for raiz in [ventana, *app.motor.rootObjects()]:
            if raiz.objectName() == nombre:
                return raiz
            hallado = raiz.findChild(QObject, nombre)
            if hallado is not None:
                return hallado
        return None

    def pulsar(nombre: str) -> bool:
        """Pulsa un control por su `objectName`, como lo haría el ratón o la barra espaciadora."""
        control = buscar(nombre)
        if control is None:
            return False
        ok = QMetaObject.invokeMethod(control, "click", Qt.ConnectionType.DirectConnection)
        esperar()
        return bool(ok)

    def llamar(objeto: QObject | None, metodo: str, *args) -> bool:
        if objeto is None:
            return False
        from PySide6.QtCore import Q_ARG
        ok = QMetaObject.invokeMethod(objeto, metodo, Qt.ConnectionType.DirectConnection,
                                      *[Q_ARG("QVariant", a) for a in args])
        esperar()
        return bool(ok)

    r: dict = {}
    panel.actualizar()
    esperar()
    r["hayDatos"] = panel.hayDatos
    r["entradas"] = panel.entradas.rowCount()

    # --- 1. «Elegir la carpeta del mapa…» (Ctrl+O) -------------------------------------------------
    acciones.ejecutar("mapa.carpeta")
    esperar()
    dialogo = buscar("dialogoCarpeta")
    r["carpeta_dialogo_abierto"] = bool(dialogo is not None and dialogo.property("visible"))
    if dialogo is not None:
        from PySide6.QtCore import Q_ARG
        QMetaObject.invokeMethod(dialogo, "elegida", Qt.ConnectionType.DirectConnection, Q_ARG(str, str(arbol)))
        QMetaObject.invokeMethod(dialogo, "close", Qt.ConnectionType.DirectConnection)
        esperar()
    r["carpeta_fijada"] = mapa.carpeta == str(arbol)
    r["carpeta_vista"] = ventana.property("vista")

    # --- 2. el mapa: «Mostrar en Dolphin» y el menú de una ruta ----------------------------------
    mapa.fijarCarpeta(str(arbol))
    ventana.setProperty("vista", "mapa")
    mapa.analizar()
    esperar()
    r["analisis"] = mapa.hayAnalisis
    lanzados.clear()
    r["dolphin_pulsado"] = pulsar("botonDolphin")
    r["dolphin_lanzado"] = list(lanzados)

    menu = buscar("menuRuta")
    videos = str(arbol / "videos")
    r["menu_existe"] = menu is not None
    for clave, control in (("abrir", "menuRutaAbrir"), ("dolphin", "menuRutaDolphin"),
                           ("usar", "menuRutaUsar"), ("copiar", "menuRutaCopiar")):
        lanzados.clear(), abiertos.clear()
        QGuiApplication.clipboard().setText("")
        mapa.fijarCarpeta(str(arbol))
        esperar(30)
        if menu is not None:
            menu.setProperty("ruta", videos)
            menu.setProperty("carpeta", True)
        r[f"menu_{clave}_pulsado"] = pulsar(control)
        r[f"menu_{clave}"] = {"lanzados": list(lanzados), "abiertos": list(abiertos),
                              "portapapeles": QGuiApplication.clipboard().text(), "carpeta": mapa.carpeta}

    # --- 3. el resumen: simular, retirar (con su confirmación) y la terminal ---------------------
    ventana.setProperty("vista", "resumen")
    mapa.fijarCarpeta(str(arbol))
    antes = len(muestra.ordenes(motor.PROGRAMA))
    acciones.ejecutar("disco.simular")
    esperar()
    r["simular_ordenes"] = muestra.ordenes(motor.PROGRAMA)[antes:]

    # el diálogo de confirmación es de la base (no tiene objectName): se halla por su tipo
    confirmacion = next((o for o in ventana.findChildren(QObject)
                         if o.metaObject().className().startswith("DialogoConfirmacion")), None)
    acciones.ejecutar("disco.limpiar")
    esperar()
    r["retirar_pregunta"] = bool(confirmacion is not None and confirmacion.property("visible"))
    peticion = confirmacion.property("peticion") if confirmacion is not None else None
    peticion = peticion.toVariant() if hasattr(peticion, "toVariant") else (peticion or {})
    r["retirar_peticion"] = {k: peticion.get(k) for k in ("titulo", "consecuencias", "textoAceptar", "destructiva")}
    r["retirar_sin_confirmar"] = [o for o in muestra.ordenes(motor.PROGRAMA) if "--aplicar" in o]
    if confirmacion is not None:
        QMetaObject.invokeMethod(confirmacion, "reject", Qt.ConnectionType.DirectConnection)
        esperar()
    r["retirar_cancelado"] = [o for o in muestra.ordenes(motor.PROGRAMA) if "--aplicar" in o]
    acciones.ejecutar("disco.limpiar")
    esperar()
    if confirmacion is not None and confirmacion.property("visible"):
        QMetaObject.invokeMethod(confirmacion, "accept", Qt.ConnectionType.DirectConnection)
        esperar()
    r["retirar_aceptado"] = [o for o in muestra.ordenes(motor.PROGRAMA) if "--aplicar" in o]

    lanzados.clear()
    acciones.ejecutar("disco.terminal")
    esperar()
    r["terminal_lanzado"] = list(lanzados)

    # --- 4. lo que llegó con la modernización (si no está, queda en None y la prueba lo dice) ----
    r["extra"] = extra(app, piezas, ventana, buscar, pulsar, esperar, muestra, motor) if "extra" in globals() else None

    print("RESULTADO " + json.dumps(r, ensure_ascii=False), flush=True)
    print("FIN DE LAS PULSACIONES", file=sys.stderr, flush=True)      # lo que QML diga al desmontarse no cuenta
    app.cerrar()
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
