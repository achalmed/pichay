#!/usr/bin/env bash
# =============================================================================
#  lib/vigia_ram.sh — Lo propio de la RAM: escalado, subida rápida y el bucle
# =============================================================================
#
#  Lo común con el disco (sonar, notificar) vive en lib/vigia.sh. Aquí queda lo
#  que solo la RAM necesita: que el aviso suba de volumen y de insistencia
#  mientras no baje, que una subida de golpe abra la lista de apps sin esperar,
#  y el bucle residente.
#
#  El bucle mira además el disco cada INTERVALO_DISCO s. Antes eso lo hacía un
#  timer aparte (limpiar-caches-aviso.timer, cada media hora); como este proceso
#  ya está despierto por la RAM, el timer sobraba.
# =============================================================================

# --- elegir_nivel_ram() ----------------------------------------------------
# Arguments: $1 % de RAM. Fija NIVEL_* con el primer nivel cuyo «desde» se
# alcanza (NIVELES_RAM va de mayor a menor). Returns: 1 si está bajo UMBRAL_RAM.
elegir_nivel_ram() {
    local pct="$1" nivel desde
    for nivel in "${NIVELES_RAM[@]}"; do
        IFS='|' read -r desde NIVEL_SONIDO NIVEL_URGENCIA NIVEL_REPETIR NIVEL_ACCION <<<"$nivel"
        if [ "$pct" -ge "$desde" ]; then
            NIVEL_DESDE="$desde"
            return 0
        fi
    done
    return 1
}

# --- volumen_para() --------------------------------------------------------
# Arguments: $1 % de RAM, $2 escalón (avisos ya dados en este episodio).
# Outputs: volumen; base lineal de VOL_MIN (UMBRAL_RAM) a VOL_MAX (VOL_TOPE_PCT)
# más VOL_PASO por escalón, sin pasar de VOL_MAX.
volumen_para() {
    local pct="$1" escalon="${2:-0}" vol
    vol=$(( VOL_MIN + (pct - UMBRAL_RAM) * (VOL_MAX - VOL_MIN) / (VOL_TOPE_PCT - UMBRAL_RAM) + escalon * VOL_PASO ))
    if [ "$vol" -gt "$VOL_MAX" ]; then vol="$VOL_MAX"; fi
    if [ "$vol" -lt "$VOL_MIN" ]; then vol="$VOL_MIN"; fi
    echo "$vol"
}

# --- veces_para() ----------------------------------------------------------
# Arguments: $1 escalón. Outputs: cuántas veces seguidas suena (1, 1, 2, 2, 3…).
veces_para() {
    local veces=$(( 1 + ${1:-0} / 2 ))
    if [ "$veces" -gt "$SONIDO_VECES_MAX" ]; then veces="$SONIDO_VECES_MAX"; fi
    echo "$veces"
}

# --- primer_nivel_cierre() -------------------------------------------------
# Outputs: el % del nivel más bajo con acción «cerrar» (NIVELES_RAM va de mayor a menor).
primer_nivel_cierre() {
    local nivel desde accion primero=""
    for nivel in "${NIVELES_RAM[@]}"; do
        IFS='|' read -r desde _ _ _ accion <<<"$nivel"
        if [ "$accion" = cerrar ]; then primero="$desde"; fi
    done
    echo "${primero:-100}"
}

# --- cierre_libre() ----------------------------------------------------------
# Arguments: $1 pid de la última lista. Returns: 0 si no hay una abierta.
# 0 es «nunca se abrió»: kill -0 0 apunta al propio grupo de procesos y siempre acierta.
cierre_libre() {
    [ "$1" -eq 0 ] || ! kill -0 "$1" 2>/dev/null
}

