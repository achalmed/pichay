"""pichay_app/formato.py — cómo se escriben aquí un tamaño y una fecha.

Una sola forma para toda la ventana: los tamaños con coma decimal («1016,0 MB», como los porcentajes del mapa, que
ya la llevaban) y las fechas redactadas («lun 28 dic, 01:26»), no el ISO crudo que da systemd
(«2026-12-28T01:26:28-05:00»). Sin dependencias: solo la biblioteca estándar y `gui_comun.format`.
"""

from __future__ import annotations

from datetime import datetime

from gui_comun.format import format_size

DIAS = ("lun", "mar", "mié", "jue", "vie", "sáb", "dom")
MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")


def tamano(octetos: int | float | None) -> str:
    """Un tamaño legible con coma decimal: 1016,0 MB · 2,1 GB · 512 B."""
    return format_size(octetos).replace(".", ",")


def fecha(iso: str | None, ahora: datetime | None = None) -> str:
    """Una fecha ISO, redactada: «hoy, 01:30», «mañana, 05:00», «lun 28 dic, 01:26» (con el año si no es este).

    Lo que no se entiende como fecha se devuelve tal cual: antes enseñar el dato crudo que inventar uno."""
    if not iso:
        return ""
    try:
        d = datetime.fromisoformat(iso)
    except ValueError:
        return iso
    ahora = ahora or datetime.now(d.tzinfo)
    hora = f"{d:%H:%M}"
    dias = (d.date() - ahora.date()).days
    if dias in (-1, 0, 1):
        return f"{('ayer', 'hoy', 'mañana')[dias + 1]}, {hora}"
    texto = f"{DIAS[d.weekday()]} {d.day} {MESES[d.month - 1]}"
    if d.year != ahora.year:
        texto += f" {d.year}"
    return f"{texto}, {hora}"


def plural(n: int, uno: str, varios: str) -> str:
    return f"{n} {uno if n == 1 else varios}"
