#!/usr/bin/env bash
# =============================================================================
#  lib/unidades.sh — Qué hacen de verdad los tres timers: instalado, último, próximo y lo que se SALTÓ
# =============================================================================
#
#  Esto existe por un hallazgo del 2026-12-07: `script_snaps_viejos` tenía su plantilla de timer desde el
#  10 de noviembre y **nunca llegó a instalarse**; `systemctl list-timers` devolvía cero y había 616 MB
#  acumulados. El mismo día apareció el gemelo en los respaldos: `integridad-manifiesto` se saltó la
#  corrida del 1 de diciembre porque el SSD no estaba conectado, systemd la marcó `Result=success` y el
#  manifiesto de ese mes no existe ni va a existir hasta enero.
#
#  El patrón es siempre el mismo: la herramienta existe, el autor cree que corre, y nadie lo comprueba.
#  Una unidad que no se instaló y una que se saltó su única ventana del mes **se ven igual** en el sitio
#  donde uno mira: ninguna de las dos aparece como fallo. Por eso aquí se miran tres cosas distintas:
#    · si el archivo de la unidad existe (instalada o no),
#    · cuándo corrió por última vez y cuándo le toca (systemctl),
#    · cuántas veces NO corrió por una condición sin cumplir, leído del journal.
#
#  Solo lee. Nada de lo que hay aquí escribe ni en el disco ni en systemd.
# =============================================================================

VENTANA_JOURNAL="${VENTANA_JOURNAL:-90 days ago}"   # cuánto atrás se buscan las corridas saltadas

# --- unidad_saltadas() -----------------------------------------------------
# Arguments: $1 nombre de la unidad (sin sufijo). Output: cuántas veces el servicio NO arrancó por una
# condición sin cumplir, y el motivo de la última. Formato: «N<TAB>motivo» («0<TAB>» si ninguna).
# El journal del sistema necesita permiso; si no lo hay, se devuelve 0 y se dice en el motivo.
unidad_saltadas() {
    local unidad="$1" ambito=() diario lineas n motivo
    if del_sistema "${unidad}.service"; then ambito=(); else ambito=(--user); fi
    # el journal del sistema pide permiso; sin él no es un fallo, es un dato que falta
    if ! diario="$(journalctl "${ambito[@]}" -u "${unidad}.service" --since "$VENTANA_JOURNAL" --no-pager 2>/dev/null)"; then
        printf '0\tno se pudo leer el journal\n'; return 0
    fi
    # grep sin coincidencias sale 1, que aquí no es error: con `set -e` hay que neutralizarlo
    lineas="$(printf '%s\n' "$diario" | grep 'unmet condition' || true)"
    n="$(printf '%s' "$lineas" | grep -c . || true)"
    motivo=""
    if [ "${n:-0}" -gt 0 ]; then
        # «… skipped, unmet condition check ConditionPathIsMountPoint=/run/media/…»: se queda la condición
        motivo="$(printf '%s\n' "$lineas" | tail -1 | sed 's/.*unmet condition check //')"
    fi
    printf '%s\t%s\n' "${n:-0}" "$motivo"
    return 0
}

# --- unidad_estado() -------------------------------------------------------
# Arguments: $1 nombre de la unidad (sin sufijo), $2 sufijo (timer|service), $3 calendario declarado.
# Deja el resultado en las U_*; devuelve 0 siempre (una unidad sin instalar no es un error, es un dato).
#   U_NOMBRE U_CALENDARIO   lo declarado
#   U_INSTALADA            sí/no: existe su archivo
#   U_HABILITADA           enabled/disabled/static/desconocido
#   U_ULTIMA U_PROXIMA     ISO 8601 o «-»
#   U_SALTADAS U_MOTIVO    corridas que no ocurrieron por una condición, y la última razón
unidad_estado() {
    local unidad="$1" sufijo="$2" completo
    completo="${unidad}.${sufijo}"
    U_NOMBRE="$completo"; U_CALENDARIO="${3:--}"
    U_INSTALADA=no; U_HABILITADA=desconocido; U_ULTIMA="-"; U_PROXIMA="-"; U_SALTADAS=0; U_MOTIVO=""

    [ -f "$(ruta_unidad "$completo")" ] || return 0
    U_INSTALADA=sí
    U_HABILITADA="$(ambito_de "$completo" is-enabled "$completo" 2>/dev/null || echo desconocido)"
    # `show --value` devuelve la fecha como la escribe systemd («Mon 2026-12-14 00:02:34 -05»), no
    # microsegundos: se normaliza a ISO 8601 para que la ventana no tenga que adivinar el formato.
    local ult pro
    ult="$(ambito_de "$completo" show "$completo" -p LastTriggerUSec --value 2>/dev/null || true)"
    pro="$(ambito_de "$completo" show "$completo" -p NextElapseUSecRealtime --value 2>/dev/null || true)"
    [ -n "$ult" ] && [ "$ult" != 0 ] && U_ULTIMA="$(date -Iseconds -d "$ult" 2>/dev/null || echo "$ult")"
    [ -n "$pro" ] && [ "$pro" != 0 ] && U_PROXIMA="$(date -Iseconds -d "$pro" 2>/dev/null || echo "$pro")"
    IFS=$'\t' read -r U_SALTADAS U_MOTIVO < <(unidad_saltadas "$unidad")
    return 0
}

# --- unidades_declaradas() -------------------------------------------------
# Output: «unidad<TAB>sufijo<TAB>calendario<TAB>qué hace» por línea, las cuatro de este programa.
unidades_declaradas() {
    printf '%s\t%s\t%s\t%s\n' \
        "${UNIDAD_LIMPIAR}" timer "${CALENDARIO_LIMPIAR}" "retira las entradas de la carpeta de inicio" \
        "${UNIDAD_PRUEBAS}" timer "${CALENDARIO_PRUEBAS}" "retira los restos de las corridas de pruebas" \
        "${UNIDAD_AVISO}"   timer "${CALENDARIO_AVISO}"   "mira el espacio libre y avisa; solo lee" \
        "${UNIDAD_SNAPS}"   timer "${CALENDARIO_SNAPS}"   "retira las revisiones viejas de los snaps (root)"
}