# --- vigilar() -------------------------------------------------------------
# El bucle del servicio. Avisa al cruzar UMBRAL_RAM; cada repetición sin que la
# RAM baje sube un escalón (más volumen, más veces) y al subir de nivel suena ya.
# Abre la lista de apps al llegar a un nivel «cerrar» o si la RAM sube de golpe
# (SUBIDA_RAPIDA); si la descartas, no la reabre hasta CIERRE_ESPERA salvo que
# la RAM llegue a un nivel «cerrar» más alto. Al bajar de REARME_RAM avisa «normal».
# Cada INTERVALO_DISCO s mira además el disco (avisar_disco, de lib/vigia.sh).
vigilar() {
    local pct previo=0 ahora vol veces cuerpo activo=0 ultimo=0 id=0 escalon=0 desde_previo=0
    local motivo nivel_cierre sonido_rapido cierre_pid=0 cierre_ultimo=0 cierre_desde=0 ultimo_disco=0
    IFS='|' read -r _ sonido_rapido _ _ _ <<<"${NIVELES_RAM[0]}"
    log_info "vigilando la RAM cada ${INTERVALO_RAM} s (aviso desde ${UMBRAL_RAM}%, lista desde $(primer_nivel_cierre)% o si sube ${SUBIDA_RAPIDA} puntos de golpe, rearme bajo ${REARME_RAM}%)"
    log_info "y el disco cada $(( INTERVALO_DISCO / 60 )) min (aviso bajo ${UMBRAL_LIBRE_GB} GB libres)"
    while true; do
        pct=$(ram_pct)
        ahora=$(date +%s)
        motivo=""; nivel_cierre=0
        if elegir_nivel_ram "$pct"; then
            # al subir de nivel suena ya, sin esperar el NIVEL_REPETIR del nivel anterior
            if [ "$activo" -eq 0 ] || [ "$NIVEL_DESDE" -gt "$desde_previo" ] \
               || [ $(( ahora - ultimo )) -ge "$NIVEL_REPETIR" ]; then
                vol=$(volumen_para "$pct" "$escalon")
                veces=$(veces_para "$escalon")
                sonar "$NIVEL_SONIDO" "$vol" "$veces"
                cuerpo="Las que más usan:"$'\n'"$(top_apps)"
                [ "$NIVEL_ACCION" = cerrar ] || cuerpo+=$'\n'"Al $(primer_nivel_cierre)% se abre la lista para cerrar apps."
                id=$(notificar "$id" "$NIVEL_URGENCIA" dialog-warning "RAM al ${pct}%" "$cuerpo")
                if [ "$activo" -eq 0 ] || [ "$NIVEL_DESDE" -ne "$desde_previo" ]; then
                    log_warn "RAM al ${pct}%: aviso ${NIVEL_URGENCIA} (${NIVEL_SONIDO})"
                fi
                desde_previo="$NIVEL_DESDE"
                log_debug "aviso ${escalon}: ${pct}% · ${NIVEL_SONIDO} ×${veces} · volumen ${vol}%"
                activo=1; ultimo="$ahora"; escalon=$(( escalon + 1 ))
            fi
            if [ "$NIVEL_ACCION" = cerrar ]; then
                motivo="RAM al ${pct}%"; nivel_cierre="$NIVEL_DESDE"
            fi
        elif [ "$activo" -eq 1 ] && [ "$pct" -lt "$REARME_RAM" ]; then
            notificar "$id" normal dialog-information "RAM normal (${pct}%)" "Ya bajó del ${REARME_RAM}%." >/dev/null
            log_ok "RAM normal (${pct}%)"
            activo=0; id=0; escalon=0; desde_previo=0; cierre_ultimo=0; cierre_desde=0
        fi
        if [ -z "$motivo" ] && [ "$previo" -gt 0 ] && [ "$pct" -ge "${SUBIDA_DESDE}" ] \
           && [ $(( pct - previo )) -ge "${SUBIDA_RAPIDA}" ]; then
            motivo="la RAM subió de ${previo}% a ${pct}% en ${INTERVALO_RAM} s"
        fi
        if [ -n "$motivo" ] && cierre_libre "$cierre_pid" \
           && { [ $(( ahora - cierre_ultimo )) -ge "${CIERRE_ESPERA}" ] || [ "$nivel_cierre" -gt "$cierre_desde" ]; }; then
            log_warn "${motivo}: abro la lista para cerrar apps"
            if [ "$nivel_cierre" -eq 0 ]; then sonar "$sonido_rapido" "$VOL_MAX" 1; fi
            abrir_cierre "$pct" &
            cierre_pid=$!; cierre_ultimo="$ahora"; cierre_desde="$nivel_cierre"
        fi
        # el disco, de paso: este proceso ya está despierto, así que no hace falta un timer
        if [ $(( ahora - ultimo_disco )) -ge "${INTERVALO_DISCO}" ]; then
            avisar_disco || true
            ultimo_disco="$ahora"
        fi
        previo="$pct"
        sleep "${INTERVALO_RAM}"
    done
}

# --- probar_niveles() ------------------------------------------------------
# Hace sonar cada nivel de RAM de menor a mayor y, en el más alto, el escalamiento
# completo (escalones 0, 2 y 4), para calibrar el volumen. Después, el aviso de disco.
probar_niveles() {
    local i nivel desde vol veces escalon
    log_section "Prueba de sonidos: RAM"
    for (( i = ${#NIVELES_RAM[@]} - 1; i >= 0; i-- )); do
        IFS='|' read -r desde NIVEL_SONIDO NIVEL_URGENCIA _ _ <<<"${NIVELES_RAM[$i]}"
        for escalon in 0 2 4; do
            [ "$i" -eq 0 ] || [ "$escalon" -eq 0 ] || continue
            vol=$(volumen_para "$desde" "$escalon")
            veces=$(veces_para "$escalon")
            log_info "${desde}% · escalón ${escalon} → ${NIVEL_SONIDO} ×${veces} a ${vol}% (${NIVEL_URGENCIA})"
            sonar "$NIVEL_SONIDO" "$vol" "$veces"
            sleep $(( 2 * veces + 1 ))
        done
    done
    notificar 0 normal dialog-warning "Qullqa: prueba de RAM" "Así se verá el aviso. Las que más usan:"$'\n'"$(top_apps)" >/dev/null

    log_section "Prueba de sonidos: disco"
    for (( i = ${#NIVELES_DISCO[@]} - 1; i >= 0; i-- )); do
        IFS='|' read -r desde NIVEL_SONIDO NIVEL_URGENCIA <<<"${NIVELES_DISCO[$i]}"
        log_info "${desde} GB libres → ${NIVEL_SONIDO} (${NIVEL_URGENCIA})"
        sonar "$NIVEL_SONIDO"
        sleep 2
    done
    notificar "${NOTIF_ID_DISCO}" normal drive-harddisk "Qullqa: prueba de disco" "Así se verá el aviso de disco." >/dev/null
    log_ok "prueba terminada (la lista de cierre se prueba con: qullqa cerrar)"
    return 0
}
