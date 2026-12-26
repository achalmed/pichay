#!/usr/bin/env bash
# =============================================================================
#  lib/servicio.sh — Instalar y desinstalar las cuatro unidades
# =============================================================================
#
#  Antes había dos instaladores, uno por suite. Ahora uno y cuatro unidades, ninguna residente:
#
#    pichay-limpiar.timer    usuario, CALENDARIO_LIMPIAR   las cachés de la carpeta de inicio
#    pichay-pruebas.timer    usuario, CALENDARIO_PRUEBAS   solo la entrada «pytest»
#    pichay-aviso.timer      usuario, CALENDARIO_AVISO     mira el disco y avisa; solo lee
#    pichay-snaps.timer      SISTEMA, CALENDARIO_SNAPS     /var/lib/snapd (pide root)
#
#  Las unidades se renderizan desde systemd/*.in. En las de usuario, la ruta del programa entra como
#  `%h/<relativa>`, el especificador de systemd para la carpeta de inicio: ninguna escribe la ruta
#  literal (N 5.1 y 5.3). Las del sistema no tienen %h, así que llevan la ruta absoluta del ayudante,
#  que por eso se copia a AYUDANTE_SNAPS, fuera del repo.
# =============================================================================

# --- carpeta_unidades() ----------------------------------------------------
carpeta_unidades() {
    echo "${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
}

# --- del_sistema() ---------------------------------------------------------
# Arguments: $1 nombre de unidad. Returns: 0 si es del sistema (root), 1 si es de usuario.
del_sistema() {
    case "$1" in "${UNIDAD_SNAPS}".*) return 0 ;; *) return 1 ;; esac
}

# --- ruta_unidad() ---------------------------------------------------------
# Arguments: $1 nombre de unidad. Output: dónde vive (o viviría) su archivo.
ruta_unidad() {
    if del_sistema "$1"; then
        echo "${CARPETA_UNIDADES_SISTEMA}/$1"
    else
        echo "$(carpeta_unidades)/$1"
    fi
}

# --- ambito_de() -----------------------------------------------------------
# Arguments: $1 nombre de unidad, $2… argumentos de systemctl. Corre systemctl en el ámbito que le
# toca a esa unidad (--user o del sistema). Así quien pregunta por una unidad no tiene que saber cuál
# es cuál.
ambito_de() {
    local unidad="$1"; shift
    if del_sistema "$unidad"; then
        systemctl "$@"
    else
        systemctl --user "$@"
    fi
}

# --- programa_con_especificador() ------------------------------------------
# Output: la ruta del programa como la escribe una unidad de usuario: «%h/Documents/…» si cuelga de la
# carpeta de inicio; su ruta absoluta si no (y entonces avisa, porque la unidad deja de ser portable).
programa_con_especificador() {
    local casa
    casa="${HOME%/}"
    if [ "${PICHAY_DIR#"${casa}"/}" != "${PICHAY_DIR}" ]; then
        echo "%h/${PICHAY_DIR#"${casa}"/}"
    else
        log_warn "el programa no cuelga de la carpeta de inicio: la unidad llevará su ruta absoluta."
        echo "${PICHAY_DIR}"
    fi
}

# --- renderizar() ----------------------------------------------------------
# Arguments: $1 plantilla (.in). Output: la unidad con los valores de la configuración puestos.
renderizar() {
    sed -e "s|@PICHAY@|$(programa_con_especificador)|g" \
        -e "s|@PICHAY_ABS@|${PICHAY_DIR}|g" \
        -e "s|@AYUDANTE_SNAPS@|${AYUDANTE_SNAPS}|g" \
        -e "s|@CALENDARIO_LIMPIAR@|${CALENDARIO_LIMPIAR}|g" \
        -e "s|@RETRASO_AZAR_LIMPIAR@|${RETRASO_AZAR_LIMPIAR}|g" \
        -e "s|@CALENDARIO_PRUEBAS@|${CALENDARIO_PRUEBAS}|g" \
        -e "s|@RETRASO_AZAR_PRUEBAS@|${RETRASO_AZAR_PRUEBAS}|g" \
        -e "s|@CALENDARIO_SNAPS@|${CALENDARIO_SNAPS}|g" \
        -e "s|@CALENDARIO_AVISO@|${CALENDARIO_AVISO}|g" \
        -e "s|@RETRASO_AZAR_AVISO@|${RETRASO_AZAR_AVISO}|g" \
        -e "s|@RETRASO_AZAR_SNAPS@|${RETRASO_AZAR_SNAPS}|g" \
        -e "s|@UMBRAL_LIBRE_GB@|${UMBRAL_LIBRE_GB}|g" \
        "$1"
}

# --- unidades_usuario() / unidades_sistema() -------------------------------
unidades_usuario() {
    printf '%s\n' "${UNIDAD_LIMPIAR}.service" "${UNIDAD_LIMPIAR}.timer" \
                  "${UNIDAD_PRUEBAS}.service" "${UNIDAD_PRUEBAS}.timer" \
                  "${UNIDAD_AVISO}.service" "${UNIDAD_AVISO}.timer"
}
unidades_sistema() {
    printf '%s\n' "${UNIDAD_SNAPS}.service" "${UNIDAD_SNAPS}.timer"
}

