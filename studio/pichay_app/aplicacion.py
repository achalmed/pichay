"""pichay_app/aplicacion.py — arma Pichay Studio: la aplicación (gui_comun.nucleo), el controlador, las
acciones (menú, paleta, atajos) y carga `qml/Main.qml`.

Una sola pantalla, a propósito: la ventana existe para responder de un golpe «¿me queda disco y están
corriendo las tareas?», que hoy solo se sabe leyendo registros. Toda operación existe una sola vez, aquí,
en `Acciones`, con su estado. F5 mira el disco (solo lee) y Ctrl+Intro retira, tras confirmar.
Python no construye interfaz.
"""

from __future__ import annotations

from pathlib import Path

from gui_comun.acciones import Acciones, StandardKey
from gui_comun.consola import Consola
from gui_comun.nucleo import Aplicacion
from gui_comun.notificaciones import Notificador
from gui_comun.qt import QObject, Signal, Slot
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


class Interfaz(QObject):
    """Lo que Python pide a QML (abrir un diálogo, confirmar). Nada más."""

    pedir = Signal(str, "QVariantMap")

    @Slot(str)
    def abrir(self, nombre: str) -> None:
        self.pedir.emit(nombre, {})


def construir(app: Aplicacion) -> dict:
    """Crea el controlador y las acciones, y los expone al QML. Devuelve lo creado (para las pruebas)."""
    consola = Consola()
    tareas = Tareas(consola)
    interfaz = Interfaz()
    notificador = Notificador(APP_ID, NOMBRE)
    panel = Panel(tareas, consola)
    mapa = Mapa(consola, tareas)
    # los avisos sin decisión van a las notificaciones de KDE, nunca a una franja dentro de la ventana
    panel.aviso.connect(lambda titulo, cuerpo: notificador.notificar(f"{titulo}\n{cuerpo}", "warn"))
    # lo efímero (una ruta copiada, un análisis que no pudo empezar) va a la barra de estado
    panel.pista.connect(lambda texto: interfaz.pedir.emit("pista", {"texto": texto}))
    mapa.aviso.connect(lambda texto, _tipo: interfaz.pedir.emit("pista", {"texto": texto}))

    acciones = Acciones()
    acciones.estandar(NOMBRE, paneles=False, atajos={"ventana.pantalla_completa": "F11"})

    acciones.registrar("disco.actualizar", "&Mirar el disco", "view-refresh", "F5", "Disco",
                       al_disparar=lambda *_: panel.actualizar(),
                       descripcion="Relee cuánto queda libre, qué liberaría cada entrada y qué hacen las tareas")
    acciones.registrar("disco.simular", "&Simular la limpieza", "system-run", "Ctrl+S", "Disco",
                       al_disparar=lambda *_: panel.limpiar(False),
                       descripcion="Dice qué retiraría y cuánto liberaría, sin tocar nada")
    acciones.registrar("disco.limpiar", "&Retirar lo que sobra…", "edit-delete", "Ctrl+Return", "Disco",
                       al_disparar=lambda *_: interfaz.pedir.emit("confirmar_limpieza", {}),
                       descripcion="Retira de verdad; pregunta antes", operacion="escritura")
    acciones.registrar("mapa.analizar", "&Analizar la carpeta", "office-chart-pie", "Ctrl+M", "Mapa",
                       al_disparar=lambda *_: mapa.analizar(),
                       descripcion="Recorre la carpeta y dibuja qué ocupa cada cosa")
    acciones.registrar("mapa.carpeta", "Elegir la &carpeta del mapa…", "folder-open", StandardKey.Open, "Mapa",
                       al_disparar=lambda *_: interfaz.pedir.emit("carpeta", {}),
                       descripcion="Qué carpeta se mide en el mapa del espacio")
    acciones.registrar("disco.terminal", "Abrir una &terminal aquí", "utilities-terminal", "Shift+F4", "Disco",
                       al_disparar=lambda *_: panel.abrirTerminal(),
                       descripcion="Una terminal en la carpeta del programa, con «main.sh estado» ya corrido")

    def estado() -> None:
        acciones.habilitar("disco.actualizar", not tareas.activa)
        acciones.habilitar("disco.simular", not tareas.activa and panel.hayDatos)
        acciones.habilitar("disco.limpiar", not tareas.activa and panel.hayDatos)
        acciones.habilitar("mapa.analizar", not tareas.activa)
    tareas.cambiada.connect(estado)
    panel.cambiado.connect(estado)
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
