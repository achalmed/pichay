"""pichay_app/aplicacion.py — arma Pichay Studio: la aplicación (gui_comun.nucleo), los controladores, las
acciones (menú, paleta, atajos) y carga `qml/Main.qml`.

La ventana es un tablero de vigilancia: se abre en el resumen, que contesta de un vistazo «¿cuánto queda, qué
sobra y corren las tareas?». Toda operación existe una sola vez, aquí, en `Acciones`, con su estado, y todas
están en la barra de menú (que es además quien registra los atajos: hasta el 2026-12-24 la ventana no definía
menús y ningún atajo respondía). F5 actualiza lo que se mira, Ctrl+E ensaya la limpieza y Ctrl+Intro retira,
tras confirmar. Python no construye interfaz.
"""

from __future__ import annotations

from pathlib import Path

from gui_comun.acciones import Acciones, StandardKey
from gui_comun.consola import Consola
from gui_comun.nucleo import Aplicacion
from gui_comun.notificaciones import Notificador
from gui_comun.qt import Property, QObject, Signal, Slot
from gui_comun.tareas import Tareas

from pichay_app.controladores.mapa import Mapa
from pichay_app.controladores.panel import Panel
from pichay_app.rutas import QML_DIR, RECURSOS_DIR

APP_ID = "pichay"
NOMBRE = "Pichay"
APP_VERSION = "1.0.0"
ORG_NAME = "EdisonAchalma"
APP_NAME = "Pichay"
DESCRIPCION = ("El espacio en disco: cuánto queda, el mapa de qué lo ocupa, qué se puede retirar (las cachés de las "
               "herramientas, los paquetes por versión, los runtimes de flatpak sin usar, la papelera y las "
               "revisiones viejas de los snaps), y —lo que no se ve en ningún otro sitio— si las tres tareas "
               "están de verdad instaladas y cuántas corridas se saltaron sin dar ningún fallo. "
               "El programa de terminal sigue funcionando por su cuenta.")
ACENTO = "naranja"                        # el icono del lanzador: la única marca de la ventana


def datos_lanzador() -> dict:
    marca = RECURSOS_DIR / "marca.svg"
    return dict(app_id=APP_ID, nombre=NOMBRE, comentario="Qué llena el disco y qué se puede retirar",
                orden=["/usr/bin/python3", str(Path(__file__).resolve().parents[1] / "main.py")],
                logo_svg=marca.read_text(encoding="utf-8") if marca.is_file() else "",
                acento=ACENTO, categorias="Utility;FileTools;", palabras="disco;espacio;cachés;limpiar;snaps;")


VISTAS = ("resumen", "mapa", "extensiones")


class Interfaz(QObject):
    """Lo que Python pide a QML (abrir un diálogo, confirmar, cambiar de vista) y la vista que QML enseña."""

    pedir = Signal(str, "QVariantMap")
    vistaCambiada = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._vista = VISTAS[0]

    @Slot(str)
    def abrir(self, nombre: str) -> None:
        self.pedir.emit(nombre, {})

    @Property(str, notify=vistaCambiada)
    def vista(self) -> str:
        return self._vista

    @Slot(str)
    def fijarVista(self, nombre: str) -> None:
        """QML dice qué vista enseña: de ella depende qué hace «Actualizar» y qué órdenes proceden."""
        if nombre in VISTAS and nombre != self._vista:
            self._vista = nombre
            self.vistaCambiada.emit()