# --- instalar_servicio() ---------------------------------------------------
# Arguments: $1 aplicar (true/false).
instalar_servicio() {
    local aplicar="$1" destino unidad
    destino="$(carpeta_unidades)"
    log_section "Instalar ${UNIDAD_LIMPIAR}.timer (${CALENDARIO_LIMPIAR}), ${UNIDAD_PRUEBAS}.timer (${CALENDARIO_PRUEBAS}), ${UNIDAD_AVISO}.timer (${CALENDARIO_AVISO}) y ${UNIDAD_SNAPS}.timer (${CALENDARIO_SNAPS})"
    if [ "$aplicar" != true ]; then
        log_info "simulación: escribiría en ${destino} las seis unidades de usuario y, con sudo, las dos"
        log_info "del sistema en ${CARPETA_UNIDADES_SISTEMA} más el ayudante en ${AYUDANTE_SNAPS}. Las unidades:"
        while IFS= read -r unidad; do
            log_plain ""
            renderizar "${PICHAY_DIR}/systemd/${unidad}.in"
        done < <(unidades_usuario; unidades_sistema)
        log_plain ""
        log_info "para hacerlo: pichay instalar --aplicar"
        return 0
    fi

    # --- de usuario ---------------------------------------------------------
    mkdir -p "$destino"
    while IFS= read -r unidad; do
        renderizar "${PICHAY_DIR}/systemd/${unidad}.in" > "${destino}/${unidad}"
    done < <(unidades_usuario)
    systemctl --user daemon-reload
    systemctl --user enable --now "${UNIDAD_LIMPIAR}.timer" "${UNIDAD_PRUEBAS}.timer" "${UNIDAD_AVISO}.timer"
    log_ok "instalado: ${UNIDAD_LIMPIAR}.timer (${CALENDARIO_LIMPIAR}), ${UNIDAD_PRUEBAS}.timer (${CALENDARIO_PRUEBAS}) y ${UNIDAD_AVISO}.timer (${CALENDARIO_AVISO})."

    # --- del sistema (pide root) --------------------------------------------
    if [ "$(id -u)" -ne 0 ] && [ ! -t 0 ] && ! sudo -n true 2>/dev/null; then
        log_warn "sin sudo no se instala ${UNIDAD_SNAPS}: córrelo en una terminal (pichay instalar --aplicar)."
        return 0
    fi
    sudo install -m 0755 "${PICHAY_DIR}/sbin/pichay-snaps" "${AYUDANTE_SNAPS}"
    while IFS= read -r unidad; do
        renderizar "${PICHAY_DIR}/systemd/${unidad}.in" | sudo tee "${CARPETA_UNIDADES_SISTEMA}/${unidad}" >/dev/null
    done < <(unidades_sistema)
    sudo systemctl daemon-reload
    sudo systemctl enable --now "${UNIDAD_SNAPS}.timer"
    log_ok "instalado: ${UNIDAD_SNAPS}.timer (${CALENDARIO_SNAPS}) y el ayudante en ${AYUDANTE_SNAPS}."
    # Un timer recién instalado NO corre al instalarse: espera a su calendario, y con «weekly» eso es hasta una
    # semana. Quien acaba de instalarlo y no ve pasar nada piensa que falló, así que se dice y se da la orden.
    log_info "el timer espera a su calendario (${CALENDARIO_SNAPS}): no corre por instalarlo."
    log_info "para retirarlas ya: sudo systemctl start ${UNIDAD_SNAPS}.service"
    log_info "compruébalo con «systemctl --user list-timers» y «systemctl list-timers»; la salida, en journalctl."
    return 0
}

# --- desinstalar_servicio() ------------------------------------------------
# Arguments: $1 aplicar (true/false).
desinstalar_servicio() {
    local aplicar="$1" unidad puesto=0
    log_section "Desinstalar ${UNIDAD_LIMPIAR}, ${UNIDAD_PRUEBAS}, ${UNIDAD_AVISO} y ${UNIDAD_SNAPS}"
    while IFS= read -r unidad; do
        [ -f "$(ruta_unidad "$unidad")" ] && puesto=1
    done < <(unidades_usuario; unidades_sistema)
    if [ "$puesto" -eq 0 ]; then
        log_skip "no está instalado (no hay ninguna de sus unidades)."
        return 0
    fi
    if [ "$aplicar" != true ]; then
        log_info "simulación: detendría las unidades y borraría sus archivos (las del sistema, con sudo)."
        log_info "para hacerlo: pichay desinstalar --aplicar"
        return 0
    fi
    systemctl --user disable --now "${UNIDAD_LIMPIAR}.timer" "${UNIDAD_PRUEBAS}.timer" "${UNIDAD_AVISO}.timer" 2>/dev/null || true
    while IFS= read -r unidad; do
        rm -f "$(ruta_unidad "$unidad")"
    done < <(unidades_usuario)
    systemctl --user daemon-reload
    if [ -f "$(ruta_unidad "${UNIDAD_SNAPS}.timer")" ]; then
        sudo systemctl disable --now "${UNIDAD_SNAPS}.timer" 2>/dev/null || true
        while IFS= read -r unidad; do
            sudo rm -f "$(ruta_unidad "$unidad")"
        done < <(unidades_sistema)
        sudo rm -f "${AYUDANTE_SNAPS}"
        sudo systemctl daemon-reload
    fi
    log_ok "desinstalado"
    return 0
}
