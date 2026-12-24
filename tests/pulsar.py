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

    def buscar(nombre: str, desde: QObject | None = None) -> QObject | None:
        """Un objeto por su `objectName`. Con `desde`, por el árbol visual (`childItems`): las filas de una lista
        y lo que llevan dentro no cuelgan del árbol de objetos, y `findChild` no las ve."""
        if desde is not None:
            # el recorrido lo hace QML: desde Python, envolver cada elemento visual tumba el proceso
            from PySide6.QtQml import QQmlExpression, qmlContext
            guion = ("(function f(o, n) { if (o.objectName === n) return o; "
                     "for (let i = 0; i < o.children.length; i++) { const r = f(o.children[i], n); if (r) return r } "
                     "return null })(this, '%s')" % nombre)
            hallado = QQmlExpression(qmlContext(desde), desde, guion).evaluate()
            hallado = hallado[0] if isinstance(hallado, tuple) else hallado
            return hallado if isinstance(hallado, QObject) else None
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

    # --- 4. lo que llegó con la modernización ---------------------------------------------------
    def ordenes_nuevas(desde: int) -> list[str]:
        return [o for o in muestra.ordenes(motor.PROGRAMA)[desde:] if o != "datos"]

    def en_los_menus(elementos) -> set[str]:
        nombres: set[str] = set()
        for e in elementos:
            if e.get("tipo") == "menu":
                nombres |= en_los_menus(e["elementos"])
            elif e.get("tipo") == "accion":
                nombres.add(e["nombre"])
        return nombres

    r["acciones"] = acciones.nombres()
    r["acciones_en_menus"] = sorted(en_los_menus(acciones._menus))
    r["atajos_repetidos"] = acciones.conflictos()
    r["activas"] = panel.entradas.rowCount()
    r["inactivas"] = panel.inactivas.rowCount()
    r["indicadores"] = [dict(i) for i in panel.indicadores]
    r["unidades"] = [dict(u) for u in panel.unidades.todas()]
    r["orden_entradas"] = [f["id"] for f in panel.entradas.todas()]
    r["barra_estado"] = panel.resumenBarra

    # elegir una entrada y simularla sola: el botón vive dentro de su fila
    ventana.setProperty("vista", "resumen")
    panel.elegir("navegador")
    esperar()
    lista = buscar("listaEntradas")
    fila = buscar("entrada-navegador", lista)
    boton = buscar("botonSimularElegida", fila) if fila is not None else None
    r["elegida"] = panel.elegida
    r["elegida_botones_visibles"] = bool(boton is not None and boton.property("visible"))
    otra = buscar("entrada-snaps", lista)
    otro = buscar("botonSimularElegida", otra) if otra is not None else None
    r["no_elegida_botones_visibles"] = bool(otro is not None and otro.property("visible"))
    antes = len(muestra.ordenes(motor.PROGRAMA))
    if boton is not None:
        QMetaObject.invokeMethod(boton, "click", Qt.ConnectionType.DirectConnection)
        esperar()
    r["simular_elegida"] = ordenes_nuevas(antes)
    r["salida_tras_simular"] = bool(ventana.property("salidaAbierta"))

    # retirarla sola: pregunta, dice solo lo suyo y, aceptada, corre con --solo
    antes = len(muestra.ordenes(motor.PROGRAMA))
    fila = buscar("entrada-navegador", buscar("listaEntradas"))      # el modelo se rehízo: la fila es otra
    boton = buscar("botonRetirarElegida", fila) if fila is not None else None
    if boton is not None:
        QMetaObject.invokeMethod(boton, "click", Qt.ConnectionType.DirectConnection)
        esperar()
    r["retirar_elegida_pregunta"] = bool(confirmacion is not None and confirmacion.property("visible"))
    peticion = confirmacion.property("peticion") if confirmacion is not None else None
    peticion = peticion.toVariant() if hasattr(peticion, "toVariant") else (peticion or {})
    r["retirar_elegida_consecuencias"] = peticion.get("consecuencias", "")
    r["retirar_elegida_sin_confirmar"] = ordenes_nuevas(antes)
    if confirmacion is not None and confirmacion.property("visible"):
        QMetaObject.invokeMethod(confirmacion, "accept", Qt.ConnectionType.DirectConnection)
        esperar()
    r["retirar_elegida"] = ordenes_nuevas(antes)

    # lo que no actúa: plegado hasta que se pide
    lista = buscar("listaEntradas")
    r["inactivas_plegadas"] = buscar("inactiva-vm-bundles", lista) is None
    plegar = buscar("botonInactivas", lista)
    r["inactivas_pulsado"] = plegar is not None
    if plegar is not None:
        QMetaObject.invokeMethod(plegar, "toggle", Qt.ConnectionType.DirectConnection)
        QMetaObject.invokeMethod(plegar, "toggled", Qt.ConnectionType.DirectConnection)
        esperar(60)
    r["inactivas_desplegadas"] = buscar("inactiva-vm-bundles", lista) is not None

    # las vistas por sus acciones (Ctrl+1…3) y el panel de salida (F4)
    r["vistas"] = []
    for nombre in ("mapa", "extensiones", "resumen"):
        acciones.ejecutar(f"ver.{nombre}")
        esperar(30)
        r["vistas"].append(ventana.property("vista"))
    ventana.setProperty("salidaAbierta", False)
    acciones.ejecutar("ver.salida")
    esperar(30)
    salida = buscar("panelSalida")
    r["salida_abierta"] = bool(salida is not None and salida.property("visible"))
    acciones.ejecutar("ver.salida")
    esperar(30)
    r["salida_cerrada"] = not bool(salida is not None and salida.property("visible"))

    # el mapa por sus acciones: entrar en una carpeta, mostrarla en Dolphin y subir
    acciones.ejecutar("ver.mapa")
    mapa.fijarCarpeta(str(arbol))
    mapa.analizar()
    esperar()
    r["subir_en_la_raiz"] = acciones["mapa.subir"].habilitada
    mapa.irA(videos)
    esperar(30)
    lanzados.clear()
    acciones.ejecutar("mapa.dolphin")
    esperar(30)
    r["accion_dolphin"] = list(lanzados)
    r["subir_dentro"] = acciones["mapa.subir"].habilitada
    acciones.ejecutar("mapa.subir")
    esperar(30)
    r["subir_vuelve"] = mapa.nodoActual.get("ruta") == str(arbol)

    # «Configurar Pichay…» abre config.sh
    abiertos.clear()
    acciones.ejecutar("app.ajustes")
    esperar(30)
    r["ajustes_abre"] = list(abiertos)

    # el recorrido con el tabulador, vista por vista: qué se alcanza sin ratón y cómo se llama cada parada
    def paradas() -> list[dict]:
        from PySide6.QtQml import QQmlExpression, qmlContext
        origen = buscar("selectorVista")
        guion = ("(function (o) { const out = []; const vistos = new Set(); "
                 "for (let i = 0; i < 300; i++) { o = o.nextItemInFocusChain(true); if (!o || vistos.has(o)) break; "
                 "vistos.add(o); out.push({ tipo: String(o).split('(')[0].split('_QML')[0], objeto: o.objectName || '', "
                 "texto: o.text === undefined ? '' : String(o.text), nombre: o.Accessible ? String(o.Accessible.name || '') : '' }) } "
                 "return JSON.stringify(out) })(this)")
        expresion = QQmlExpression(qmlContext(origen), origen, guion)
        valor = expresion.evaluate()
        valor = valor[0] if isinstance(valor, tuple) else valor
        if expresion.hasError():
            return [{"error": expresion.error().toString()}]
        return json.loads(valor) if isinstance(valor, str) else [{"error": repr(valor)}]

    r["paradas"] = {}
    for nombre in ("resumen", "mapa", "extensiones"):
        acciones.ejecutar(f"ver.{nombre}")
        esperar(60)
        r["paradas"][nombre] = paradas()

    # si el motor falla, la ventana lo dice con causa y deja de esperar
    (motor.PROGRAMA).write_text("#!/usr/bin/env bash\necho 'no se pudo leer el disco' >&2\nexit 3\n")
    acciones.ejecutar("ver.resumen")
    panel.actualizar()
    esperar()
    r["fallo_cargando"] = panel.cargando
    r["fallo_error"] = dict(panel.errorPresentable)
    tarjeta = buscar("tarjetaError")
    r["fallo_tarjeta_visible"] = bool(tarjeta is not None and tarjeta.property("visible"))

    print("RESULTADO " + json.dumps(r, ensure_ascii=False), flush=True)
    print("FIN DE LAS PULSACIONES", file=sys.stderr, flush=True)      # lo que QML diga al desmontarse no cuenta
    app.cerrar()
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
