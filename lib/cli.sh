#!/usr/bin/env bash
# =============================================================================
#  lib/cli.sh — Interfaz de línea de comandos
# =============================================================================
#
#  Un subcomando y cuatro banderas, para los dos oficios. Antes había tres CLI
#  casi iguales, una por suite. Los OPT_* parten de config.sh.
#  Todo simula salvo --aplicar.
# =============================================================================

OPT_SUBCOMANDO=""
OPT_APLICAR=false
OPT_SI=false
OPT_SOLO=""
OPT_VERBOSE="${DEFAULT_VERBOSE}"

# --- show_help() -----------------------------------------------------------
show_help() {
    cat <<AYUDA
Uso: pichay <subcomando> [opciones]

Pichay cuida el espacio en disco: retira lo que lo llena y vuelve a crecer solo
(las cachés de las herramientas, los paquetes viejos y las revisiones deshabilitadas
de los snaps) y avisa por KDE cuando quedan menos de ${UMBRAL_LIBRE_GB} GB libres.

La RAM no es cosa suya: la vigila scripts-linux/script_alerta_ram, que es otro oficio.

Subcomandos:
  estado        El disco, la RAM, lo que cada entrada liberaría hoy y si las unidades
                están puestas. Solo lee.
  limpiar       Retira ya lo que se puede retirar (simula sin --aplicar).
  avisar        Mira el disco y avisa si está bajo el umbral. Solo lee; lo corre ${UNIDAD_AVISO}.timer.
  probar        Lanza un aviso de cada nivel para oírlo y verlo. No cambia nada.
  datos         Lo mismo que «estado», en JSON, para la ventana y para otros programas. Solo lee.
  instalar      Pone los cuatro timers: ${UNIDAD_LIMPIAR}, ${UNIDAD_PRUEBAS}, ${UNIDAD_AVISO} y ${UNIDAD_SNAPS}
                (simula sin --aplicar; el de snaps pide sudo).
  desinstalar   Los detiene y borra (simula sin --aplicar).

Opciones:
  --aplicar     Hacerlo de verdad (con limpiar, instalar o desinstalar).
  --si          No preguntar antes de limpiar (para usarlo sin terminal).
  --solo <id>   Solo esa entrada de ENTRADAS (así corre ${UNIDAD_SNAPS}: --solo snaps).
  -v, --verbose Mensajes de depuración.
  -h, --help    Esta ayuda.

Qué se limpia, qué no se toca nunca, los calendarios y los umbrales se cambian en
config.sh (y después: pichay instalar --aplicar).
AYUDA
}

# --- parse_args() ----------------------------------------------------------
# Arguments: "$@" de bin/pichay. Sale con 2 si los argumentos no son válidos.
parse_args() {
    while [ $# -gt 0 ]; do
        case "$1" in
            -h|--help)    show_help; exit 0 ;;
            --aplicar)    OPT_APLICAR=true ;;
            --si|-y)      OPT_SI=true ;;
            --solo)
                shift
                if [ $# -eq 0 ]; then echo "[ERROR] --solo necesita el id de una entrada" >&2; exit 2; fi
                OPT_SOLO="$1" ;;
            -v|--verbose) OPT_VERBOSE=true ;;
            estado|limpiar|avisar|probar|datos|instalar|desinstalar)
                if [ -n "${OPT_SUBCOMANDO}" ]; then
                    echo "[ERROR] un solo subcomando por vez (ya hay «${OPT_SUBCOMANDO}»)" >&2; exit 2
                fi
                OPT_SUBCOMANDO="$1" ;;
            *) echo "[ERROR] argumento desconocido: $1 (ver --help)" >&2; exit 2 ;;
        esac
        shift
    done
    if [ -z "${OPT_SUBCOMANDO}" ]; then
        show_help; exit 2
    fi
    # Los que solo leen no aceptan --aplicar: así una orden de más no engaña.
    case "${OPT_SUBCOMANDO}" in
        estado|avisar|probar|datos)
            if [ "${OPT_APLICAR}" = true ]; then
                echo "[ERROR] --aplicar no vale con ${OPT_SUBCOMANDO} (solo lee)" >&2; exit 2
            fi ;;
    esac
    # --solo tiene que nombrar una entrada que exista: un id mal escrito dejaría la corrida en nada
    # y el timer saldría 0 sin haber limpiado, que es la forma de no enterarse.
    if [ -n "${OPT_SOLO}" ]; then
        local entrada hallada=0
        for entrada in "${ENTRADAS[@]}"; do
            if [ "${entrada%%|*}" = "${OPT_SOLO}" ]; then hallada=1; break; fi
        done
        if [ "$hallada" -eq 0 ]; then
            echo "[ERROR] --solo ${OPT_SOLO}: no hay ninguna entrada con ese id (ver config.sh)" >&2
            exit 2
        fi
    fi
    return 0
}
