"""pichay_app/controladores/panel.py — lo que la ventana enseña y lo que puede pedir.

Python no construye interfaz: aquí solo hay propiedades, modelos y `@Slot`. El QML pinta y pide.
Lo largo (recorrer ~/.cache, /var/lib/snapd y preguntar a BleachBit) va por `gui_comun.tareas`, con
progreso y cancelación, para que la ventana no se congele.

Tampoco calcula qué se borra: eso lo decide el motor (`main.sh datos`). Lo de aquí es **redacción**: partir
las entradas en las que hoy actúan y las que no, decir el estado de cada tarea con una palabra y un nivel,
escribir las fechas como se leen y armar las tres cifras de la cabecera.
"""

from __future__ import annotations

import shutil
import subprocess
from datetime import datetime

from gui_comun.modelos import ModeloLista
from gui_comun.qt import Property, QObject, Signal, Slot

from pichay_app.formato import fecha, plural, tamano
from pichay_app.rutas import CONFIG, REPO
from pichay_app.services import motor

GIB = 2**30
ROLES_ENTRADA = ("id", "que", "libera", "liberaBytes", "elementos", "actua", "motivo", "pideRoot", "fraccion")
ROLES_UNIDAD = ("nombre", "que", "calendario", "instalada", "habilitada", "ultima", "proxima",
                "saltadas", "motivoSalto", "ambito", "sana", "estado", "nivel", "icono", "detalle")


def estado_de_unidad(u: motor.Unidad) -> tuple[str, str, str, str]:
    """(estado, nivel, icono, detalle) de una unidad: lo que systemd no dice con un fallo, dicho con palabras.

    Una unidad sin instalar y una que se saltó su corrida salen `Result=success`; por eso el estado va en texto
    y con icono, no solo en color."""
    if not u.instalada:
        return ("sin instalar", "negativo", "dialog-error-symbolic",
                f"no está instalada: «main.sh instalar --aplicar» la pone · {u.que}")
    if u.saltadas:
        motivo = f": {u.motivo_salto}" if u.motivo_salto else ""
        return (f"saltó {u.saltadas}", "neutro", "dialog-warning-symbolic",
                f"se saltó {plural(u.saltadas, 'corrida', 'corridas')}{motivo}")
    return ("corre", "positivo", "checkmark-symbolic", u.que)


