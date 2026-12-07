#!/usr/bin/env bash
#  main.sh — Qullqa: el cuidado del disco
#
#  Punto de entrada único: carga la configuración y los módulos de lib/, parsea los argumentos,
#  inicializa el logger, valida lo que el subcomando necesita y lo ejecuta. La lógica vive en lib/.
#  Todo simula salvo --aplicar.
#
#  Un solo oficio: el espacio en disco —qué lo llena, qué retirar y avisar antes de que se acabe—.
#  Viene de unir script_limpiar_caches y script_snaps_viejos, de scripts-linux, que hacían lo mismo
#  con distinto permiso. La alerta de RAM no está aquí: es otro oficio (scripts-linux/script_alerta_ram),
#  y los respaldos son otro proyecto.
set -euo pipefail

# --- Raíz del programa (funciona desde cualquier CWD y desde un enlace) ----
# readlink -f: llamado desde ~/.local/bin/pichay, el programa está donde apunta el enlace.
PICHAY_DIR="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
SCRIPT_DIR="$PICHAY_DIR"          # lo que lib/servicio.sh escribe en las unidades

# --- Cargar configuración y módulos en orden de dependencia ----------------
source "${PICHAY_DIR}/config.sh"
source "${PICHAY_DIR}/lib/logger.sh"
source "${PICHAY_DIR}/lib/entradas.sh"
source "${PICHAY_DIR}/lib/snaps.sh"
source "${PICHAY_DIR}/lib/vigia.sh"
source "${PICHAY_DIR}/lib/unidades.sh"
source "${PICHAY_DIR}/lib/datos.sh"
source "${PICHAY_DIR}/lib/validator.sh"
source "${PICHAY_DIR}/lib/cli.sh"
source "${PICHAY_DIR}/lib/servicio.sh"

# --- main() ----------------------------------------------------------------
main() {
    # --- FASE 1: Parsear argumentos ----------------------------------------
    parse_args "$@"

    # --- FASE 2: Inicializar logger ----------------------------------------
    logger_init "${OPT_VERBOSE}"

    # --- FASE 3: Validar lo que el subcomando necesita ---------------------
    case "${OPT_SUBCOMANDO}" in
        estado|limpiar) validate_binarios; validate_entradas; validate_niveles; validate_bleachbit ;;
        avisar|probar)  validate_niveles; validate_aviso ;;
        datos)          validate_entradas; validate_niveles ;;
        instalar)       validate_entradas; validate_niveles; validate_plantillas ;;
        desinstalar)    validate_plantillas ;;
    esac

    # --- FASE 4: Ejecutar ---------------------------------------------------
    case "${OPT_SUBCOMANDO}" in
        estado)        mostrar_estado ;;
        limpiar)       limpiar "${OPT_APLICAR}" "${OPT_SI}" ;;
        avisar)        avisar_disco ;;
        probar)        probar_niveles ;;
        datos)         datos ;;
        instalar)      instalar_servicio "${OPT_APLICAR}" ;;
        desinstalar)   desinstalar_servicio "${OPT_APLICAR}" ;;
    esac
    return 0
}

main "$@"
