"""tests/test_formato.py — cómo se escriben un tamaño y una fecha en la ventana.

systemd da «2026-12-28T01:26:28-05:00»; la ventana lo enseñaba tal cual. Aquí se comprueba la forma redactada.
"""

from __future__ import annotations

import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "studio"))

try:
    from pichay_app import formato
except ImportError as e:                       # sin gui_comun en este intérprete, la ventana tampoco corre aquí
    formato = None
    MOTIVO = str(e)

LIMA = timezone(timedelta(hours=-5))
AHORA = datetime(2026, 12, 24, 10, 0, tzinfo=LIMA)


@unittest.skipIf(formato is None, "gui_comun no está en este intérprete")
class Formato(unittest.TestCase):
    def test_el_tamano_lleva_coma_decimal(self):
        self.assertEqual(formato.tamano(1016 * 2**20), "1016,0 MB")
        self.assertNotIn(".", formato.tamano(int(2.1 * 2**30)))

    def test_hoy_ayer_y_manana_se_dicen_asi(self):
        self.assertEqual(formato.fecha("2026-12-24T01:30:00-05:00", AHORA), "hoy, 01:30")
        self.assertEqual(formato.fecha("2026-12-25T05:00:00-05:00", AHORA), "mañana, 05:00")
        self.assertEqual(formato.fecha("2026-12-23T23:59:00-05:00", AHORA), "ayer, 23:59")

    def test_otra_fecha_lleva_dia_de_la_semana_y_mes(self):
        self.assertEqual(formato.fecha("2026-12-28T01:26:28-05:00", AHORA), "lun 28 dic, 01:26")

    def test_otro_ano_se_dice(self):
        self.assertEqual(formato.fecha("2027-01-04T05:00:00-05:00", AHORA), "lun 4 ene 2027, 05:00")

    def test_sin_fecha_no_se_inventa(self):
        self.assertEqual(formato.fecha(None), "")
        self.assertEqual(formato.fecha(""), "")
        self.assertEqual(formato.fecha("n/a"), "n/a")

    def test_el_plural(self):
        self.assertEqual(formato.plural(1, "corrida", "corridas"), "1 corrida")
        self.assertEqual(formato.plural(2, "corrida", "corridas"), "2 corridas")


if __name__ == "__main__":
    unittest.main()
