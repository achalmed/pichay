"""tests/test_studio.py — la ventana: que lea el contrato de datos, que no invente y que se construya.

Nada de esto abre una ventana de verdad: la prueba de humo usa QT_QPA_PLATFORM=offscreen. Y nada toca
el disco del autor: el motor se sustituye por un guion de pega que imprime un JSON fijo.

    /usr/bin/python3 -m unittest discover -s tests
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STUDIO = REPO / "studio"
sys.path.insert(0, str(STUDIO))

DATOS_DE_PEGA = {
    "version": 1,
    "generado": "2026-12-07T06:00:00Z",
    "disco": {"libre_bytes": 10 * 2**30, "usado_pct": 93, "umbral_gb": 15,
              "aviso": {"desde_gb": 10, "urgencia": "critical", "sonido": "battery-caution.oga"}},
    "entradas": [
        {"id": "cache-usuario", "tipo": "contenido", "que": "~/.cache", "actua": True,
         "libera_bytes": 2 * 2**30, "elementos": 12, "motivo": None},
        {"id": "snaps", "tipo": "snaps", "que": "revisiones viejas", "actua": False,
         "libera_bytes": 0, "elementos": 0, "motivo": "nada que retirar"},
    ],
    "total_bytes": 2 * 2**30,
    "entradas_que_actuan": 1,
    "unidades": [
        {"nombre": "pichay-limpiar.timer", "que": "retira", "calendario": "weekly", "instalada": True,
         "habilitada": "enabled", "ultima": "2026-12-01T05:00:00-05:00", "proxima": "2026-12-14T05:00:00-05:00",
         "saltadas": 0, "motivo_salto": "", "ambito": "usuario"},
        {"nombre": "pichay-snaps.timer", "que": "snaps", "calendario": "weekly", "instalada": False,
         "habilitada": "desconocido", "ultima": None, "proxima": None,
         "saltadas": 0, "motivo_salto": "", "ambito": "sistema"},
    ],
}


def motor_de_pega(carpeta: Path, cuerpo: str = "", salida: int = 0) -> Path:
    """Un `main.sh` que imprime lo que se le diga: así la prueba no depende del disco de nadie."""
    p = carpeta / "main.sh"
    p.write_text("#!/usr/bin/env bash\n"
                 f"cat <<'JSON'\n{cuerpo or json.dumps(DATOS_DE_PEGA)}\nJSON\n"
                 f"exit {salida}\n", encoding="utf-8")
    p.chmod(0o755)
    return p


class Motor(unittest.TestCase):
    """El contrato con el programa de terminal."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="pichay-studio-"))
        self.addCleanup(lambda: __import__("shutil").rmtree(self.tmp, ignore_errors=True))

    def test_lee_el_contrato(self):
        from pichay_app.services import motor
        e = motor.leer_estado(motor_de_pega(self.tmp))
        self.assertEqual(e.libre_bytes, 10 * 2**30)
        self.assertEqual(e.usado_pct, 93)
        self.assertEqual(len(e.entradas), 2)
        self.assertEqual(len(e.unidades), 2)
        self.assertEqual(e.total_bytes, 2 * 2**30)

    def test_distingue_la_entrada_que_pide_root(self):
        from pichay_app.services import motor
        e = motor.leer_estado(motor_de_pega(self.tmp))
        por_id = {x.id: x for x in e.entradas}
        self.assertTrue(por_id["snaps"].pide_root)
        self.assertFalse(por_id["cache-usuario"].pide_root)

    def test_una_unidad_sin_instalar_no_esta_sana(self):
        """El dato que no se ve en systemd: no instalada y saltada no dan fallo, pero no están bien."""
        from pichay_app.services import motor
        e = motor.leer_estado(motor_de_pega(self.tmp))
        enfermas = {u.nombre for u in e.unidades_enfermas}
        self.assertEqual(enfermas, {"pichay-snaps.timer"})

    def test_una_unidad_que_se_salto_tampoco(self):
        from pichay_app.services import motor
        datos = json.loads(json.dumps(DATOS_DE_PEGA))
        datos["unidades"][0]["saltadas"] = 3
        e = motor.leer_estado(motor_de_pega(self.tmp, json.dumps(datos)))
        self.assertEqual(len(e.unidades_enfermas), 2)

    def test_un_contrato_de_otra_version_no_se_interpreta(self):
        """Antes adivinar que fallar: si el motor cambia de contrato, la ventana lo dice, no inventa."""
        from pichay_app.services import motor
        datos = json.loads(json.dumps(DATOS_DE_PEGA))
        datos["version"] = 99
        with self.assertRaises(motor.MotorError):
            motor.leer_estado(motor_de_pega(self.tmp, json.dumps(datos)))

    def test_salida_que_no_es_json_se_dice(self):
        from pichay_app.services import motor
        with self.assertRaises(motor.MotorError):
            motor.leer_estado(motor_de_pega(self.tmp, "esto no es json"))

    def test_si_el_motor_falla_se_dice(self):
        from pichay_app.services import motor
        with self.assertRaises(motor.MotorError):
            motor.leer_estado(motor_de_pega(self.tmp, "{}", salida=2))

    def test_la_orden_simula_por_omision(self):
        """Regla 3 del workspace: sin --aplicar no se escribe. La ventana no puede saltársela."""
        from pichay_app.services import motor
        self.assertNotIn("--aplicar", motor.orden_limpiar(False))
        self.assertIn("--aplicar", motor.orden_limpiar(True))
        self.assertEqual(motor.orden_limpiar(False, "snaps"), ["limpiar", "--solo", "snaps"])


