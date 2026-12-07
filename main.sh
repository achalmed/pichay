#!/usr/bin/env bash
#  main.sh — Qullqa: el cuidado del disco
#
#  Punto de entrada único: carga la configuración y los módulos de lib/, parsea los argumentos,
#  inicializa el logger, valida lo que el subcomando necesita y lo ejecuta. La lógica vive en lib/.
#  Todo simula salvo --aplicar.
#
#  Oficios (2026-12-07): «espacio» (qué retirar) y «vigía» (qué mirar y avisar). Vienen de
#  script_limpiar_caches, script_snaps_viejos y script_alerta_ram, que hacían lo mismo por separado.
#  En la fase siguiente entran «copia» e «integridad», hoy en meta/respaldos.
set -euo pipefail

# --- Raíz del programa (funciona desde cualquier CWD y desde un enlace) ----
# readlink -f: llamado desde ~/.local/bin/qullqa, el programa está donde apunta el enlace.
QULLQA_DIR="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
SCRIPT_DIR="$QULLQA_DIR"          # lo que lib/servicio.sh escribe en las unidades

# --- Cargar configuración y módulos en orden de dependencia ----------------
source "${QULLQA_DIR}/config.sh"
source "${QULLQA_DIR}/lib/logger.sh"
source "${QULLQA_DIR}/lib/entradas.sh"
source "${QULLQA_DIR}/lib/snaps.sh"
source "${QULLQA_DIR}/lib/memoria.sh"
source "${QULLQA_DIR}/lib/vigia.sh"
source "${QULLQA_DIR}/lib/vigia_ram.sh"
source "${QULLQA_DIR}/lib/ventana.sh"
source "${QULLQA_DIR}/lib/cierre.sh"
source "${QULLQA_DIR}/lib/validator.sh"
source "${QULLQA_DIR}/lib/cli.sh"
source "${QULLQA_DIR}/lib/servicio.sh"

# --- main() ----------------------------------------------------------------
main() {
    # --- FASE 1: Parsear argumentos ----------------------------------------
    parse_args "$@"

    # --- FASE 2: Inicializar logger ----------------------------------------
    logger_init "${OPT_VERBOSE}"

    # --- FASE 3: Validar lo que el subcomando necesita ---------------------
    case "${OPT_SUBCOMANDO}" in
        estado)        validate_binarios; validate_entradas; validate_niveles; validate_bleachbit ;;
        limpiar)       validate_binarios; validate_entradas; validate_niveles; validate_bleachbit ;;
        vigilar)       validate_meminfo; validate_niveles; validate_aviso; validate_cierre ;;
        probar)        validate_meminfo; validate_niveles; validate_aviso ;;
        avisar)        validate_niveles; validate_aviso ;;
        cerrar)        validate_meminfo; validate_cierre ;;
        apps)          validate_meminfo ;;
        instalar)      validate_entradas; validate_niveles; validate_plantillas ;;
        desinstalar)   validate_plantillas ;;
    esac

    # --- FASE 4: Ejecutar ---------------------------------------------------
    case "${OPT_SUBCOMANDO}" in
        estado)        mostrar_estado ;;
        limpiar)       limpiar "${OPT_APLICAR}" "${OPT_SI}" ;;
        vigilar)       vigilar ;;
        probar)        probar_niveles ;;
        avisar)        avisar_disco ;;
        cerrar)        abrir_cierre "$(ram_pct)" ;;
        apps)          apps_abiertas ;;
        instalar)      instalar_servicio "${OPT_APLICAR}" ;;
        desinstalar)   desinstalar_servicio "${OPT_APLICAR}" ;;
    esac
    return 0
}

main "$@"
