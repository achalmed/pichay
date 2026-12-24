"""tests/test_pulsar.py — las órdenes de la ventana, pulsadas de verdad.

La prueba de humo solo ve lo que falla al cargar. El 2026-12-24 había cinco órdenes visibles que fallaban al
pulsarlas y ninguna prueba lo decía: el menú de una ruta llamaba a un controlador de otra aplicación, «Mostrar en
Dolphin» a un método que la base no tiene, «Elegir la carpeta del mapa» no la atendía nadie, y «Retirar lo que
sobra» y «Abrir en la terminal» llamaban a funciones inexistentes de la base. `tests/pulsar.py` abre la ventana sin
pantalla con el Python del sistema, pulsa cada una y devuelve lo que pasó; aquí se comprueba. Una sola corrida
(unos 8 s) para todas las pruebas de la clase.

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
        self.assertEqual((self.r["activas"], self.r["inactivas"]), (4, 6))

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

    # --- lo que llegó con la modernización ------------------------------------------------------
    def test_toda_accion_esta_en_un_menu(self):
        """R9: lo que solo tiene atajo no existe para quien no lo recuerda."""
        fuera = set(self.r["acciones"]) - set(self.r["acciones_en_menus"])
        self.assertEqual(fuera, set(), f"acciones que no están en ningún menú: {sorted(fuera)}")

    def test_ningun_atajo_se_repite(self):
        self.assertEqual(self.r["atajos_repetidos"], {})

    def test_el_resumen_dice_las_tres_cifras_de_un_vistazo(self):
        libre, recuperable, tareas = self.r["indicadores"]
        self.assertEqual((libre["valor"], libre["nivel"]), ("22,0 GB", ""))      # el color, solo para lo que falla
        self.assertEqual(libre["detalle"], "umbral: 15 GB")
        self.assertEqual(recuperable["valor"], "2,1 GB")
        self.assertEqual(recuperable["detalle"], "4 de 10 entradas")
        self.assertEqual(tareas["valor"], "2 de 3")
        self.assertIn("2 corridas saltadas", tareas["detalle"])
        self.assertEqual(tareas["nivel"], "neutro", "una corrida saltada no es «todo bien»")

    def test_lo_retirable_va_de_mayor_a_menor(self):
        self.assertEqual(self.r["orden_entradas"], ["navegador", "snaps", "cache-usuario", "paquetes-cli"])

    def test_el_estado_de_una_unidad_se_dice_con_palabras(self):
        """R16: una unidad que se saltó sale `Result=success`; el estado no puede ir solo en color."""
        por_nombre = {u["nombre"]: u for u in self.r["unidades"]}
        saltada = por_nombre["pichay-snaps.timer"]
        self.assertEqual((saltada["estado"], saltada["nivel"]), ("saltó 2", "neutro"))
        self.assertEqual(saltada["detalle"], "el equipo no estaba enchufado a la corriente")
        sana = por_nombre["pichay-limpiar.timer"]
        self.assertEqual((sana["estado"], sana["nivel"], sana["detalle"]), ("corre", "", ""))

    def test_las_fechas_de_las_unidades_van_redactadas(self):
        for u in self.r["unidades"]:
            for campo in ("ultima", "proxima"):
                self.assertNotRegex(u[campo] or "", r"\d{4}-\d{2}-\d{2}T", f"{u['nombre']}: fecha ISO cruda")

    def test_la_barra_de_estado_dice_cuando_se_leyo_y_que(self):
        self.assertRegex(self.r["barra_estado"], r"Leído a las \d\d:\d\d")      # el dato lleva su hora
        self.assertLessEqual(len(self.r["barra_estado"]), 20, "la barra de estado no repite lo que ya dice la vista")

    def test_elegir_una_entrada_ensena_sus_dos_ordenes_y_solo_las_suyas(self):
        self.assertEqual(self.r["elegida"], "navegador")
        self.assertTrue(self.r["elegida_botones_visibles"])
        self.assertFalse(self.r["no_elegida_botones_visibles"])

    def test_simular_solo_la_elegida_no_aplica_y_abre_la_salida(self):
        self.assertEqual(self.r["simular_elegida"], ["limpiar --solo navegador"])
        self.assertTrue(self.r["salida_tras_simular"], "tras simular hay que ver qué se retiraría")

    def test_retirar_solo_la_elegida_pregunta_y_dice_solo_lo_suyo(self):
        self.assertTrue(self.r["retirar_elegida_pregunta"])
        self.assertIn("navegador", self.r["retirar_elegida_consecuencias"])
        self.assertNotIn("cache-usuario", self.r["retirar_elegida_consecuencias"])
        self.assertEqual(self.r["retirar_elegida_sin_confirmar"], [])
        self.assertEqual(self.r["retirar_elegida"], ["limpiar --solo navegador --aplicar --si"])

    def test_lo_que_no_actua_va_plegado_y_se_despliega(self):
        self.assertTrue(self.r["inactivas_plegadas"])
        self.assertTrue(self.r["inactivas_pulsado"], "no se encontró «No actúan»")
        self.assertTrue(self.r["inactivas_desplegadas"])

    def test_las_vistas_se_cambian_por_su_accion(self):
        self.assertEqual(self.r["vistas"], ["mapa", "extensiones", "resumen"])

    def test_el_panel_de_salida_se_abre_y_se_cierra(self):
        self.assertTrue(self.r["salida_abierta"])
        self.assertTrue(self.r["salida_cerrada"])

    def test_el_mapa_por_sus_acciones(self):
        self.assertFalse(self.r["subir_en_la_raiz"], "en la raíz del análisis «Subir» va desactivada")
        self.assertEqual(self.r["accion_dolphin"], [["/usr/bin/dolphin", "--select", self.inicio + "/videos"]])
        self.assertTrue(self.r["subir_dentro"])
        self.assertTrue(self.r["subir_vuelve"])

    def test_configurar_abre_el_archivo_de_configuracion(self):
        self.assertEqual(self.r["ajustes_abre"], [str(REPO / "config.sh")])

    def test_si_el_motor_falla_se_dice_con_causa_y_no_se_queda_esperando(self):
        self.assertFalse(self.r["fallo_cargando"], "un fallo del motor dejaba la ventana «cargando» para siempre")
        e = self.r["fallo_error"]
        for clave in ("descripcion", "causa", "recurso", "accion"):          # R25
            self.assertTrue(e.get(clave), f"al error le falta «{clave}»")
        self.assertIn("no se pudo leer el disco", e["detalle"])
        self.assertTrue(self.r["fallo_tarjeta_visible"])

    # --- sin ratón ------------------------------------------------------------------------------
    def test_cada_parada_del_tabulador_tiene_nombre(self):
        """R14: lo que recibe el foco se anuncia. Las dos paradas interiores de la tabla común (su cabecera y
        su rejilla) son de gui-comun y quedan anotadas en «Para promover»: aquí se exige el nombre de la tabla."""
        de_la_base = ("HorizontalHeaderView", "QQuickTableView")
        for vista, paradas in self.r["paradas"].items():
            self.assertGreater(len(paradas), 5, f"{vista}: el tabulador no recorre la vista")
            for p in paradas:
                self.assertNotIn("error", p, p.get("error"))
                if p["tipo"] in de_la_base:
                    continue
                self.assertTrue(p["nombre"].strip(" ,") or p["texto"].strip(),
                                f"{vista}: una parada del tabulador no tiene nombre: {p}")
                self.assertFalse(p["nombre"].startswith(","), f"{vista}: nombre accesible vacío: {p}")

    def test_las_listas_se_alcanzan_con_el_tabulador(self):
        """El resumen y el mapa se usan sin ratón: la lista de lo retirable y la de lo más pesado son paradas."""
        self.assertIn("listaEntradas", [p["objeto"] for p in self.r["paradas"]["resumen"]])
        self.assertIn("listaPesados", [p["objeto"] for p in self.r["paradas"]["mapa"]])

    def test_el_tabulador_sigue_el_orden_de_lectura_en_el_resumen(self):
        """La lista y, después, «No actúan». Los dos botones de la fila elegida no son paradas: con el teclado
        son Intro y Suprimir sobre la fila (hasta la ronda 2 iban detrás del pie de la lista)."""
        objetos = [p["objeto"] for p in self.r["paradas"]["resumen"]]
        self.assertLess(objetos.index("listaEntradas"), objetos.index("botonInactivas"))
        self.assertEqual(objetos[-1], "botonInactivas")
        self.assertNotIn("botonSimularElegida", objetos)

    def test_ningun_nombre_se_repite_en_una_vista(self):
        for vista, paradas in self.r["paradas"].items():
            nombres = [p["nombre"] or p["texto"] for p in paradas if (p["nombre"] or p["texto"]).strip()]
            repetidos = {n for n in nombres if nombres.count(n) > 1}
            self.assertEqual(repetidos, set(), f"{vista}: dos controles se anuncian igual")


if __name__ == "__main__":
    unittest.main()
