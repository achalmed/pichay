#!/usr/bin/env bash
# =============================================================================
#  lib/vigia.sh — El vigía: lo común a los dos recursos, y el disco
# =============================================================================
#
#  Antes esto estaba escrito dos veces: script_alerta_ram vigilaba la RAM y
#  script_limpiar_caches (lib/aviso.sh) vigilaba el disco, cada uno con su
#  propio sonar(), su notificar() y su elegir_nivel(). Su comentario lo decía:
#  «Mismo trato que script_alerta_ram le da a la RAM». Ahora es uno.
#
#  Lo que sigue siendo distinto, y por qué:
#    · La RAM se llena en segundos, así que se mira cada INTERVALO_RAM s y el
#      vigía tiene que estar despierto (servicio residente, lib/vigia_ram.sh).
#    · El disco se llena en horas: basta mirarlo cada INTERVALO_DISCO s. Antes
#      eso pedía un timer aparte; como el vigía ya está despierto por la RAM,
#      lo mira en su propio bucle y ese timer desapareció.
#    · El aviso de disco no guarda estado entre miradas: su notificación lleva
#      id fijo (NOTIF_ID_DISCO) y cada aviso reemplaza al anterior.
# =============================================================================

# Nivel elegido por elegir_nivel_ram() / elegir_nivel_disco()
NIVEL_DESDE=0; NIVEL_SONIDO=""; NIVEL_URGENCIA=""; NIVEL_REPETIR=0; NIVEL_ACCION="-"

# =============================================================================
#  Común a los dos recursos
# =============================================================================

# --- sonar() ---------------------------------------------------------------
# Arguments: $1 archivo en DIR_SONIDOS («-» para no sonar), $2 volumen % (por
# omisión VOLUMEN), $3 veces seguidas (por omisión 1).
# paplay usa 0–65536 = 0–100 %; no toca el volumen del sistema. En segundo plano
# para no frenar ni la medición ni el aviso.
sonar() {
    local archivo="${DIR_SONIDOS}/$1" vol=$(( ${2:-$VOLUMEN} * 65536 / 100 )) veces="${3:-1}" i
    [ "$1" != - ] || return 0
    [ -f "$archivo" ] || return 0
    command -v paplay &>/dev/null || return 0
    (
        for (( i = 0; i < veces; i++ )); do
            paplay --volume="$vol" "$archivo"
        done
    ) &>/dev/null &
    return 0
}

# --- notificar() -----------------------------------------------------------
# Arguments: $1 id a reemplazar (0 = nueva), $2 urgencia, $3 icono, $4 título,
# $5 cuerpo. Outputs: el id, para reemplazarla la próxima vez en vez de apilar
# otra. Sin sesión gráfica falla en silencio y devuelve 0.
notificar() {
    local duracion=()
    command -v notify-send &>/dev/null || { echo 0; return 0; }
    [ "$2" = normal ] && duracion=(-t "${NOTIF_DURACION_MS}")
    notify-send -p -r "$1" -a "${NOMBRE_APP}" -u "$2" "${duracion[@]}" -i "$3" "$4" "$5" 2>/dev/null || echo 0
}

# =============================================================================
#  El disco
# =============================================================================

# --- libre_bytes() ---------------------------------------------------------
# Output: bytes libres en el sistema de archivos donde vive la carpeta de inicio.
libre_bytes() {
    df -B1 --output=avail -- "$HOME" 2>/dev/null | awk 'NR == 2 { print $1 }' || echo 0
}

# --- usado_pct() -----------------------------------------------------------
usado_pct() {
    df --output=pcent -- "$HOME" 2>/dev/null | awk 'NR == 2 { gsub(/[^0-9]/, "", $1); print $1 }' || echo 0
}

# --- elegir_nivel_disco() --------------------------------------------------
# Arguments: $1 GB libres. Fija NIVEL_* con el primer nivel cuyo umbral se alcanza
# (NIVELES_DISCO va de más grave a menos). Returns: 1 si queda más espacio que
# UMBRAL_LIBRE_GB (nada que avisar).
elegir_nivel_disco() {
    local libre_gb="$1" nivel desde
    for nivel in "${NIVELES_DISCO[@]}"; do
        IFS='|' read -r desde NIVEL_SONIDO NIVEL_URGENCIA <<<"$nivel"
        if [ "$libre_gb" -le "$desde" ]; then
            NIVEL_DESDE="$desde"
            return 0
        fi
    done
    return 1
}

