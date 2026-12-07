"""tests/test_qullqa.py — qullqa: que simule de verdad, que el guardia NUNCA refuse y que la CLI no engañe.

Cada prueba corre el programa con un $HOME temporal y una raíz temporal con `core/env.*` y `core/shell-lib`
copiados, igual que hacen las pruebas de meta/respaldos. Ninguna toca la máquina.

    python3 -m pytest -q tests
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

QULLQA = Path(__file__).resolve().parents[1]
RAIZ_REAL = QULLQA.parent


def foto(raiz: Path) -> dict[str, tuple]:
    """Tamaño y mtime de todo lo que cuelga de `raiz`, para comparar antes y después."""
    out = {}
    for d, dirs, files in os.walk(raiz):
        for n in dirs + files:
            p = Path(d) / n
            st = os.lstat(p)
            out[str(p.relative_to(raiz))] = (st.st_size if not p.is_dir() else 0, st.st_mtime_ns)
    return out


class Qullqa(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="qullqa-prueba-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.casa = self.tmp / "home"
        self.raiz = self.casa / "Documents"
        (self.raiz / "core").mkdir(parents=True)
        for f in ("env.sh", "env.py"):
            shutil.copy2(RAIZ_REAL / "core" / f, self.raiz / "core" / f)
        shutil.copytree(RAIZ_REAL / "core" / "shell-lib", self.raiz / "core" / "shell-lib")
        # una caché con algo dentro, para que haya qué retirar
        self.cache = self.casa / ".cache" / "basura"
        self.cache.mkdir(parents=True)
        (self.cache / "viejo.bin").write_bytes(b"x" * 4096)

    def correr(self, *args: str) -> subprocess.CompletedProcess:
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(self.casa),
            "DOCS_ROOT": str(self.raiz),
            "XDG_CACHE_HOME": str(self.casa / ".cache"),
            "XDG_CONFIG_HOME": str(self.casa / ".config"),
            "XDG_DATA_HOME": str(self.casa / ".local" / "share"),
            "MUSIC_DIR": str(self.casa / "Music"),
            "TEMPLATES_DIR": str(self.casa / "Templates"),
            "DESCARGAS_DIR": str(self.casa / "Downloads"),
            "LANG": "C.UTF-8",
            "NO_COLOR": "1",
        }
        return subprocess.run(["bash", str(QULLQA / "main.sh"), *args],
                              capture_output=True, text=True, env=env, timeout=240)

    # --- que simule de verdad ------------------------------------------------
    def test_limpiar_sin_aplicar_no_escribe_nada(self):
        antes = foto(self.tmp)
        r = self.correr("limpiar")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(foto(self.tmp), antes, "la simulación tocó algo")
        self.assertIn("simulación", r.stdout)

    def test_estado_solo_lee(self):
        antes = foto(self.tmp)
        r = self.correr("estado")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(foto(self.tmp), antes, "«estado» escribió algo")

    def test_instalar_sin_aplicar_no_pone_unidades(self):
        r = self.correr("instalar")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse((self.casa / ".config" / "systemd" / "user" / "qullqa-limpiar.timer").exists())
        self.assertIn("simulación", r.stdout)

    # --- que la CLI no engañe ------------------------------------------------
    def test_aplicar_no_vale_con_los_que_solo_leen(self):
        for sub in ("estado", "avisar", "apps"):
            with self.subTest(sub=sub):
                r = self.correr(sub, "--aplicar")
                self.assertEqual(r.returncode, 2, f"{sub} --aplicar debería salir 2")

    def test_solo_con_id_inexistente_sale_2(self):
        """Si solo avisara, el timer saldría 0 sin haber limpiado: la forma de no enterarse."""
        r = self.correr("limpiar", "--solo", "no-existe-esta-entrada")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)

    def test_solo_deja_una_sola_entrada(self):
        r = self.correr("limpiar", "--solo", "cache-usuario")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("cache-usuario", r.stdout)
        self.assertNotIn("papelera", r.stdout)

    def test_sin_subcomando_sale_2_con_la_ayuda(self):
        r = self.correr()
        self.assertEqual(r.returncode, 2)
        self.assertIn("Uso: qullqa", r.stdout)

    def test_argumento_desconocido_sale_2(self):
        self.assertEqual(self.correr("--no-existe").returncode, 2)

    # --- que el guardia refuse ------------------------------------------------
    def test_nunca_protege_en_los_dos_sentidos(self):
        """El guardia debe refusar lo que está dentro de una carpeta protegida y lo que contiene una."""
        guion = f"""
        set -euo pipefail
        source "{QULLQA}/config.sh"
        source "{QULLQA}/lib/logger.sh"
        source "{QULLQA}/lib/entradas.sh"
        NUNCA=("$HOME/protegida")
        protegida "$HOME/protegida/dentro" && echo DENTRO_OK
        protegida "$HOME"                  && echo CONTIENE_OK
        protegida "$HOME/otra"             || echo AJENA_LIBRE
        """
        r = subprocess.run(["bash", "-c", guion], capture_output=True, text=True,
                           env={**os.environ, "HOME": str(self.casa), "DOCS_ROOT": str(self.raiz),
                                "NO_COLOR": "1"}, timeout=60)
        self.assertIn("DENTRO_OK", r.stdout, r.stdout + r.stderr)
        self.assertIn("CONTIENE_OK", r.stdout, r.stdout + r.stderr)
        self.assertIn("AJENA_LIBRE", r.stdout, r.stdout + r.stderr)

    # --- que los snaps se lean bien ------------------------------------------
    def test_snaps_viejos_lee_la_columna_notes(self):
        """Una revisión vieja es la que tiene «disabled» en Notes, sola o con otras."""
        salida = (
            "Name      Version  Rev   Tracking  Publisher  Notes\n"
            "core22    2026     1612  latest    canonical  base\n"
            "core22    2025     1500  latest    canonical  base,disabled\n"
            "firefox   140      5000  latest    mozilla    -\n"
            "firefox   139      4900  latest    mozilla    disabled\n"
        )
        guion = f'source "{QULLQA}/lib/snaps.sh"; snaps_viejos -'
        r = subprocess.run(["bash", "-c", guion], input=salida, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.stdout.split(), ["core22", "1500", "firefox", "4900"], r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()


class BleachBit(unittest.TestCase):
    """Las dos trampas de BleachBit, que vienen heredadas de script_limpiar_caches."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="qullqa-bleach-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def test_no_se_le_pregunta_sin_su_ini(self):
        """`bleachbit --preview` no borra nada, pero CREA su bleachbit.ini si no existe.

        Es la misma trampa que flatpak con su instalación: una simulación no debe escribir. Por eso la
        entrada exige que el .ini ya esté. Con un HOME temporal no está, así que la entrada se salta.
        """
        casa = self.tmp / "casa"
        (casa / ".config").mkdir(parents=True)
        guion = (f'source "{QULLQA}/config.sh"; source "{QULLQA}/lib/logger.sh"; '
                 f'source "{QULLQA}/lib/entradas.sh"; '
                 'bleachbit_disponible && echo DISPONIBLE || echo NO_DISPONIBLE')
        env = {k: v for k, v in os.environ.items() if not k.startswith(("XDG_", "LOG_FILE"))}
        env.update({"HOME": str(casa), "DOCS_ROOT": str(RAIZ_REAL), "LC_ALL": "C.UTF-8", "NO_COLOR": "1"})
        r = subprocess.run(["bash", "-c", guion], env=env, capture_output=True, text=True, timeout=60)
        self.assertIn("NO_DISPONIBLE", r.stdout, r.stdout + r.stderr)
        self.assertFalse((casa / ".config" / "bleachbit").exists(), "se le preguntó y escribió su .ini")

    def test_convierte_sus_unidades_a_bytes(self):
        """Sus cifras llegan con la unidad en el texto: decimales por omisión, IEC si se configuran."""
        casos = [("552.5MB", 552_500_000), ("1.5GiB", 1_610_612_736), ("4.1kB", 4_100), ("0B", 0)]
        for tamano, esperado in casos:
            with self.subTest(tamano=tamano):
                casa = self.tmp / f"casa-{tamano}"
                (casa / ".config" / "bleachbit").mkdir(parents=True)
                (casa / ".config" / "bleachbit" / "bleachbit.ini").write_text("[bleachbit]\n", encoding="utf-8")
                falso = self.tmp / f"bin-{tamano}"
                falso.mkdir()
                (falso / "bleachbit").write_text(
                    "#!/bin/sh\n"
                    f'echo "Disk space to be recovered: {tamano}"\n'
                    'echo "Files to be deleted: 3041"\n', encoding="utf-8")
                (falso / "bleachbit").chmod(0o755)
                guion = (f'source "{QULLQA}/config.sh"; source "{QULLQA}/lib/logger.sh"; '
                         f'source "{QULLQA}/lib/entradas.sh"; bleachbit_cifras thumbnails.cache')
                env = {k: v for k, v in os.environ.items() if not k.startswith(("XDG_", "LOG_FILE"))}
                env.update({"HOME": str(casa), "DOCS_ROOT": str(RAIZ_REAL),
                            "PATH": f"{falso}:{env['PATH']}", "LC_ALL": "C.UTF-8"})
                r = subprocess.run(["bash", "-c", guion], env=env, capture_output=True, text=True, timeout=60)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(r.stdout.split(), [str(esperado), "3041"], r.stdout + r.stderr)
