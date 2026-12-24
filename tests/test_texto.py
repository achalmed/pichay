"""tests/test_texto.py — que la ventana diga poco: rótulos cortos, sin párrafos ni indicaciones.

El autor lo pidió el 2026-12-24 («muchas letras muy abrumadoras», «indicaciones»): cada vista dice el dato y la
orden, nada más. Lo que explica va a la ayuda emergente; lo que instruye («clic: entrar», «Pulse… para…») no va.
Aquí se vigila sobre el texto del QML y de las acciones, sin abrir la ventana.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1] / "studio" / "pichay_app"
QML = sorted((STUDIO / "qml").rglob("*.qml"))

ROTULO = 24            # un rótulo o un botón: de una a tres palabras
AYUDA = 48             # una ayuda emergente o una descripción de la paleta: una línea
PROHIBIDO = ("clic:", "Pulse ", "Pulsa ", "Aquí ", "Elija ", "Elige ", "ten en cuenta", "Ten en cuenta",
             "recuerde", "Recuerde", "recuerda", "¡", "conviene", "para ver ", "(como ", "—")

# una cadena literal tras una propiedad que se ve; lo que lleva «+» es un dato compuesto y no se mide aquí
VISIBLE = re.compile(r'(?<![.\w])(text|texto|titulo|title|mensajeVacio|placeholderText)\s*:\s*"([^"]*)"\s*(?![+?])')
EMERGENTE = re.compile(r'\b(descripcion|ToolTip\.text)\s*:\s*(?:[^"\n]*\?\s*)?"([^"]*)"')
CUALQUIERA = re.compile(r'"([^"\n]*)"')


def sin_comentarios(texto: str) -> str:
    return "\n".join(l for l in (x.split(" //")[0] for x in texto.splitlines()) if not l.lstrip().startswith(("//", "Accessible.")))


class Texto(unittest.TestCase):
    def test_hay_qml_que_mirar(self):
        self.assertGreaterEqual(len(QML), 8)

    def test_los_rotulos_son_cortos(self):
        for archivo in QML:
            for _prop, cadena in VISIBLE.findall(sin_comentarios(archivo.read_text())):
                self.assertLessEqual(len(cadena), ROTULO, f"{archivo.name}: rótulo largo: «{cadena}»")

    def test_las_ayudas_emergentes_caben_en_una_linea(self):
        for archivo in QML:
            for _prop, cadena in EMERGENTE.findall(sin_comentarios(archivo.read_text())):
                self.assertLessEqual(len(cadena), AYUDA, f"{archivo.name}: ayuda larga: «{cadena}»")

    def test_ningun_estado_vacio_lleva_parrafo(self):
        for archivo in QML:
            self.assertNotIn("explanation:", sin_comentarios(archivo.read_text()), f"{archivo.name}: un estado vacío con explicación")

    def test_no_hay_indicaciones_ni_relleno(self):
        for archivo in QML:
            # el título de la ventana lleva la raya de KDE («documento — aplicación») y «—» solo es «sin dato»
            lineas = [l for l in sin_comentarios(archivo.read_text()).splitlines()
                      if "Accessible." not in l and not l.lstrip().startswith("title:")]
            for cadena in CUALQUIERA.findall("\n".join(lineas)):
                if cadena == "—":
                    continue
                for mal in PROHIBIDO:
                    self.assertNotIn(mal, cadena, f"{archivo.name}: «{cadena}»")

    def test_las_acciones_tienen_nombre_y_descripcion_cortos(self):
        fuente = (STUDIO / "aplicacion.py").read_text()
        nombres = re.findall(r'acciones\.registrar\("[^"]+",\s*"([^"]+)"', fuente)
        self.assertGreaterEqual(len(nombres), 11)
        for nombre in nombres:
            self.assertLessEqual(len(nombre.replace("&", "")), ROTULO, f"acción con nombre largo: «{nombre}»")
        for descripcion in re.findall(r'descripcion=f?"([^"]+)"', fuente):
            self.assertLessEqual(len(descripcion), AYUDA, f"descripción larga: «{descripcion}»")

    def test_lo_que_el_panel_manda_a_la_vista_es_corto(self):
        """Rótulos de los indicadores, pistas de la barra de estado y el texto de la confirmación."""
        fuente = (STUDIO / "controladores" / "panel.py").read_text()
        for rotulo in re.findall(r'"rotulo": "([^"]+)"', fuente):
            self.assertLessEqual(len(rotulo.split()), 3, f"rótulo de indicador largo: «{rotulo}»")
        for retirado in ("Lo protegido por la lista NUNCA", "conviene retirar", "No se tocó nada", "Lo mismo sin la ventana"):
            self.assertNotIn(retirado, fuente)


if __name__ == "__main__":
    unittest.main()