# --- avisar_disco() --------------------------------------------------------
# Mira el espacio libre y, si está bajo el umbral, lo hace visible. Solo lee:
# nunca borra ni escribe nada. Lo llama el bucle del vigía y el subcomando «avisar».
avisar_disco() {
    local libre libre_gb pct cuerpo
    libre="$(libre_bytes)"
    libre_gb=$(( libre / 1073741824 ))
    pct="$(usado_pct)"
    if ! elegir_nivel_disco "$libre_gb"; then
        log_ok "disco con $(formato "$libre") libres (${pct}% usado): sobre el umbral de ${UMBRAL_LIBRE_GB} GB."
        return 0
    fi
    informe_silencioso
    cuerpo="Quedan $(formato "$libre") libres (${pct}% usado)."$'\n'"Limpiar liberaría $(formato "$INFORME_TOTAL")."$'\n'"Para hacerlo: qullqa limpiar --aplicar"
    sonar "${NIVEL_SONIDO}"
    notificar "${NOTIF_ID_DISCO}" "${NIVEL_URGENCIA}" drive-harddisk \
        "Disco casi lleno: $(formato "$libre") libres" "$cuerpo" >/dev/null
    log_warn "disco con $(formato "$libre") libres (${pct}% usado): aviso ${NIVEL_URGENCIA} (nivel ${NIVEL_DESDE} GB)."
    return 0
}

# =============================================================================
#  Estado: los dos oficios en una sola pantalla
# =============================================================================

# --- mostrar_estado() ------------------------------------------------------
# Lo que antes había que pedir a tres programas distintos. Solo lee.
mostrar_estado() {
    local libre pct ram unidad activo calendario
    log_section "Disco"
    libre="$(libre_bytes)"; pct="$(usado_pct)"
    log_summary_row "Libre" "$(formato "$libre") (${pct}% usado)"
    if elegir_nivel_disco "$(( libre / 1073741824 ))"; then
        log_summary_row "Aviso" "sí: nivel ${NIVEL_DESDE} GB, urgencia ${NIVEL_URGENCIA}"
    else
        log_summary_row "Aviso" "no (empieza bajo ${UMBRAL_LIBRE_GB} GB libres)"
    fi

    log_section "RAM"
    ram=$(ram_pct)
    log_summary_row "Usada" "${ram}% ($(formato_gb "$(ram_usada_mb)"))"
    if elegir_nivel_ram "$ram"; then
        log_summary_row "Nivel" "${NIVEL_URGENCIA} · ${NIVEL_SONIDO} · volumen $(volumen_para "$ram")%"
    else
        log_summary_row "Nivel" "sin aviso (empieza en ${UMBRAL_RAM}%)"
    fi
    if ! swapon --noheadings 2>/dev/null | grep -q .; then
        log_warn "no hay swap: si la RAM se llena, el kernel cierra procesos sin aviso."
    fi

    log_section "Lo que se puede retirar"
    informe
    bleachbit_a_mano

    log_section "Unidades"
    for unidad in "${UNIDAD_VIGIA}.service:residente" \
                  "${UNIDAD_LIMPIAR}.timer:${CALENDARIO_LIMPIAR}" \
                  "${UNIDAD_SNAPS}.timer:${CALENDARIO_SNAPS}"; do
        calendario="${unidad#*:}"; unidad="${unidad%%:*}"
        if [ -f "$(ruta_unidad "$unidad")" ]; then
            activo="$(ambito_de "$unidad" is-enabled "$unidad" 2>/dev/null || echo desconocido)"
            log_summary_row "$unidad" "${activo} · ${calendario}"
            ambito_de "$unidad" list-timers "$unidad" --no-pager 2>/dev/null | sed -n '2p' \
                | while read -r linea; do [ -n "$linea" ] && log_plain "    próxima: ${linea}"; done
        else
            log_summary_row "$unidad" "no instalada"
        fi
    done
    if [ ! -f "$(ruta_unidad "${UNIDAD_LIMPIAR}.timer")" ]; then
        log_skip "para activarlas: qullqa instalar --aplicar"
    fi
    return 0
}
