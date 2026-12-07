#!/usr/bin/env bash
# =============================================================================
#  lib/datos.sh — El mismo estado, en JSON, para que la ventana no vuelva a calcularlo
# =============================================================================
#
#  `estado` lo imprime para una persona; `datos` lo imprime para un programa. Son **las mismas
#  funciones**: `informe` recorre ENTRADAS, `elegir_nivel_disco` decide el aviso y `unidad_estado` mira
#  las unidades. La ventana (studio/) lee esto y pinta.
#
#  Por qué así y no portando la lógica a Python, que es lo que hace filesystem-studio con sus servicios:
#  este motor es Bash y no se puede importar. Las dos opciones honestas eran duplicar en Python las ~400
#  líneas que deciden qué se borra —justo la duplicación que este repo nació para borrar, y encima en la
#  parte peligrosa— o darle al motor un contrato de datos. Se eligió lo segundo: **una implementación,
#  dos presentaciones**. Un cambio de comportamiento se hace una vez, aquí, y la terminal y la ventana no
#  pueden discrepar porque leen lo mismo.
#
#  Solo lee. Formato: JSON en una sola línea por clave, sin dependencias (ni jq ni python).
# =============================================================================

# --- json_cadena() ---------------------------------------------------------
# Escapa lo imprescindible de JSON: barra invertida, comilla doble y los controles que puede traer un
# nombre de archivo o un mensaje del journal.
json_cadena() {
    local s="${1-}"
    s="${s//\\/\\\\}"; s="${s//\"/\\\"}"
    s="${s//$'\n'/\\n}"; s="${s//$'\r'/\\r}"; s="${s//$'\t'/\\t}"
    printf '"%s"' "$s"
}

# --- datos_disco() ---------------------------------------------------------
datos_disco() {
    local libre pct gb nivel="null"
    libre="$(libre_bytes)"; pct="$(usado_pct)"; gb=$(( libre / 1073741824 ))
    if elegir_nivel_disco "$gb"; then
        nivel="{\"desde_gb\":${NIVEL_DESDE},\"urgencia\":$(json_cadena "$NIVEL_URGENCIA"),\"sonido\":$(json_cadena "$NIVEL_SONIDO")}"
    fi
    printf '"disco":{"libre_bytes":%s,"usado_pct":%s,"umbral_gb":%s,"aviso":%s}' \
        "$libre" "$pct" "$UMBRAL_LIBRE_GB" "$nivel"
}

# --- datos_entradas() ------------------------------------------------------
# Una por entrada de ENTRADAS, con lo que liberaría hoy y, si no actúa, por qué.
datos_entradas() {
    local entrada coma="" total=0 n=0
    printf '"entradas":['
    for entrada in "${ENTRADAS[@]}"; do
        if revisar_entrada "$entrada"; then
            total=$(( total + E_LIBERA )); n=$(( n + 1 ))
            printf '%s{"id":%s,"tipo":%s,"que":%s,"actua":true,"libera_bytes":%s,"elementos":%s,"motivo":null}' \
                "$coma" "$(json_cadena "$E_ID")" "$(json_cadena "$E_TIPO")" "$(json_cadena "$E_QUE")" "$E_LIBERA" "$E_N"
        else
            printf '%s{"id":%s,"tipo":%s,"que":%s,"actua":false,"libera_bytes":0,"elementos":0,"motivo":%s}' \
                "$coma" "$(json_cadena "$E_ID")" "$(json_cadena "$E_TIPO")" "$(json_cadena "$E_QUE")" "$(json_cadena "$E_MOTIVO")"
        fi
        coma=","
    done
    printf '],"total_bytes":%s,"entradas_que_actuan":%s' "$total" "$n"
}

# --- datos_unidades() ------------------------------------------------------
datos_unidades() {
    local unidad sufijo calendario que coma=""
    printf '"unidades":['
    while IFS=$'\t' read -r unidad sufijo calendario que; do
        [ -n "$unidad" ] || continue
        unidad_estado "$unidad" "$sufijo" "$calendario"
        printf '%s{"nombre":%s,"que":%s,"calendario":%s,"instalada":%s,"habilitada":%s,"ultima":%s,"proxima":%s,"saltadas":%s,"motivo_salto":%s,"ambito":%s}' \
            "$coma" "$(json_cadena "$U_NOMBRE")" "$(json_cadena "$que")" "$(json_cadena "$U_CALENDARIO")" \
            "$([ "$U_INSTALADA" = sí ] && echo true || echo false)" "$(json_cadena "$U_HABILITADA")" \
            "$([ "$U_ULTIMA" = - ] && echo null || json_cadena "$U_ULTIMA")" \
            "$([ "$U_PROXIMA" = - ] && echo null || json_cadena "$U_PROXIMA")" \
            "${U_SALTADAS:-0}" "$(json_cadena "$U_MOTIVO")" \
            "$(del_sistema "$U_NOMBRE" && echo '"sistema"' || echo '"usuario"')"
        coma=","
    done < <(unidades_declaradas)
    printf ']'
}

# --- datos() ---------------------------------------------------------------
# Lo que lee la ventana. Sale 0 aunque algo falte: una unidad sin instalar es un dato, no un error.
datos() {
    printf '{"version":1,"generado":%s,' "$(json_cadena "$(date -u +%Y-%m-%dT%H:%M:%SZ)")"
    datos_disco; printf ','
    datos_entradas; printf ','
    datos_unidades
    printf '}\n'
    return 0
}
