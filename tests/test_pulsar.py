"""tests/test_pulsar.py — las órdenes de la ventana, pulsadas de verdad.

La prueba de humo solo ve lo que falla al cargar. El 2026-12-24 había cinco órdenes visibles que fallaban al
pulsarlas y ninguna prueba lo decía: el menú de una ruta llamaba a un controlador de otra aplicación, «Mostrar en
Dolphin» a un método que la base no tiene, «Elegir la carpeta del mapa» no la atendía nadie, y «Retirar lo que
sobra» y «Abrir en la terminal» llamaban a funciones inexistentes de la base. `tests/pulsar.py` abre la ventana sin
pantalla con el Python del sistema, pulsa cada una y devuelve lo que pasó; aquí se comprueba. Una sola corrida
(unos 4 s) para todas las pruebas de la clase.

Nada sale de la prueba: el motor es de pega (`studio/muestra.py`), Dolphin y la terminal no se lanzan (se anota la
orden) y la carpeta de inicio es temporal, bajo `$XDG_CACHE_HOME/pytest/`.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUIDO = ("TypeError", "ReferenceError", "is not a function", "is not defined", "Unable to assign")


def carpeta_temporal(prefijo: str) -> Path:
    base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "pytest" / "pichay"
    base.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=prefijo, dir=base))


class Pulsaciones(unittest.TestCase):
    """Cada orden visible, pulsada una vez sobre los datos de muestra."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = carpeta_temporal("pulsar-")
        cls.addClassCleanup(lambda: shutil.rmtree(cls.tmp, ignore_errors=True))
        entorno = {k: v for k, v in os.environ.items() if not k.startswith("QT_QUICK_")}
        r = subprocess.run(["/usr/bin/python3", str(REPO / "tests" / "pulsar.py"), str(cls.tmp)],
                           capture_output=True, text=True, timeout=240, env=entorno)
        cls.salida = r.stdout
        # lo que QML escribe al desmontarse la ventana («of null») no es de ninguna pulsación
        cls.quejas = r.stderr.split("FIN DE LAS PULSACIONES")[0]
        linea = next((x for x in r.stdout.splitlines() if x.startswith("RESULTADO ")), "")
        if not linea:
            raise AssertionError("el guion de pulsaciones no terminó:\n" + r.stdout[-2000:] + r.stderr[-4000:])
        cls.r = json.loads(linea[len("RESULTADO "):])
        cls.inicio = str(cls.tmp / "inicio" / "Proyectos")

    def test_ninguna_pulsacion_deja_un_error_de_qml(self):
        for ruido in RUIDO:
            self.assertNotIn(ruido, self.quejas, f"QML se quejó al pulsar ({ruido}):\n{self.quejas[-3000:]}")

    def test_la_ventana_lee_la_muestra(self):
        self.assertTrue(self.r["hayDatos"])

    # --- las tres órdenes rotas del diagnóstico -------------------------------------------------
    def test_elegir_la_carpeta_del_mapa_abre_el_dialogo_y_fija_la_carpeta(self):
        self.assertTrue(self.r["carpeta_dialogo_abierto"], "Ctrl+O no abre ningún diálogo")
        self.assertTrue(self.r["carpeta_fijada"], "elegir una carpeta no la fija en el mapa")
        self.assertEqual(self.r["carpeta_vista"], "mapa", "tras elegir la carpeta la ventana debe enseñar el mapa")

    def test_mostrar_en_dolphin_lanza_dolphin_con_la_carpeta_senalada(self):
        self.assertTrue(self.r["dolphin_pulsado"], "no se encontró el botón «Mostrar en Dolphin»")
        self.assertEqual(self.r["dolphin_lanzado"], [["/usr/bin/dolphin", "--select", self.inicio]])

    def test_el_menu_de_una_ruta_abre_con_su_aplicacion(self):
        self.assertTrue(self.r["menu_abrir_pulsado"])
        self.assertEqual(self.r["menu_abrir"]["abiertos"], [self.inicio + "/videos"])

    def test_el_menu_de_una_ruta_muestra_en_dolphin(self):
        self.assertTrue(self.r["menu_dolphin_pulsado"])
        self.assertEqual(self.r["menu_dolphin"]["lanzados"], [["/usr/bin/dolphin", "--select", self.inicio + "/videos"]])

    def test_el_menu_de_una_ruta_la_usa_como_carpeta_de_analisis(self):
        self.assertTrue(self.r["menu_usar_pulsado"])
        self.assertEqual(self.r["menu_usar"]["carpeta"], self.inicio + "/videos")

    def test_el_menu_de_una_ruta_la_copia(self):
        self.assertTrue(self.r["menu_copiar_pulsado"])
        self.assertEqual(self.r["menu_copiar"]["portapapeles"], self.inicio + "/videos")

    # --- las dos que la prueba de pulsación destapó ---------------------------------------------
    def test_simular_no_aplica(self):
        self.assertEqual(self.r["simular_ordenes"][0], "limpiar")
        self.assertFalse(any("--aplicar" in o for o in self.r["simular_ordenes"]))

    def test_retirar_pregunta_antes_y_dice_que_se_retira(self):
        self.assertTrue(self.r["retirar_pregunta"], "«Retirar lo que sobra» no abre la confirmación")
        p = self.r["retirar_peticion"]
        self.assertTrue(p["destructiva"])
        self.assertIn("Retirar", p["textoAceptar"])              # un verbo, no «Aceptar» (R21)
        for entrada in ("navegador", "cache-usuario", "paquetes-cli", "snaps"):
            self.assertIn(entrada, p["consecuencias"])
        self.assertNotIn("vm-bundles", p["consecuencias"], "una entrada que no actúa no se anuncia como retirada")

    def test_retirar_no_corre_sin_confirmar_ni_al_cancelar(self):
        self.assertEqual(self.r["retirar_sin_confirmar"], [])
        self.assertEqual(self.r["retirar_cancelado"], [])

    def test_retirar_confirmado_llama_al_motor_con_aplicar(self):
        self.assertEqual(self.r["retirar_aceptado"], ["limpiar --aplicar --si"])

    def test_la_terminal_se_abre_en_la_carpeta_del_programa(self):
        self.assertEqual(len(self.r["terminal_lanzado"]), 1, "«Abrir una terminal aquí» no lanza ninguna")
        orden = self.r["terminal_lanzado"][0]
        self.assertEqual(orden[:3], ["/usr/bin/konsole", "--workdir", str(REPO)])
        self.assertIn("estado", orden[-1])
        self.assertNotIn("--aplicar", " ".join(orden))


if __name__ == "__main__":
    unittest.main()