class Ventana(unittest.TestCase):
    """Que se construya de verdad, con el Python del sistema y sin pantalla."""

    def test_humo(self):
        entorno = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "GUI_COMUN_SIN_NOTIFICACIONES": "1"}
        r = subprocess.run(["/usr/bin/python3", str(STUDIO / "main.py"), "--smoke"],
                           capture_output=True, text=True, timeout=300, env=entorno)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        # un TypeError o un «is not a function» de QML no hacen fallar la salida: se miran a mano
        for ruido in ("TypeError", "is not a function", "ReferenceError"):
            self.assertNotIn(ruido, r.stderr, f"QML se quejó: {ruido}")


if __name__ == "__main__":
    unittest.main()


class MapaDelEspacio(unittest.TestCase):
    """El mapa que vino de filesystem-studio: que mida bien y que no arrastre lo que se quedó allí."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="pichay-mapa-"))
        self.addCleanup(lambda: __import__("shutil").rmtree(self.tmp, ignore_errors=True))

    def test_escanear_mide_el_arbol(self):
        from pichay_app.services import analisis
        (self.tmp / "sub").mkdir()
        (self.tmp / "sub" / "grande.bin").write_bytes(b"x" * 4096)
        (self.tmp / "chico.txt").write_text("hola", encoding="utf-8")
        a = analisis.totalizar(analisis.escanear(str(self.tmp)))
        self.assertEqual(a.raiz.archivos, 2)
        self.assertGreaterEqual(a.raiz.tamano, 4096)
        self.assertEqual(a.raiz.carpetas, 1)

    def test_los_anillos_y_el_treemap_salen_del_mismo_arbol(self):
        from pichay_app.services import analisis
        for i in range(4):
            (self.tmp / f"d{i}").mkdir()
            (self.tmp / f"d{i}" / "f.bin").write_bytes(b"x" * (1024 * (i + 1)))
        a = analisis.totalizar(analisis.escanear(str(self.tmp)))
        self.assertTrue(analisis.anillos(a.raiz))
        self.assertTrue(analisis.mapa(a.raiz, 800, 600))

    def test_squarify_reparte_todo_el_rectangulo(self):
        """El treemap no puede perder ni inventar área: es la cifra que el usuario lee como «cuánto ocupa»."""
        from pichay_app.services import analisis
        valores = [50.0, 30.0, 15.0, 5.0]
        celdas = analisis.squarify(valores, 0, 0, 100, 100)
        area = sum(w * h for _, _, w, h in celdas)
        self.assertAlmostEqual(area, 10000, delta=1)

    def test_el_controlador_no_arrastra_lo_que_se_quedo(self):
        """Duplicados, comparación e informes son del laboratorio: si vuelven aquí, la frontera se borró."""
        from pichay_app.controladores.mapa import Mapa
        for prohibido in ("buscarDuplicados", "comparar", "generarInforme", "grupos_para_unir", "exportarExtensiones"):
            self.assertFalse(hasattr(Mapa, prohibido), f"{prohibido} no debería estar en Pichay")
        for suyo in ("analizar", "mapa", "anillos", "barrasExtensiones", "irA", "subir"):
            self.assertTrue(hasattr(Mapa, suyo), f"falta {suyo}")
