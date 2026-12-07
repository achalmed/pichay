#!/usr/bin/env bash
# =============================================================================
#  lib/validator.sh — Dependencias, entorno y coherencia de la configuración
# =============================================================================
#
#  Falla rápido si falta algo que el subcomando necesita (exit 5 = dependencia).
# =============================================================================

# --- validate_entradas() ---------------------------------------------------
# Cada línea de ENTRADAS debe tener los siete campos y un tipo conocido, y ninguna ruta puede caer en
# NUNCA: una entrada mal escrita se descubre aquí y no cuando el timer ya borró algo.
validate_entradas() {
    local entrada id tipo ruta dias mb_min opcion resto falta=0
    if [ "${#ENTRADAS[@]}" -eq 0 ]; then
        log_error "ENTRADAS está vacía en config/qullqa.conf: no hay nada que limpiar."
        exit 5
    fi
    for entrada in "${ENTRADAS[@]}"; do
        IFS='|' read -r id tipo ruta dias mb_min opcion resto <<<"$entrada"
        if [ -z "$id" ] || [ -z "$tipo" ] || [ -z "$ruta" ] || [ -z "$resto" ]; then
            log_error "entrada mal escrita en config/qullqa.conf (se esperan siete campos): ${entrada}"
            falta=1; continue
        fi
        case "$tipo" in
            contenido|versiones|flatpak|papelera|snaps|bleachbit) ;;
            *) log_error "tipo desconocido «${tipo}» en la entrada ${id} (contenido · versiones · flatpak · papelera · snaps · bleachbit)."; falta=1 ;;
        esac
        case "$dias" in ''|*[!0-9]*) log_error "«dias» no es un número en la entrada ${id}: ${dias}"; falta=1 ;; esac
        case "$mb_min" in ''|*[!0-9]*) log_error "«mb_min» no es un número en la entrada ${id}: ${mb_min}"; falta=1 ;; esac
        # flatpak y bleachbit no llevan ruta: la suya la decide la herramienta (ver BLEACHBIT_EXCEPTO)
        if [ "$tipo" != flatpak ] && [ "$tipo" != bleachbit ] && protegida "$ruta"; then
            log_error "la entrada ${id} apunta a ${ruta}, que la lista NUNCA de config/qullqa.conf protege (${NUNCA_MOTIVO})."
            falta=1
        fi
    done
    [ "$falta" -eq 0 ] || exit 5
    return 0
}

# --- validate_niveles() ----------------------------------------------------
# El último nivel de NIVELES_DISCO debe empezar en UMBRAL_LIBRE_GB y cada sonido declarado debe existir.
validate_niveles() {
    local nivel desde sonido ultimo falta=0
    if [ "${#NIVELES_DISCO[@]}" -eq 0 ]; then
        log_error "NIVELES_DISCO está vacía en config/qullqa.conf: el aviso no tendría umbral."
        exit 5
    fi
    ultimo="${NIVELES_DISCO[$(( ${#NIVELES_DISCO[@]} - 1 ))]}"
    IFS='|' read -r desde _ _ <<<"$ultimo"
    if [ "$desde" != "${UMBRAL_LIBRE_GB}" ]; then
        log_error "el último nivel de NIVELES_DISCO empieza en ${desde} GB y UMBRAL_LIBRE_GB es ${UMBRAL_LIBRE_GB}."
        falta=1
    fi
    for nivel in "${NIVELES_DISCO[@]}"; do
        IFS='|' read -r desde sonido _ <<<"$nivel"
        if [ "$sonido" != - ] && [ ! -f "${DIR_SONIDOS}/${sonido}" ]; then
            log_warn "no existe el sonido ${DIR_SONIDOS}/${sonido} (revisa NIVELES_DISCO): ese nivel avisará sin sonido."
        fi
    done
    # lo mismo para la RAM: el último nivel debe empezar en UMBRAL_RAM
    if [ "${#NIVELES_RAM[@]}" -eq 0 ]; then
        log_error "NIVELES_RAM está vacía en config/qullqa.conf: el aviso no tendría umbral."
        exit 5
    fi
    ultimo="${NIVELES_RAM[$(( ${#NIVELES_RAM[@]} - 1 ))]}"
    IFS='|' read -r desde _ _ _ _ <<<"$ultimo"
    if [ "$desde" != "${UMBRAL_RAM}" ]; then
        log_error "el último nivel de NIVELES_RAM empieza en ${desde}% y UMBRAL_RAM es ${UMBRAL_RAM}."
        falta=1
    fi
    if [ "${REARME_RAM}" -ge "${UMBRAL_RAM}" ]; then
        log_error "REARME_RAM (${REARME_RAM}) debe ser menor que UMBRAL_RAM (${UMBRAL_RAM}): si no, la alarma no se rearma."
        falta=1
    fi
    for nivel in "${NIVELES_RAM[@]}"; do
        IFS='|' read -r desde sonido _ _ _ <<<"$nivel"
        if [ "$sonido" != - ] && [ ! -f "${DIR_SONIDOS}/${sonido}" ]; then
            log_warn "no existe el sonido ${DIR_SONIDOS}/${sonido} (revisa NIVELES_RAM): ese nivel avisará sin sonido."
        fi
    done
    [ "$falta" -eq 0 ] || exit 5
    return 0
}