class Panel(QObject):
    """El estado del disco, las entradas y las unidades, listos para pintar."""

    cambiado = Signal()
    elegidaCambiada = Signal()
    aviso = Signal(str, str)              # título, cuerpo: va a las notificaciones de KDE, no a una franja
    pista = Signal(str)                   # lo efímero y el estado final de una orden: va a la barra de estado
    salidaPedida = Signal()               # una simulación terminó: lo que dice está en el panel de salida

    def __init__(self, tareas, consola, parent=None):
        super().__init__(parent)
        self._tareas = tareas
        self._consola = consola
        self._estado: motor.Estado | None = None
        self._error = ""
        self._cargando = False
        self._leido: datetime | None = None
        self._elegida = ""
        self._ultima_orden: tuple[bool, str, int] | None = None      # (aplicar, solo, libre antes)
        self._tras_leer = None                # lo que se dice cuando llegue la lectura que sigue a una orden
        self._entradas = ModeloLista(ROLES_ENTRADA)          # las que hoy actúan, de mayor a menor
        self._inactivas = ModeloLista(ROLES_ENTRADA)         # las que no, con su motivo
        self._unidades = ModeloLista(ROLES_UNIDAD)
        self._lanzar = _lanzar_suelto     # se sustituye en las pruebas: ninguna abre una terminal de verdad
        self._buscar = shutil.which

    # --- lo que QML lee ----------------------------------------------------
    @Property(QObject, constant=True)
    def entradas(self):
        return self._entradas

    @Property(QObject, constant=True)
    def inactivas(self):
        return self._inactivas

    @Property(QObject, constant=True)
    def unidades(self):
        return self._unidades

    @Property(bool, notify=cambiado)
    def cargando(self):
        return self._cargando

    @Property(str, notify=cambiado)
    def error(self):
        return self._error

    @Property("QVariantMap", notify=cambiado)
    def errorPresentable(self) -> dict:
        """El fallo del motor con su causa, su recurso y qué hacer (la `TarjetaError` de la base)."""
        if not self._error:
            return {}
        return {"descripcion": "No se pudo leer el estado del disco",
                "causa": "El programa de terminal no dio los datos, o los dio en una forma que esta ventana no entiende.",
                "recurso": str(motor.PROGRAMA),
                "accion": "Compruebe en una terminal que «main.sh datos» responde y vuelva a mirar el disco (F5).",
                "detalle": self._error}

    @Property(bool, notify=cambiado)
    def hayDatos(self):
        return self._estado is not None

    @Property(str, notify=cambiado)
    def libre(self):
        return tamano(self._estado.libre_bytes) if self._estado else "—"

    @Property(int, notify=cambiado)
    def usadoPct(self):
        return self._estado.usado_pct if self._estado else 0

    @Property(float, notify=cambiado)
    def usadoFraccion(self):
        return self._estado.usado_pct / 100 if self._estado else 0.0

    @Property(str, notify=cambiado)
    def nivelDisco(self):
        """El nivel del disco lo decide el motor (`elegir_nivel_disco`), no un umbral de la ventana."""
        if not self._estado or not self._estado.aviso:
            return "activo"
        return "negativo" if self._estado.aviso.get("urgencia") == "critical" else "neutro"

    @Property(str, notify=cambiado)
    def total(self):
        return tamano(self._estado.total_bytes) if self._estado else "—"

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
        sobra = e.libre_bytes - e.umbral_gb * GIB
        return f"{tamano(sobra)} sobre el umbral de {e.umbral_gb} GB"

    @Property(str, notify=cambiado)
    def resumenUnidades(self):
        """Lo que nadie ve hoy: una unidad sin instalar y una que se saltó su corrida no dan fallo."""
        if not self._estado:
            return ""
        malas = self._estado.unidades_enfermas
        if not malas:
            return "todas al día"
        sin_instalar = sum(1 for u in malas if not u.instalada)
        saltadas = sum(u.saltadas for u in malas if u.instalada)
        partes = []
        if sin_instalar:
            partes.append(f"{sin_instalar} sin instalar")
        if saltadas:
            partes.append(plural(saltadas, "corrida saltada", "corridas saltadas"))
        return " · ".join(partes)

    @Property(bool, notify=cambiado)
    def hayUnidadesEnfermas(self):
        return bool(self._estado and self._estado.unidades_enfermas)

    @Property("QVariantList", notify=cambiado)
    def indicadores(self) -> list:
        """Las tres cifras de la cabecera (`TiraIndicadores`): cuánto queda, qué sobra, si las tareas corren."""
        e = self._estado
        if e is None:
            return []
        actuan = [x for x in e.entradas if x.actua]
        sanas = len(e.unidades) - len(e.unidades_enfermas)
        sin_instalar = any(not u.instalada for u in e.unidades)
        return [
            {"clave": "libre", "valor": tamano(e.libre_bytes), "rotulo": "libres en el disco",
             "detalle": self.resumenDisco, "nivel": self.nivelDisco if e.aviso else "positivo",
             "icono": "drive-harddisk-symbolic"},
            {"clave": "recuperable", "valor": tamano(e.total_bytes), "rotulo": "se pueden retirar hoy",
             "detalle": f"en {len(actuan)} de {plural(len(e.entradas), 'entrada', 'entradas')}",
             "icono": "edit-delete-symbolic"},
            {"clave": "tareas", "valor": f"{sanas} de {len(e.unidades)}",
             "rotulo": "tareas programadas corren", "detalle": self.resumenUnidades,
             "nivel": "positivo" if not e.unidades_enfermas else ("negativo" if sin_instalar else "neutro"),
             "icono": "chronometer-symbolic"},
        ]

    @Property(str, notify=cambiado)
    def tituloRetirable(self) -> str:
        e = self._estado
        if e is None:
            return "Lo que se puede retirar"
        return (f"Lo que se puede retirar · {self._entradas.rowCount()} de "
                f"{plural(len(e.entradas), 'entrada', 'entradas')} · {tamano(e.total_bytes)}")

    @Property(int, notify=cambiado)
    def cuantasInactivas(self) -> int:
        return self._inactivas.rowCount()

    @Property(str, notify=cambiado)
    def resumenBarra(self) -> str:
        """El pie de la ventana: cuándo se leyó lo que se ve."""
        if self._error:
            return "No se pudo leer el disco"
        if self._estado is None or self._leido is None:
            return "Mirando el disco…" if self._cargando else ""
        return (f"Leído a las {self._leido:%H:%M} · {plural(len(self._estado.entradas), 'entrada revisada', 'entradas revisadas')}"
                f" · {plural(len(self._estado.unidades), 'tarea', 'tareas')}")

    # --- la entrada elegida ------------------------------------------------
    @Property(str, notify=elegidaCambiada)
    def elegida(self) -> str:
        return self._elegida

    @Slot(str)
    def elegir(self, id_entrada: str) -> None:
        """Elige una entrada de las que actúan (o ninguna, con la cadena vacía)."""
        if id_entrada and not any(f["id"] == id_entrada for f in self._entradas.todas()):
            id_entrada = ""
        if id_entrada != self._elegida:
            self._elegida = id_entrada
            self.elegidaCambiada.emit()

    # --- lo que QML pide ---------------------------------------------------
    @Slot()
    def actualizar(self) -> None:
        """Relee el estado. Larga de verdad: recorre el disco, así que va a una tarea."""
        if self._cargando:
            return
        self._cargando, self._error = True, ""
        self.cambiado.emit()
        self._tareas.funcion("Mirando el disco", motor.leer_estado, al_terminar=self._recibir,
                             al_fallar=self._recibir, operacion="lectura")

    @Slot(bool)
    @Slot(bool, str)
    def limpiar(self, aplicar: bool = False, solo: str = "") -> None:
        """Simula por omisión. Con `aplicar`, retira de verdad: lo confirma el QML antes de llamar."""
        argumentos = motor.orden_limpiar(aplicar, solo)
        de = f" «{solo}»" if solo else ""
        self._ultima_orden = (aplicar, solo, self._estado.libre_bytes if self._estado else 0)
        self._tareas.proceso(f"Retirando{de}" if aplicar else f"Simulando la limpieza{de and ' de' + de}",
                             ["bash", str(motor.PROGRAMA), *argumentos],
                             al_terminar=self._orden_terminada,
                             operacion="eliminacion" if aplicar else "simulacion",
                             error={"descripcion": "No se pudo retirar" if aplicar else "No se pudo simular la limpieza",
                                    "recurso": str(motor.PROGRAMA)})

    @Slot(result=str)
    @Slot(str, result=str)
    def consecuencias(self, solo: str = "") -> str:
        """Lo que la confirmación enseña antes de retirar: qué entradas, cuánto cada una y lo que no se toca."""
        if not self._estado:
            return ""
        actuan = [x for x in self._estado.entradas if x.actua and (not solo or x.id == solo)]
        lineas = [f"• {x.id}: {tamano(x.libera_bytes)} en {plural(x.elementos, 'elemento', 'elementos')}"
                  + (" (pide root: lo retira su tarea del sistema)" if x.pide_root else "") for x in actuan]
        if not lineas:
            return "Hoy no hay nada que retirar: ninguna entrada pasa de su umbral."
        total = sum(x.libera_bytes for x in actuan)
        return (f"Se van a retirar {tamano(total)}:\n\n" + "\n".join(lineas) +
                "\n\nLo protegido por la lista NUNCA no se toca. Lo retirado no vuelve: no pasa por la papelera.")

    @Slot(result=str)
    @Slot(str, result=str)
    def cuantoRetira(self, solo: str = "") -> str:
        if not self._estado:
            return ""
        return tamano(sum(x.libera_bytes for x in self._estado.entradas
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

    @Property(str, constant=True)
    def rutaConfig(self) -> str:
        """`config.sh`: donde de verdad se configura Pichay (umbrales, ENTRADAS, calendario)."""
        return str(CONFIG)

    # --- interno -----------------------------------------------------------
    def _orden_terminada(self, codigo=0, *_) -> None:
        """Tras simular o retirar: se relee el disco y el estado final se dice en la barra de estado."""
        orden, self._ultima_orden = self._ultima_orden, None
        if orden is None or codigo != 0:
            self.actualizar()
            return
        aplicar, solo, libre_antes = orden
        de = f" de «{solo}»" if solo else ""
        if not aplicar:
            self.pista.emit(f"Simulación{de}: se retirarían {self.cuantoRetira(solo)}. No se tocó nada.")
            self.salidaPedida.emit()
            self.actualizar()
            return
        self._tras_leer = lambda: self.pista.emit(
            f"Retirado{de}: ahora hay {self.libre} libres"
            + (f" ({tamano(self._estado.libre_bytes - libre_antes)} más que antes)."
               if self._estado and self._estado.libre_bytes > libre_antes else "."))
        self.actualizar()

    def _recibir(self, valor=None, *_) -> None:
        self._cargando = False
        if isinstance(valor, motor.Estado):
            self._estado, self._error = valor, ""
            self._leido = datetime.now()
            self._volcar()
            self._avisar_si_hace_falta()
        else:                                   # MotorError, otra excepción o el texto de un fallo
            self._error = str(valor) if valor is not None else "el motor no devolvió nada"
            self._estado = None
            for modelo in (self._entradas, self._inactivas, self._unidades):
                modelo.poner([])
        self.elegir(self._elegida)              # lo elegido sigue elegido solo si todavía actúa
        self.cambiado.emit()
        tras, self._tras_leer = self._tras_leer, None
        if tras and self._estado is not None:
            tras()

    def _volcar(self) -> None:
        e = self._estado
        mayor = max((x.libera_bytes for x in e.entradas if x.actua), default=0) or 1

        def fila(x: motor.Entrada) -> dict:
            return dict(id=x.id, que=x.que, libera=tamano(x.libera_bytes) if x.actua else "—",
                        liberaBytes=x.libera_bytes, elementos=x.elementos, actua=x.actua,
                        motivo=x.motivo or "", pideRoot=x.pide_root,
                        fraccion=x.libera_bytes / mayor if x.actua else 0.0)
        self._entradas.poner(sorted((fila(x) for x in e.entradas if x.actua), key=lambda f: -f["liberaBytes"]))
        self._inactivas.poner([fila(x) for x in e.entradas if not x.actua])
        filas = []
        for u in e.unidades:
            estado, nivel, icono, detalle = estado_de_unidad(u)
            filas.append(dict(nombre=u.nombre, que=u.que, calendario=u.calendario, instalada=u.instalada,
                              habilitada=u.habilitada, ultima=fecha(u.ultima) or "nunca",
                              proxima=fecha(u.proxima) or "—", saltadas=u.saltadas, motivoSalto=u.motivo_salto,
                              ambito=u.ambito, sana=u.sana, estado=estado, nivel=nivel, icono=icono, detalle=detalle))
        self._unidades.poner(filas)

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
