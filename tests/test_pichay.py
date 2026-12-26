"""tests/test_pichay.py — pichay: que simule de verdad, que el guardia NUNCA refuse y que la CLI no engañe.

Cada prueba corre el programa con un $HOME temporal y una raíz temporal con `core/env.*` y `core/shell-lib`
copiados, igual que hacen las pruebas de meta/respaldos. Ninguna toca la máquina.

    python3 -m pytest -q tests
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
import tempfile
import unittest
from pathlib import Path

PICHAY = Path(__file__).resolve().parents[1]


def _raiz_real() -> Path:
    """El ancestro que tiene `core/env.sh`: se **busca**, no se cuenta.

    Contar carpetas hacia arriba (`parents[2]`) ata las pruebas a dónde esté hoy el repo: en un worktree,
    en una copia o si el repo cambia de sitio, la cuenta apunta a una carpeta sin `core/` y todas mueren
    buscando un `env.sh` que no existe. Lo encontró la sesión de Waqaychay el 2026-12-07, en su repo, al
    poder correr por fin las pruebas sin pytest; aquí estaba el mismo error esperando.
    """
    d = PICHAY
    while d != d.parent and not (d / "core" / "env.sh").is_file():
        d = d.parent
    if not (d / "core" / "env.sh").is_file():
        raise RuntimeError("no encuentro core/env.sh subiendo desde " + str(PICHAY))
    return d


RAIZ_REAL = _raiz_real()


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
        self.tmp = Path(tempfile.mkdtemp(prefix="pichay-prueba-"))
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
        # «cache-usuario» solo retira lo que lleva más de 14 días sin tocarse: recién creado no cuenta
        hace_un_mes = time.time() - 30 * 86400
        os.utime(self.cache / "viejo.bin", (hace_un_mes, hace_un_mes))
        os.utime(self.cache, (hace_un_mes, hace_un_mes))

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
        return subprocess.run(["bash", str(PICHAY / "main.sh"), *args],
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
        self.assertFalse((self.casa / ".config" / "systemd" / "user" / "pichay-limpiar.timer").exists())
        self.assertIn("simulación", r.stdout)
        self.assertNotRegex(r.stdout, r"@[A-Z_]+@", "una plantilla quedó con un hueco sin rellenar")

    def test_la_pasada_diaria_solo_toca_las_pruebas(self):
        """El timer diario retira los restos viejos y deja los de hoy y las demás cachés."""
        unidad = (PICHAY / "systemd/pichay-pruebas.service.in").read_text()
        orden = re.search(r"main\.sh (limpiar .*--solo.*)", unidad).group(1).split()
        viejo, nuevo = (self.casa / ".cache/pytest" / n for n in ("vieja", "nueva"))
        otra = self.casa / ".cache/otra"
        for c in (viejo, nuevo, otra):
            c.mkdir(parents=True); (c / "a").write_text("x")
        for c in (viejo, otra):
            os.utime(c, (time.time() - 30 * 86400,) * 2)
        r = self.correr(*orden)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual([c.exists() for c in (viejo, nuevo, otra)], [False, True, True])

    # --- que la CLI no engañe ------------------------------------------------
    def test_aplicar_no_vale_con_los_que_solo_leen(self):
        for sub in ("estado", "avisar"):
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
        self.assertIn("Uso: pichay", r.stdout)

    def test_argumento_desconocido_sale_2(self):
        self.assertEqual(self.correr("--no-existe").returncode, 2)

    # --- que el guardia refuse ------------------------------------------------
    def test_nunca_protege_en_los_dos_sentidos(self):
        """El guardia debe refusar lo que está dentro de una carpeta protegida y lo que contiene una."""
        guion = f"""
        set -euo pipefail
        source "{PICHAY}/config.sh"
        source "{PICHAY}/lib/logger.sh"
        source "{PICHAY}/lib/entradas.sh"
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
        guion = f'source "{PICHAY}/lib/snaps.sh"; snaps_viejos -'
        r = subprocess.run(["bash", "-c", guion], input=salida, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.stdout.split(), ["core22", "1500", "firefox", "4900"], r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()


class BleachBit(unittest.TestCase):
    """Las dos trampas de BleachBit, que vienen heredadas de script_limpiar_caches."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="pichay-bleach-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def test_no_se_le_pregunta_sin_su_ini(self):
        """`bleachbit --preview` no borra nada, pero CREA su bleachbit.ini si no existe.

        Es la misma trampa que flatpak con su instalación: una simulación no debe escribir. Por eso la
        entrada exige que el .ini ya esté. Con un HOME temporal no está, así que la entrada se salta.
        """
        casa = self.tmp / "casa"
        (casa / ".config").mkdir(parents=True)
        guion = (f'source "{PICHAY}/config.sh"; source "{PICHAY}/lib/logger.sh"; '
                 f'source "{PICHAY}/lib/entradas.sh"; '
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
                guion = (f'source "{PICHAY}/config.sh"; source "{PICHAY}/lib/logger.sh"; '
                         f'source "{PICHAY}/lib/entradas.sh"; bleachbit_cifras thumbnails.cache')
                env = {k: v for k, v in os.environ.items() if not k.startswith(("XDG_", "LOG_FILE"))}
                env.update({"HOME": str(casa), "DOCS_ROOT": str(RAIZ_REAL),
                            "PATH": f"{falso}:{env['PATH']}", "LC_ALL": "C.UTF-8"})
                r = subprocess.run(["bash", "-c", guion], env=env, capture_output=True, text=True, timeout=60)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(r.stdout.split(), [str(esperado), "3041"], r.stdout + r.stderr)


class UmbralesYExclusiones(unittest.TestCase):
    """De punta a punta sobre una casa falsa: los umbrales deciden y lo protegido no se toca.

    Viene de script_limpiar_caches (test_limpiar_caches_umbrales_y_exclusiones) y es la prueba que
    de verdad ejercita el motor: que `limpiar` sin --aplicar no escriba, y que con --aplicar --si deje
    exactamente lo que está bajo un umbral o en NUNCA.

    El programa mide bloques en disco, no tamaño aparente, así que lo que tiene que pasar (o no pasar)
    un umbral de tamaño se reserva con posix_fallocate: bloques de verdad, en milisegundos y sin
    escribir datos. Donde el tamaño no decide basta un archivo disperso (truncate), que no gasta disco.
    """

    def test_umbrales_y_exclusiones(self):
        tmp = Path(tempfile.mkdtemp(prefix="pichay-umbrales-"))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        casa = tmp / "casa"
        claude = casa / ".config" / "Claude"
        zen = casa / ".var" / "app" / "app.zen_browser.zen" / "cache"
        for d in (claude / "vm_bundles", claude / "Cache", claude / "Code Cache", claude / "logs",
                  claude / "Partitions" / "sesion", claude / "claude-code", casa / ".cache" / "viejo",
                  casa / ".cache" / "de hoy", casa / ".local" / "share" / "Trash" / "files",
                  casa / ".local" / "share" / "Trash" / "info", casa / "Pictures",
                  casa / ".claude" / "projects", zen):
            d.mkdir(parents=True, exist_ok=True)

        def archivo(ruta: Path, mb: int, dias: int = 0, *, reservado: bool = False):
            with open(ruta, "wb") as f:
                if reservado:
                    os.posix_fallocate(f.fileno(), 0, mb * 1024 * 1024)
                else:
                    f.truncate(mb * 1024 * 1024)
            if dias:
                edad = os.path.getmtime(ruta) - dias * 86400
                os.utime(ruta, (edad, edad))

        archivo(claude / "vm_bundles" / "imagen.qcow2", 201, reservado=True)   # sobre el mínimo de 200 MB
        archivo(claude / "Cache" / "data_1", 101, reservado=True)              # sobre el mínimo de 100 MB
        archivo(claude / "Code Cache" / "js", 50, reservado=True)              # BAJO el mínimo: sobrevive
        archivo(zen / "entries", 101, reservado=True)                          # sobre el mínimo de 100 MB
        archivo(claude / "logs" / "viejo.log", 5, dias=30)
        archivo(claude / "logs" / "de-hoy.log", 1)                 # menos de 7 días: sobrevive
        for version, dias in (("2.1.1", 40), ("2.1.2", 20), ("2.1.330", 0)):
            (claude / "claude-code" / version).mkdir(exist_ok=True)
            archivo(claude / "claude-code" / version / "bundle", 70, reservado=True)
            if dias:
                edad = os.path.getmtime(claude / "claude-code" / version) - dias * 86400
                os.utime(claude / "claude-code" / version, (edad, edad))
        archivo(casa / ".cache" / "viejo" / "modelo.bin", 80)
        os.utime(casa / ".cache" / "viejo", (os.path.getmtime(casa / ".cache" / "viejo") - 20 * 86400,) * 2)
        archivo(casa / ".cache" / "de hoy" / "x", 10)               # menos de 14 días: sobrevive
        papelera = casa / ".local" / "share" / "Trash"
        archivo(papelera / "files" / "informe viejo.pdf", 30)
        (papelera / "info" / "informe viejo.pdf.trashinfo").write_text("[Trash Info]\n")
        viejo_info = papelera / "info" / "informe viejo.pdf.trashinfo"
        os.utime(viejo_info, (os.path.getmtime(viejo_info) - 60 * 86400,) * 2)
        archivo(papelera / "files" / "reciente.pdf", 7)
        (papelera / "info" / "reciente.pdf.trashinfo").write_text("[Trash Info]\n")
        archivo(casa / "Pictures" / "album.tar", 500)               # protegida: ni se mira
        (claude / "Partitions" / "sesion" / "cookies").write_text("sesion\n")     # protegida
        (casa / ".claude" / "projects" / "una.jsonl").write_text("historial\n")   # protegida

        env = {k: v for k, v in os.environ.items() if not k.startswith(("XDG_", "LOG_FILE"))}
        env.update({"HOME": str(casa), "TERM": "dumb", "NO_COLOR": "1", "LC_ALL": "C.UTF-8",
                    "PYTHONDONTWRITEBYTECODE": "1"})
        main = str(PICHAY / "main.sh")

        antes = foto(casa)
        simulada = subprocess.run(["bash", main, "limpiar"], env=env, capture_output=True, text=True, timeout=240)
        self.assertEqual(simulada.returncode, 0, simulada.stderr)
        self.assertEqual(foto(casa), antes, "la simulación escribió en la casa falsa")

        aplicada = subprocess.run(["bash", main, "limpiar", "--aplicar", "--si"], env=env,
                                  capture_output=True, text=True, timeout=300)
        self.assertEqual(aplicada.returncode, 0, aplicada.stderr)
        quedan = {str(p.relative_to(casa)) for p in casa.rglob("*") if p.is_file()}
        self.assertEqual(quedan, {
            ".config/Claude/Code Cache/js",                 # bajo el mínimo de tamaño
            ".config/Claude/logs/de-hoy.log",               # bajo el mínimo de edad
            ".config/Claude/claude-code/2.1.330/bundle",    # la versión más nueva se guarda
            ".cache/de hoy/x",                              # bajo el mínimo de edad
            ".local/share/Trash/files/reciente.pdf",        # bajo los días de gracia
            ".local/share/Trash/info/reciente.pdf.trashinfo",
            "Pictures/album.tar",                           # protegida en NUNCA
            ".config/Claude/Partitions/sesion/cookies",
            ".claude/projects/una.jsonl",
        })
        # reservó ~680 MB de bloques de verdad: se los lleva, que el disco es el motivo de este programa
        shutil.rmtree(casa, ignore_errors=True)


class AyudanteRoot(unittest.TestCase):
    """El ayudante de `sbin/` duplica a propósito la detección de `lib/snaps.sh`, y eso hay que vigilarlo.

    Es autónomo porque root no debe ejecutar código de una carpeta del usuario, así que lleva su propio `awk`
    en vez de cargar la librería. El precio es que las dos pueden divergir sin que nada falle: el programa
    diría «616 MB en una revisión» y root borraría otra cosa, o ninguna. Esta prueba las enfrenta a la misma
    entrada. No necesita snapd ni root: les da una salida de `snap list --all` escrita a mano.
    """

    SALIDA = (
        "Name           Version  Rev   Tracking       Publisher   Notes\n"
        "bare           1.0      5     latest/stable  canonical   base\n"
        "core22         2026     1612  latest/stable  canonical   base\n"
        "core22         2025     1500  latest/stable  canonical   base,disabled\n"
        "firefox        140      5000  latest/stable  mozilla     -\n"
        "firefox        139      4900  latest/stable  mozilla     disabled\n"
        "gnome-46-2404  1.0      178   latest/stable  canonical   -\n"
        "gnome-46-2404  1.0      177   latest/stable  canonical   disabled,base\n"
    )
    ESPERADO = ["core22 1500", "firefox 4900", "gnome-46-2404 177"]

    def _awk_del_ayudante(self) -> str:
        """El `awk` tal cual está escrito en sbin/pichay-snaps: se lee del archivo, no se copia aquí.

        Copiarlo sería crear una tercera versión del mismo criterio, que es justo lo que esta prueba vigila.
        """
        texto = (PICHAY / "sbin" / "pichay-snaps").read_text(encoding="utf-8")
        linea = next(l for l in texto.split("\n") if "snap list --all" in l and "awk" in l)
        trozo = linea.split("awk", 1)[1]
        return trozo[trozo.index("'") + 1:trozo.rindex("'")]        # el programa, entre sus comillas

    def test_las_dos_detecciones_coinciden(self):
        r = subprocess.run(["awk", self._awk_del_ayudante()], input=self.SALIDA,
                           capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        del_ayudante = [l for l in r.stdout.split("\n") if l.strip()]

        guion = f'source "{PICHAY}/lib/snaps.sh"; snaps_viejos -'
        r = subprocess.run(["bash", "-c", guion], input=self.SALIDA, capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        del_programa = [l for l in r.stdout.split("\n") if l.strip()]

        self.assertEqual(del_ayudante, self.ESPERADO, "el awk de sbin/pichay-snaps cambió de criterio")
        self.assertEqual(del_programa, self.ESPERADO, "lib/snaps.sh cambió de criterio")
        self.assertEqual(del_ayudante, del_programa, "el ayudante root y el programa ya no ven lo mismo")

    def test_distingue_disabled_de_una_palabra_que_lo_contenga(self):
        """«disabled» va en la columna Notes y puede ir acompañada; «xdisabledy» no cuenta."""
        salida = ("Name  Version  Rev  Tracking  Publisher  Notes\n"
                  "uno   1        10   latest    x          notdisabledhere\n"
                  "dos   1        20   latest    x          base,disabled\n")
        guion = f'source "{PICHAY}/lib/snaps.sh"; snaps_viejos -'
        r = subprocess.run(["bash", "-c", guion], input=salida, capture_output=True, text=True, timeout=30)
        self.assertEqual(r.stdout.split(), ["dos", "20"], r.stdout + r.stderr)