# --- validate_meminfo() ----------------------------------------------------
# Sin MemAvailable (kernel < 3.14) el porcentaje de RAM no se puede calcular bien.
validate_meminfo() {
    if ! grep -q '^MemAvailable:' /proc/meminfo 2>/dev/null; then
        log_error "/proc/meminfo no tiene MemAvailable: el vigía necesita Linux 3.14 o posterior."
        exit 5
    fi
    return 0
}

# --- validate_cierre() -----------------------------------------------------
# MODO_CIERRE=lista necesita PyQt6 en LISTA_PYTHON (lista viva) o kdialog; ventanas, busctl.
# Si falta, avisa y sigue: el aviso sonoro no depende de esto.
validate_cierre() {
    local bin=kdialog
    [ "${MODO_CIERRE}" = ventanas ] && bin=busctl
    if [ "${MODO_CIERRE}" != ventanas ] && lista_viva_disponible; then return 0; fi
    if [ "${MODO_CIERRE}" != ventanas ] && [ "${LISTA_VIVA}" = true ]; then
        log_warn "${LISTA_PYTHON} no tiene PyQt6 (python3-pyqt6): la lista no se actualizará sola; uso kdialog."
    fi
    if ! command -v "$bin" &>/dev/null; then
        log_warn "falta «${bin}»: sin él no se podrá mostrar la lista para cerrar apps (MODO_CIERRE=${MODO_CIERRE})."
    fi
    return 0
}

# --- validate_binarios() --------------------------------------------------
# du, find y df son de coreutils y findutils: sin ellos no hay ni medición. notify-send y paplay solo
# hacen falta para el aviso, y su ausencia no debe impedir la limpieza: se avisa y se sigue.
validate_binarios() {
    local bin
    for bin in du find df; do
        if ! command -v "$bin" &>/dev/null; then
            log_error "falta «$bin» en PATH."
            exit 5
        fi
    done
    return 0
}

# --- validate_aviso() ------------------------------------------------------
validate_aviso() {
    if ! command -v notify-send &>/dev/null; then
        log_warn "falta «notify-send»: el aviso se verá solo en la salida y en el journal, no en pantalla."
    fi
    if ! command -v paplay &>/dev/null; then
        log_warn "falta «paplay»: el aviso no sonará."
    fi
    return 0
}

# --- validate_bleachbit() --------------------------------------------------
# La entrada «bleachbit» delega en una herramienta externa. Si no está, se avisa y se sigue: las otras
# nueve entradas no dependen de ella. El aviso solo sale si alguna entrada la pide.
validate_bleachbit() {
    local entrada tipo
    for entrada in "${ENTRADAS[@]}"; do
        IFS='|' read -r _ tipo _ _ _ _ _ <<<"$entrada"
        [ "$tipo" = bleachbit ] || continue
        if ! command -v bleachbit &>/dev/null; then
            log_warn "falta «bleachbit»: la entrada que delega en él no hará nada (apt install bleachbit)."
        elif [ ! -f "${DIR_CONFIG}/bleachbit/bleachbit.ini" ]; then
            log_warn "BleachBit no tiene ${DIR_CONFIG}/bleachbit/bleachbit.ini: ábrelo una vez para que lo cree."
        fi
        return 0
    done
    return 0
}

# --- validate_plantillas() -------------------------------------------------
validate_plantillas() {
    local f
    for f in "${UNIDAD_VIGIA}.service.in" "${UNIDAD_LIMPIAR}.service.in" "${UNIDAD_LIMPIAR}.timer.in" \
             "${UNIDAD_SNAPS}.service.in" "${UNIDAD_SNAPS}.timer.in"; do
        if [ ! -f "${QULLQA_DIR}/systemd/${f}" ]; then
            log_error "no existe ${QULLQA_DIR}/systemd/${f}."
            exit 5
        fi
    done
    if [ ! -x "${QULLQA_DIR}/sbin/qullqa-snaps" ]; then
        log_error "no existe o no es ejecutable ${QULLQA_DIR}/sbin/qullqa-snaps (lo necesita ${UNIDAD_SNAPS})."
        exit 5
    fi
    if ! command -v systemctl &>/dev/null; then
        log_error "falta systemctl: las unidades solo se instalan con systemd."
        exit 5
    fi
    return 0
}
