"""pichay_app/controladores/mapa.py — el mapa del espacio: qué ocupa la carpeta y dónde está lo pesado.

Viene de `filesystem-studio` (`studio/fs_app/controladores/laboratorio.py`) el 2026-12-07, cuando el autor
decidió que **el espacio en disco es de Pichay** y aquel repo se queda como laboratorio de archivos y
enlaces. De sus 44 métodos vinieron los 21 del mapa; los 19 de duplicados, comparación e informe se
quedaron allí, porque duplicados existe para alimentar a hardlinks y eso es enlace, no espacio.

Qué cambió al venir, y por qué: allí el controlador colgaba de otro (`Espacio`) que llevaba la carpeta
de análisis, el historial y los favoritos de toda la ventana. Aquí no hay tal cosa —Pichay no es un
explorador— así que la carpeta vive en este mismo controlador. Y se quedaron fuera los enlaces
simbólicos, la exportación a CSV/Excel y las propiedades de un archivo: son instrumentos de laboratorio.

Lo largo (recorrer un árbol entero) corre como tarea cancelable con su estado; ninguna escritura aquí.
"""

from __future__ import annotations

import os
import time

from gui_comun.history_service import HistoryService
from gui_comun.modelos import ModeloArbol, ModeloLista, ModeloTabla
from gui_comun.qt import QGuiApplication, QMimeDatabase, QModelIndex, QObject, Property, Signal, Slot

from pichay_app.formato import tamano as format_size      # con coma decimal, como los porcentajes
from pichay_app.services import analisis

COLUMNAS_ARBOL = ("Carpeta", "Tamaño", "%", "Archivos")
COLUMNAS_EXT = (("Extensión", "ext"), ("Categoría", "categoria"), ("Archivos", "archivos"),
                ("Tamaño", "tamano"), ("%", "porcentaje"))
_MIME = QMimeDatabase()


def _pct(parte: int, total: int) -> str:
    return f"{parte * 100 / total:.1f} %".replace(".", ",") if total else "—"


def _icono(nombre: str) -> str:
    """El icono freedesktop por extensión, sin leer el contenido (lo que hacía info_service allá)."""
    m = _MIME.mimeTypeForFile(nombre, QMimeDatabase.MatchMode.MatchExtension)
    return m.iconName() or "text-x-generic"


