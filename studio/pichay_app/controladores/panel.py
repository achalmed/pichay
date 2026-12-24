"""pichay_app/controladores/panel.py — lo que la ventana enseña y lo que puede pedir.

Python no construye interfaz: aquí solo hay propiedades, modelos y `@Slot`. El QML pinta y pide.
Lo largo (recorrer ~/.cache, /var/lib/snapd y preguntar a BleachBit) va por `gui_comun.tareas`, con
progreso y cancelación, para que la ventana no se congele.
"""

from __future__ import annotations

import shutil
import subprocess

from gui_comun.format import format_size
from gui_comun.modelos import ModeloLista
from gui_comun.qt import Property, QObject, Signal, Slot

from pichay_app.rutas import REPO
from pichay_app.services import motor

ROLES_ENTRADA = ("id", "que", "libera", "liberaBytes", "elementos", "actua", "motivo", "pideRoot")
ROLES_UNIDAD = ("nombre", "que", "calendario", "instalada", "habilitada", "ultima", "proxima",
                "saltadas", "motivoSalto", "ambito", "sana")


class Panel(QObject):
    """El estado del disco, las entradas y las unidades, listos para pintar."""

    cambiado = Signal()
    aviso = Signal(str, str)              # título, cuerpo: va a las notificaciones de KDE, no a una franja
    pista = Signal(str)                   # lo efímero («ruta copiada»): va a la barra de estado

    def __init__(self, tareas, consola, parent=None):
        super().__init__(parent)
        self._tareas = tareas
        self._consola = consola
        self._estado: motor.Estado | None = None
        self._error = ""
        self._cargando = False
        self._entradas = ModeloLista(ROLES_ENTRADA)
        self._unidades = ModeloLista(ROLES_UNIDAD)
        self._lanzar = _lanzar_suelto     # se sustituye en las pruebas: ninguna abre una terminal de verdad
        self._buscar = shutil.which

    # --- lo que QML lee ----------------------------------------------------
    @Property(QObject, constant=True)
    def entradas(self):
        return self._entradas

    @Property(QObject, constant=True)
    def unidades(self):
        return self._unidades

    @Property(bool, notify=cambiado)
    def cargando(self):
        return self._cargando

    @Property(str, notify=cambiado)
    def error(self):
        return self._error

    @Property(bool, notify=cambiado)
    def hayDatos(self):
        return self._estado is not None

    @Property(str, notify=cambiado)
    def libre(self):
        return format_size(self._estado.libre_bytes) if self._estado else "—"

    @Property(int, notify=cambiado)
    def usadoPct(self):
        return self._estado.usado_pct if self._estado else 0

    @Property(str, notify=cambiado)
    def total(self):
        return format_size(self._estado.total_bytes) if self._estado else "—"

    @Property(bool, notify=cambiado)
    def discoEnAviso(self):
        return bool(self._estado and self._estado.aviso)

    @Property(str, notify=cambiado)
    def resumenDisco(self):
        if not self._estado:
            return "sin datos todavía"
        e = self._estado
        if e.aviso:
            return f"bajo el umbral de {e.umbral_gb} GB: conviene retirar algo"
        return f"sobre el umbral de {e.umbral_gb} GB"

    @Property(str, notify=cambiado)
    def resumenUnidades(self):
        """Lo que nadie ve hoy: una unidad sin instalar y una que se saltó su corrida no dan fallo."""
        if not self._estado:
            return ""
        malas = self._estado.unidades_enfermas
        if not malas:
            return f"las {len(self._estado.unidades)} corren"
        sin_instalar = sum(1 for u in malas if not u.instalada)
        saltadas = sum(u.saltadas for u in malas if u.instalada)
        partes = []
        if sin_instalar:
            partes.append(f"{sin_instalar} sin instalar")
        if saltadas:
            partes.append(f"{saltadas} corrida(s) saltada(s)")
        return " · ".join(partes)

    @Property(bool, notify=cambiado)
    def hayUnidadesEnfermas(self):
        return bool(self._estado and self._estado.unidades_enfermas)

    # --- lo que QML pide ---------------------------------------------------
    @Slot()
    def actualizar(self) -> None:
        """Relee el estado. Larga de verdad: recorre el disco, así que va a una tarea."""
        if self._cargando:
            return
        self._cargando, self._error = True, ""
        self.cambiado.emit()
        self._tareas.funcion("Mirando el disco", motor.leer_estado, al_terminar=self._recibir)

    @Slot(bool)
    @Slot(bool, str)
    def limpiar(self, aplicar: bool = False, solo: str = "") -> None:
        """Simula por omisión. Con `aplicar`, retira de verdad: lo confirma el QML antes de llamar."""
        argumentos = motor.orden_limpiar(aplicar, solo)
        nombre = "Retirando" if aplicar else "Simulando la limpieza"
        self._tareas.proceso(nombre, ["bash", str(motor.PROGRAMA), *argumentos],
                             al_terminar=lambda *_: self.actualizar())

    @Slot(result=str)
    @Slot(str, result=str)
    def consecuencias(self, solo: str = "") -> str:
        """Lo que la confirmación enseña antes de retirar: qué entradas, cuánto cada una y lo que no se toca."""
        if not self._estado:
            return ""
        actuan = [x for x in self._estado.entradas if x.actua and (not solo or x.id == solo)]
        lineas = [f"• {x.id}: {format_size(x.libera_bytes)} en {x.elementos} elemento{'' if x.elementos == 1 else 's'}"
                  + (" (pide root: lo retira su tarea del sistema)" if x.pide_root else "") for x in actuan]
        if not lineas:
            return "Hoy no hay nada que retirar: ninguna entrada pasa de su umbral."
        total = sum(x.libera_bytes for x in actuan)
        return (f"Se van a retirar {format_size(total)}:\n\n" + "\n".join(lineas) +
                "\n\nLo protegido por la lista NUNCA no se toca. Lo retirado no vuelve: no pasa por la papelera.")

    @Slot(result=str)
    @Slot(str, result=str)
    def cuantoRetira(self, solo: str = "") -> str:
        if not self._estado:
            return ""
        return format_size(sum(x.libera_bytes for x in self._estado.entradas
                               if x.actua and (not solo or x.id == solo)))

    @Slot(result=bool)
    def abrirTerminal(self) -> bool:
        """Abre una terminal en la carpeta del programa, con `main.sh estado` ya corrido (solo lee).

        Hasta el 2026-12-24 esta orden se llamaba «Abrir en la terminal» y no abría nada."""
        konsole = self._buscar("konsole")
        if konsole:
            orden = [konsole, "--workdir", str(REPO), "-e", "bash", "-c", "./main.sh estado; exec bash"]
        else:
            otra = self._buscar("x-terminal-emulator")
            orden = [otra] if otra else []
        if orden and self._lanzar(orden, cwd=str(REPO)):
            return True
        self.pista.emit("No hay terminal que abrir. Lo mismo sin la ventana: main.sh estado · main.sh limpiar")
        return False

    # --- interno -----------------------------------------------------------
    def _recibir(self, valor=None, *_) -> None:
        self._cargando = False
        if isinstance(valor, motor.MotorError) or isinstance(valor, Exception):
            self._error = str(valor)
            self._estado = None
        elif isinstance(valor, motor.Estado):
            self._estado, self._error = valor, ""
            self._volcar()
            self._avisar_si_hace_falta()
        self.cambiado.emit()

    def _volcar(self) -> None:
        e = self._estado
        self._entradas.poner([
            dict(id=x.id, que=x.que, libera=format_size(x.libera_bytes) if x.actua else "—",
                 liberaBytes=x.libera_bytes, elementos=x.elementos, actua=x.actua,
                 motivo=x.motivo or "", pideRoot=x.pide_root)
            for x in e.entradas])
        self._unidades.poner([
            dict(nombre=u.nombre, que=u.que, calendario=u.calendario, instalada=u.instalada,
                 habilitada=u.habilitada, ultima=u.ultima or "nunca", proxima=u.proxima or "—",
                 saltadas=u.saltadas, motivoSalto=u.motivo_salto, ambito=u.ambito, sana=u.sana)
            for u in e.unidades])

    def _avisar_si_hace_falta(self) -> None:
        """Los avisos sin decisión van a las notificaciones de KDE, nunca a una franja dentro de la
        ventana (regla del ecosistema). Solo se avisa de lo que el usuario no puede ver de un vistazo."""
        malas = self._estado.unidades_enfermas
        if malas:
            self.aviso.emit("Pichay: una tarea no está corriendo", self.resumenUnidades)


def _lanzar_suelto(orden: list[str], cwd: str | None = None) -> bool:
    """Arranca un programa del escritorio sin esperarlo ni quedarse con su salida."""
    try:
        subprocess.Popen(orden, cwd=cwd, start_new_session=True, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except OSError:
        return False