def construir(app: Aplicacion) -> dict:
    """Crea los controladores y las acciones, y los expone al QML. Devuelve lo creado (para las pruebas)."""
    consola = Consola()
    tareas = Tareas(consola)
    interfaz = Interfaz()
    notificador = Notificador(APP_ID, NOMBRE)
    panel = Panel(tareas, consola)
    mapa = Mapa(consola, tareas)
    # los avisos sin decisión van a las notificaciones de KDE, nunca a una franja dentro de la ventana
    panel.aviso.connect(lambda titulo, cuerpo: notificador.notificar(f"{titulo}\n{cuerpo}", "warn"))
    # lo efímero y el estado final de una orden («ruta copiada», «se retirarían 2,1 GB») van a la barra de estado
    panel.pista.connect(lambda texto: interfaz.pedir.emit("pista", {"texto": texto}))
    mapa.aviso.connect(lambda texto, _tipo: interfaz.pedir.emit("pista", {"texto": texto}))
    panel.salidaPedida.connect(lambda: interfaz.pedir.emit("salida", {}))

    def pedir(que: str, **datos):
        return lambda *_: interfaz.pedir.emit(que, datos)

    def actualizar(*_) -> None:
        """F5 actualiza lo que se mira: el disco en el resumen, la carpeta en el mapa y en las extensiones."""
        if interfaz.vista == "resumen":
            panel.actualizar()
        else:
            mapa.actualizar()

    acciones = Acciones()
    acciones.estandar(NOMBRE, paneles=False, atajos={"ventana.pantalla_completa": "F11"})

    acciones.registrar("disco.actualizar", "&Actualizar", "view-refresh", StandardKey.Refresh, "Disco",
                       al_disparar=actualizar,
                       descripcion="En el resumen relee el disco, las entradas y las tareas; en el mapa, la carpeta")
    acciones.registrar("disco.simular", "&Simular la limpieza", "view-preview", "Ctrl+E", "Disco",
                       al_disparar=lambda *_: panel.limpiar(False),
                       descripcion="Ensaya: dice qué retiraría y cuánto liberaría, sin tocar nada")
    # retirar es una eliminación: la base no la ejecuta al dispararla, pide antes la confirmación con estas
    # consecuencias (qué entradas y cuánto cada una), venga del menú, de un botón, de la paleta o de un atajo
    acciones.registrar("disco.limpiar", "&Retirar lo que sobra…", "edit-delete", "Ctrl+Return", "Disco",
                       al_disparar=lambda *_: panel.limpiar(True),
                       descripcion="Retira de verdad todo lo que hoy actúa; pregunta antes",
                       operacion="eliminacion", consecuencias=lambda: panel.consecuencias(""))
    acciones.registrar("disco.simular_elegida", "Simular solo la entrada &elegida", "view-preview", None, "Disco",
                       al_disparar=lambda *_: panel.elegida and panel.limpiar(False, panel.elegida),
                       descripcion="Ensaya la limpieza de la entrada elegida en la lista (Intro sobre ella)")
    acciones.registrar("disco.limpiar_elegida", "Retirar solo la entrada e&legida…", "edit-delete", None, "Disco",
                       al_disparar=lambda *_: panel.elegida and panel.limpiar(True, panel.elegida),
                       descripcion="Retira solo la entrada elegida en la lista (Supr sobre ella); pregunta antes",
                       operacion="eliminacion", consecuencias=lambda: panel.consecuencias(panel.elegida))
    acciones.registrar("disco.terminal", "Abrir una &terminal aquí", "utilities-terminal", "Shift+F4", "Disco",
                       al_disparar=lambda *_: panel.abrirTerminal(),
                       descripcion="Una terminal en la carpeta del programa, con «main.sh estado» ya corrido")

    acciones.registrar("mapa.analizar", "&Analizar la carpeta", "office-chart-pie", "Ctrl+M", "Mapa",
                       al_disparar=lambda *_: mapa.analizar(),
                       descripcion="Recorre la carpeta entera y dibuja qué ocupa cada cosa")
    acciones.registrar("mapa.carpeta", "Elegir la &carpeta del mapa…", "folder-open", StandardKey.Open, "Mapa",
                       al_disparar=pedir("carpeta"),
                       descripcion="Qué carpeta se mide en el mapa del espacio")
    acciones.registrar("mapa.subir", "&Subir a la carpeta que la contiene", "go-up", "Alt+Up", "Mapa",
                       al_disparar=lambda *_: mapa.subir(),
                       descripcion="En el mapa, sale de la carpeta que se mira (lo mismo que pulsar el centro de los anillos)")
    acciones.registrar("mapa.dolphin", "Mostrar en &Dolphin", "system-file-manager", "Ctrl+D", "Mapa",
                       al_disparar=pedir("dolphin"),
                       descripcion="Abre Dolphin con lo elegido en el mapa (o la carpeta que se mira) señalado")

    for i, (nombre, texto, icono) in enumerate((("resumen", "&Resumen", "dialog-information"),
                                                ("mapa", "&Mapa del espacio", "office-chart-pie"),
                                                ("extensiones", "&Extensiones", "office-chart-bar")), start=1):
        acciones.registrar(f"ver.{nombre}", texto, icono, f"Ctrl+{i}", "Ver", al_disparar=pedir("vista", nombre=nombre),
                           descripcion=f"Enseña la vista «{texto.replace('&', '')}»")
    acciones.registrar("ver.salida", "Panel de &salida", "utilities-terminal", "F4", "Ver", marcable=True,
                       descripcion="Lo que escribió la última simulación o limpieza, y el registro de la sesión")

    # todas las acciones están en el menú (R9): quien no recuerda un atajo lo encuentra ahí, y lo que no procede
    # se ve desactivado en vez de desaparecer
    acciones.definir_menus([
        ("&Archivo", ["mapa.carpeta", "disco.terminal", "|", "app.salir"]),
        ("&Disco", ["disco.actualizar", "|", "disco.simular", "disco.simular_elegida", "|",
                    "disco.limpiar", "disco.limpiar_elegida"]),
        ("&Mapa", ["mapa.analizar", "mapa.subir", "|", "mapa.dolphin"]),
        ("&Ver", ["ver.resumen", "ver.mapa", "ver.extensiones", "|", "ver.salida", "ventana.pantalla_completa"]),
        ("&Herramientas", ["ventana.paleta"]),
        ("&Preferencias", ["app.ajustes"]),
        ("A&yuda", ["app.acerca"]),
    ])

    def estado() -> None:
        libre = not tareas.activa
        en_mapa = interfaz.vista != "resumen"
        hay_que_retirar = panel.hayDatos and panel.entradas.rowCount() > 0
        acciones.habilitar("disco.actualizar", libre)
        acciones.habilitar("disco.simular", libre and hay_que_retirar)
        acciones.habilitar("disco.limpiar", libre and hay_que_retirar)
        acciones.habilitar("disco.simular_elegida", libre and bool(panel.elegida))
        acciones.habilitar("disco.limpiar_elegida", libre and bool(panel.elegida))
        acciones.habilitar("mapa.analizar", libre)
        acciones.habilitar("mapa.subir", en_mapa and mapa.hayAnalisis and not mapa.nodoActual.get("esRaiz", True))
        acciones.habilitar("mapa.dolphin", en_mapa and mapa.hayAnalisis)
    for senal in (tareas.cambiada, panel.cambiado, panel.elegidaCambiada, interfaz.vistaCambiada,
                  mapa.analisisCambiado, mapa.actualCambiado):
        senal.connect(estado)
    estado()

    piezas = dict(consola=consola, tareas=tareas, interfaz=interfaz, panel=panel, mapa=mapa,
                  acciones=acciones, notificador=notificador)
    for nombre, objeto in piezas.items():
        app.exponer(nombre, objeto)
    app._piezas = piezas                 # que vivan lo que la aplicación
    return piezas


def main(argv: list[str]) -> int:
    from gui_comun import lanzador
    atendido = lanzador.desde_main(argv, **datos_lanzador())         # --instalar-lanzador / --quitar-lanzador
    if atendido is not None:
        return atendido
    humo = "--smoke" in argv
    app = Aplicacion(APP_ID, NOMBRE, version=APP_VERSION, organizacion=ORG_NAME, nombre_ajustes=APP_NAME)
    piezas = construir(app)
    app.exponer("descripcionStudio", DESCRIPCION)
    if not humo:
        # la ventana abre ya mirando el disco; en la prueba de humo no, porque sale enseguida y dejaría
        # el hilo de la lectura vivo detrás (QThread: Destroyed while thread is still running → aborta)
        piezas["panel"].actualizar()
    return app.ejecutar(QML_DIR / "Main.qml", humo=humo)