class Mapa(QObject):
    """El espacio de una carpeta: su árbol, su treemap, sus anillos y sus extensiones."""

    analisisCambiado = Signal()
    actualCambiado = Signal()
    carpetaCambiada = Signal()
    aviso = Signal(str, str)

    def __init__(self, consola, tareas, carpeta: str = "", parent=None):
        super().__init__(parent)
        self.consola, self.tareas = consola, tareas
        self._carpeta = carpeta or os.path.expanduser("~")
        self._history = HistoryService()
        self._analisis: analisis.Analisis | None = None
        self._actual = ""
        self._ocultos = True
        self._arbol = ModeloArbol(COLUMNAS_ARBOL, parent=self)
        self._contenido = ModeloLista(("nombre", "ruta", "tamano", "texto", "porcentaje", "fraccion",
                                       "carpeta", "categoria", "icono", "rama"), parent=self)
        self._extensiones = ModeloTabla(COLUMNAS_EXT, parent=self)
        self._categorias = ModeloLista(("categoria", "nombre", "archivos", "tamano", "texto", "fraccion"), parent=self)

    def registrar(self, modulo: str, descripcion: str, ruta: str | None = None) -> None:
        """Anota en el historial y en la consola, como hacía el controlador Espacio de filesystem-studio."""
        self._history.add_operation(modulo, descripcion, ruta)
        if self.consola:
            self.consola.registrar("ok", f"{modulo}: {descripcion}" + (f" · {ruta}" if ruta else ""))

    # --- la carpeta que se analiza -----------------------------------------
    @Property(str, notify=carpetaCambiada)
    def carpeta(self) -> str:
        return self._carpeta

    @Slot(str)
    def fijarCarpeta(self, ruta: str) -> None:
        ruta = os.path.expanduser(ruta or "")
        if not os.path.isdir(ruta) or ruta == self._carpeta:
            return
        self._carpeta = ruta
        self.carpetaCambiada.emit()
        self._carpeta_cambiada()

    @Property(str, notify=carpetaCambiada)
    def carpetaVisible(self) -> str:
        """La carpeta como se escribe: con `~` en vez de la carpeta de inicio (que tampoco sale en una captura)."""
        inicio = os.path.expanduser("~")
        if self._carpeta == inicio:
            return "~"
        return "~" + self._carpeta[len(inicio):] if self._carpeta.startswith(inicio + os.sep) else self._carpeta

    @Slot(str)
    def copiarRuta(self, ruta: str) -> None:
        """La ruta, al portapapeles (el menú de una ruta; se perdió al venir de filesystem-studio)."""
        if ruta:
            QGuiApplication.clipboard().setText(ruta)
            self.aviso.emit("Ruta copiada", "pista")

    @Property(str, notify=carpetaCambiada)
    def nombreCarpeta(self) -> str:
        return os.path.basename(self._carpeta.rstrip(os.sep)) or self._carpeta

    @Property(QObject, constant=True)
    def arbol(self):
        return self._arbol

    @Property(QObject, constant=True)
    def contenido(self):
        return self._contenido

    @Property(QObject, constant=True)
    def extensiones(self):
        return self._extensiones

    @Property(QObject, constant=True)
    def categorias(self):
        return self._categorias

    def _carpeta_cambiada(self) -> None:
        """Otra carpeta de análisis: lo analizado de la anterior ya no vale."""
        self._analisis, self._actual = None, ""
        for m in (self._contenido, self._categorias):
            m.poner([])
        self._arbol.poner([])
        self._extensiones.poner([])
        self.analisisCambiado.emit()
        self.actualCambiado.emit()

    @Property(bool, notify=analisisCambiado)
    def hayAnalisis(self) -> bool:
        return self._analisis is not None

    @Property(bool, notify=analisisCambiado)
    def ocultos(self) -> bool:
        return self._ocultos

    @Slot(bool)
    def fijarOcultos(self, valor: bool) -> None:
        if bool(valor) != self._ocultos:
            self._ocultos = bool(valor)
            self.analisisCambiado.emit()

    @Slot()
    def analizar(self) -> None:
        self._analizar(incremental=False)

    @Slot()
    def actualizar(self) -> None:
        """Análisis incremental (2026-11-03): con un análisis de la misma carpeta, solo se leen del disco las carpetas cuya
        fecha cambió (algo se creó, borró o renombró dentro); el resto se toma del análisis anterior. Sin análisis previo,
        es el completo."""
        self._analizar(incremental=True)

    def _analizar(self, incremental: bool) -> None:
        carpeta = self._carpeta
        if not os.path.isdir(carpeta):
            self.aviso.emit("Elija una carpeta que exista (Ctrl+O).", "pista")
            return
        previo = self._analisis if incremental else None
        # sin exclusiones: un analizador de espacio cuenta todo lo que ocupa (también node_modules o .git)
        self.tareas.funcion(f"{'Actualizando' if previo else 'Analizando'} {os.path.basename(self._carpeta.rstrip(os.sep)) or self._carpeta}", analisis.escanear, carpeta,
                            ocultos=self._ocultos, previo=previo, operacion="lectura",
                            al_terminar=self._analizado,
                            error={"descripcion": f"No se pudo analizar «{os.path.basename(self._carpeta.rstrip(os.sep)) or self._carpeta}»", "recurso": carpeta})

    @Slot(str)
    def reanalizarCarpeta(self, ruta: str) -> None:
        """Lee de nuevo del disco una rama entera del análisis (también lo editado en su sitio) y rehace las cuentas."""
        if self._analisis is None or self._analisis.buscar(ruta) is None:
            return
        actual = self._actual
        self.tareas.funcion(f"Reanalizando {os.path.basename(ruta) or ruta}", analisis.reescanear, self._analisis, ruta,
                            operacion="lectura", al_terminar=lambda a, r=actual: self._analizado(a, r),
                            error={"descripcion": f"No se pudo reanalizar «{os.path.basename(ruta)}»", "recurso": ruta})

    def _analizado(self, a: analisis.Analisis, volver: str = "") -> None:
        if a.raiz.ruta != os.path.normpath(self._carpeta):
            return
        volver = volver or (self._actual if self._analisis is not None else "")
        self._analisis = a
        self._arbol.poner([self._nodo_arbol(a.raiz, a.raiz.tamano)])
        total = sum(v[1] for v in a.extensiones.values()) or 1
        self._extensiones.poner([{"ext": ext, "categoria": analisis.NOMBRE_CATEGORIA[analisis.categoria(ext)], "archivos": str(n),
                                  "tamano": format_size(b), "porcentaje": _pct(b, total),
                                  "crudo": {"archivos": n, "tamano": b, "porcentaje": b},
                                  "icono": {"ext": "text-x-generic"}}
                                 for ext, (n, b) in sorted(a.extensiones.items(), key=lambda kv: -kv[1][1])])
        self._categorias.poner([{"categoria": c, "nombre": analisis.NOMBRE_CATEGORIA[c], "archivos": n, "tamano": b,
                                 "texto": f"{format_size(b)} · {n} archivo{'' if n == 1 else 's'}", "fraccion": b / total}
                                for c, (n, b) in sorted(a.categorias.items(), key=lambda kv: -kv[1][1])])
        leidas = (f" · {a.leidas} carpeta(s) leídas del disco, {a.reutilizadas} sin cambios" if a.reutilizadas else "")
        self.consola.registrar("ok", f"Análisis: {format_size(a.raiz.tamano)} en {a.raiz.archivos} archivos y "
                                     f"{a.raiz.carpetas} carpetas · {self.resumen}{leidas}")
        self.registrar("Mapa", f"Análisis: {format_size(a.raiz.tamano)}{leidas}", a.raiz.ruta)
        self.analisisCambiado.emit()
        self.irA(volver if volver and a.buscar(volver) is not None else a.raiz.ruta)

    def _nodo_arbol(self, n: analisis.Nodo, total: int) -> dict:
        return {"valores": [n.nombre, format_size(n.tamano), _pct(n.tamano, total), str(n.archivos)],
                "orden": [n.nombre, n.tamano, n.tamano, n.archivos],          # el orden por cabecera, con los valores crudos
                "icono": "folder" if not n.error else "folder-locked", "nivel": "negativo" if n.error else "",
                "ruta": n.ruta, "fraccion": n.tamano / total if total else 0, "tamano": n.tamano,
                "hijos": (lambda nodo, n=n, total=total: [self._nodo_arbol(h, total) for h in n.hijos]) if n.hijos else []}

    @Property("QVariantMap", notify=analisisCambiado)
    def cifras(self) -> dict:
        """Las cifras de la franja superior (vacío sin análisis)."""
        a = self._analisis
        if a is None:
            return {}
        # los duplicados y el detalle de los enlaces simbólicos se quedaron en filesystem-studio: son
        # instrumentos de laboratorio, no del espacio. Aquí queda lo que dice cuánto ocupa la carpeta.
        return {"tamano": format_size(a.raiz.tamano), "archivos": a.raiz.archivos, "carpetas": a.raiz.carpetas,
                "ahorro": format_size(a.ahorro_hardlinks), "hayAhorro": a.ahorro_hardlinks > 0,
                "simbolicos": len(a.simbolicos), "ilegibles": len(a.ilegibles)}

    @Property(str, notify=analisisCambiado)
    def resumen(self) -> str:
        c = self.cifras
        if not c:
            return "Sin analizar: F5"
        partes = [c["tamano"], f"{c['archivos']} archivos", f"{c['carpetas']} carpetas"]
        if c["hayAhorro"]:
            partes.append(f"{c['ahorro']} compartidos por hardlinks")
        if c["simbolicos"]:
            partes.append(f"{c['simbolicos']} enlaces simbólicos")
        if c["ilegibles"]:
            partes.append(f"{c['ilegibles']} sin permiso de lectura")
        return " · ".join(partes)

    @Property(str, notify=actualCambiado)
    def actual(self) -> str:
        return self._actual

    @Property("QVariantList", notify=actualCambiado)
    def migas(self) -> list:
        a = self._analisis
        if a is None or not self._actual:
            return []
        salida = [{"nombre": a.raiz.nombre, "ruta": a.raiz.ruta}]
        if self._actual != a.raiz.ruta:
            ruta = a.raiz.ruta
            for parte in os.path.relpath(self._actual, a.raiz.ruta).split(os.sep):
                ruta = os.path.join(ruta, parte)
                salida.append({"nombre": parte, "ruta": ruta})
        return salida

    @Property("QVariantMap", notify=actualCambiado)
    def nodoActual(self) -> dict:
        n = self._analisis.buscar(self._actual) if self._analisis and self._actual else None
        if n is None:
            return {}
        total = self._analisis.raiz.tamano
        return {"nombre": n.nombre, "ruta": n.ruta, "tamano": format_size(n.tamano), "archivos": n.archivos,
                "carpetas": n.carpetas, "porcentaje": _pct(n.tamano, total), "error": n.error,
                "esRaiz": n.ruta == self._analisis.raiz.ruta}

    @Slot(str)
    def irA(self, ruta: str) -> None:
        """Entra en una carpeta analizada (clic en el mapa, en el árbol o en las migas)."""
        n = self._analisis.buscar(ruta) if self._analisis else None
        if n is None:
            return
        self._actual = n.ruta
        filas = [{"nombre": h.nombre, "ruta": h.ruta, "tamano": h.tamano, "texto": format_size(h.tamano),
                  "porcentaje": _pct(h.tamano, n.tamano), "fraccion": h.tamano / n.tamano if n.tamano else 0,
                  "carpeta": True, "categoria": "carpeta", "icono": "folder"} for h in n.hijos]
        filas += [{"nombre": nom, "ruta": os.path.join(n.ruta, nom), "tamano": t, "texto": format_size(t),
                   "porcentaje": _pct(t, n.tamano), "fraccion": t / n.tamano if n.tamano else 0, "carpeta": False,
                   "categoria": analisis.categoria(ext), "icono": _icono(nom)}
                  for nom, t, ext in n.sueltos]
        filas.sort(key=lambda f: -f["tamano"])
        # la rama: el mismo número (y color) que su segmento en el primer anillo; lo que allí va junto, -1 (gris)
        for i, f in enumerate(filas):
            f["rama"] = i if f["tamano"] > 0 and f["fraccion"] >= analisis.MINIMO_ANILLO else -1
        self._contenido.poner(filas[:500])
        self.actualCambiado.emit()

    @Slot()
    def subir(self) -> None:
        if self._analisis and self._actual and self._actual != self._analisis.raiz.ruta:
            self.irA(os.path.dirname(self._actual))

    @Slot(float, float, result="QVariantList")
    def mapa(self, ancho: float, alto: float) -> list:
        n = self._analisis.buscar(self._actual) if self._analisis and self._actual else None
        if n is None or ancho < 10 or alto < 10:
            return []
        rects = analisis.mapa(n, ancho, alto)
        for r in rects:
            r["texto"] = format_size(r["tamano"])
        return rects

    @Slot(result="QVariantList")
    def anillos(self) -> list:
        """Los anillos (*sunburst*) de la carpeta actual: cuatro niveles; cada segmento con su inicio y fin en la vuelta."""
        n = self._analisis.buscar(self._actual) if self._analisis and self._actual else None
        if n is None:
            return []
        segmentos = analisis.anillos(n)
        for g in segmentos:
            g["texto"] = format_size(g["tamano"])
        return segmentos

    @Property("QVariantList", notify=analisisCambiado)
    def barrasExtensiones(self) -> list:
        """Las doce extensiones que más pesan, cada una con su tamaño redactado y su parte de la mayor.

        Hasta el 2026-12-24 daba categorías y valores en MB para un gráfico de barras verticales: las etiquetas del
        eje se encabalgaban, lo que pesaba pocos KB no se veía y sin pantalla no se dibujaba. Ahora son filas con
        su barra horizontal: la unidad se adapta y la etiqueta va junto a su barra."""
        a = self._analisis
        if a is None:
            return []
        top = sorted(a.extensiones.items(), key=lambda kv: -kv[1][1])[:12]
        mayor = max((b for _, (_n, b) in top), default=0) or 1
        total = sum(v[1] for v in a.extensiones.values()) or 1
        return [{"ext": ext, "categoria": analisis.categoria(ext), "texto": format_size(b), "archivos": n,
                 "porcentaje": _pct(b, total), "fraccion": b / mayor} for ext, (n, b) in top]

    @Slot(QModelIndex, result=str)
    def rutaArbol(self, indice) -> str:
        return self._arbol.datos(indice).get("ruta", "") if indice.isValid() else ""