#!/usr/bin/env bash
# =============================================================================
#  lib/snaps.sh — Las revisiones viejas de los snaps, como una entrada más
# =============================================================================
#
#  Antes esto era una suite entera (script_snaps_viejos: main, config, cli,
#  logger, validator, servicio y su lib). Hacía lo mismo que limpiar_caches
#  —retirar lo regenerable que vuelve a crecer— y solo se diferenciaba en el
#  permiso: /var/lib/snapd/snaps es del sistema. Ahora es el tipo «snaps» de
#  ENTRADAS, y lo que queda aquí es solo cómo se encuentran y cuánto ocupan;
#  retirarlas lo hace retirar_entrada() con sbin/qullqa-snaps, como root.
#
#  snapd guarda, de cada snap, la revisión en uso y la anterior (refresh.retain,
#  mínimo 2): la anterior queda «disabled» y vuelve a aparecer con cada
#  actualización. Por eso no tiene umbral de antigüedad: una revisión
#  deshabilitada ya no la usa nadie, tenga la edad que tenga.
# =============================================================================

# --- snaps_viejos() --------------------------------------------------------
# Output: «nombre revisión» por línea (nada si no hay). Con «-» como primer
# argumento lee de stdin la salida de `snap list --all`, para probarlo sin snapd.
snaps_viejos() {
    if [ "${1:-}" = - ]; then cat; else snap list --all 2>/dev/null; fi \
        | awk 'NR > 1 && $NF ~ /(^|,)disabled(,|$)/ { print $1, $3 }'
}

# --- snaps_viejos_rutas() --------------------------------------------------
# Arguments: $1 carpeta de los .snap (CARPETA_SNAPS). Output: la ruta de cada
# revisión vieja, una por línea; así entra en el motor común de ENTRADAS, que
# trabaja con rutas y ya sabe sumar sus tamaños (bytes_de_lista).
snaps_viejos_rutas() {
    local carpeta="$1" nombre rev archivo
    while read -r nombre rev; do
        [ -n "$nombre" ] || continue
        archivo="${carpeta}/${nombre}_${rev}.snap"
        [ -e "$archivo" ] && printf '%s\n' "$archivo"
    done < <(snaps_viejos)
    return 0
}
