"""pichay_app/services/motor.py — la única puerta de la ventana al programa de terminal.

Por qué la ventana no calcula nada por su cuenta: el motor es Bash y no se puede importar, así que las
dos opciones honestas eran portar a Python las ~400 líneas que deciden qué se borra —la duplicación que
este repo nació para borrar, y encima en la parte peligrosa— o darle al motor un contrato de datos.
Se eligió lo segundo (`lib/datos.sh`): **una implementación, dos presentaciones**. La terminal y la
ventana leen lo mismo y no pueden discrepar, y un cambio de comportamiento se hace una sola vez.

Esta es la excepción declarada al «los servicios portan, no envuelven» de la familia de los studios, y
está acotada: aquí no se interpreta la salida para humanos de nadie; se lee `main.sh datos`, que es JSON
con versión, y se lanza `main.sh limpiar` para escribir. Nada más.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from pichay_app.rutas import PROGRAMA

TIEMPO_LIMITE = 600          # el recuento recorre ~/.cache y /var/lib/snapd: minutos en el peor caso
VERSION_CONTRATO = 1         # «version» de lib/datos.sh; si sube, esta ventana ya no lo entiende


class MotorError(RuntimeError):
    """El programa no pudo dar los datos. Lleva el texto que escribió, para poder enseñarlo."""


@dataclass(frozen=True)
class Entrada:
    """Una fila de ENTRADAS: qué es, cuánto liberaría hoy y, si no actúa, por qué."""

    id: str
    tipo: str
    que: str
    actua: bool
    libera_bytes: int
    elementos: int
    motivo: str | None

    @property
    def pide_root(self) -> bool:
        return self.tipo == "snaps"


@dataclass(frozen=True)
class Unidad:
    """Una de las tres unidades, con lo que de verdad hizo.

    `saltadas` es el dato que no se ve en ningún otro sitio: systemd marca `Result=success` cuando una
    condición no se cumple, así que una corrida perdida y una corrida bien hecha se parecen demasiado.
    """

    nombre: str
    que: str
    calendario: str
    instalada: bool
    habilitada: str
    ultima: str | None
    proxima: str | None
    saltadas: int
    motivo_salto: str
    ambito: str

    @property
    def sana(self) -> bool:
        return self.instalada and self.saltadas == 0


@dataclass(frozen=True)
class Estado:
    """La foto completa: lo que `main.sh estado` cuenta en palabras."""

    generado: str
    libre_bytes: int
    usado_pct: int
    umbral_gb: int
    aviso: dict | None
    entradas: tuple[Entrada, ...] = field(default_factory=tuple)
    unidades: tuple[Unidad, ...] = field(default_factory=tuple)
    total_bytes: int = 0

    @property
    def unidades_enfermas(self) -> tuple[Unidad, ...]:
        """Las que no están instaladas o se saltaron corridas: lo que hay que mirar primero."""
        return tuple(u for u in self.unidades if not u.sana)


def _correr(argumentos: list[str], programa: Path | None = None) -> subprocess.CompletedProcess:
    orden = ["bash", str(programa or PROGRAMA), *argumentos]
    try:
        return subprocess.run(orden, capture_output=True, text=True, timeout=TIEMPO_LIMITE)
    except FileNotFoundError as e:                       # sin bash no hay nada que hacer
        raise MotorError(f"no se pudo ejecutar {orden[0]}: {e}") from e
    except subprocess.TimeoutExpired as e:
        raise MotorError(f"«{' '.join(argumentos)}» tardó más de {TIEMPO_LIMITE} s y se canceló") from e


def leer_estado(programa: Path | None = None, progress_cb=None, cancel_cb=None, message_cb=None, **_) -> Estado:
    """Lee `main.sh datos`. Lanza MotorError si el programa falla o si el contrato no es el esperado.

    Los `*_cb` los inyecta `gui_comun.tareas.funcion` al correr esto en un hilo; se aceptan y se usan los
    que tienen sentido aquí. No hay progreso real que informar —el recorrido lo hace el motor en Bash y no
    dice por dónde va—, así que se avisa del principio y del final y se deja la barra indeterminada.
    """
    if message_cb:
        message_cb("info", "leyendo el disco con el motor de terminal…")
    r = _correr(["datos"], programa)
    if r.returncode != 0:
        raise MotorError((r.stderr or r.stdout or "").strip() or f"«datos» salió {r.returncode}")
    try:
        d = json.loads(r.stdout)
    except json.JSONDecodeError as e:
        raise MotorError(f"«datos» no devolvió JSON: {e}") from e
    if d.get("version") != VERSION_CONTRATO:
        raise MotorError(f"el programa habla la versión {d.get('version')} y esta ventana la {VERSION_CONTRATO}")
    disco = d["disco"]
    return Estado(
        generado=d["generado"],
        libre_bytes=disco["libre_bytes"], usado_pct=disco["usado_pct"],
        umbral_gb=disco["umbral_gb"], aviso=disco["aviso"],
        entradas=tuple(Entrada(**e) for e in d["entradas"]),
        unidades=tuple(Unidad(**u) for u in d["unidades"]),
        total_bytes=d["total_bytes"],
    )


def orden_limpiar(aplicar: bool, solo: str = "") -> list[str]:
    """Los argumentos de la limpieza. Sin `aplicar` simula, que es lo que debe pasar por omisión."""
    argumentos = ["limpiar"]
    if solo:
        argumentos += ["--solo", solo]
    if aplicar:
        argumentos += ["--aplicar", "--si"]
    return argumentos
