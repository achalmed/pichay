#!/usr/bin/env bash
# =============================================================================
#  config.sh — Todo lo ajustable de Pichay, en un solo sitio
# =============================================================================
#
#  Pichay cuida el espacio en disco: lo que lo llena y cuánto queda. Las copias son
#  otro programa (waqaychay) y la RAM, otro (scripts-linux/script_alerta_ram).
#  Tras cambiar un calendario o un umbral:
#      pichay instalar --aplicar
#
#  Viene de la unión de dos suites de scripts-linux que hacían lo mismo por
#  separado (2026-12-07, scripts-linux/docs/decisiones.md §3.8):
#    · script_limpiar_caches  → las entradas de la carpeta de inicio
#    · script_snaps_viejos    → una entrada más, con ayudante root
#  Las dos usaban UNIDAD y CALENDARIO para cosas distintas, de ahí los sufijos.
#  La alerta de RAM NO está aquí y no vuelve: vigilar la memoria y liberar disco
#  son oficios distintos (decisión del autor, 2026-12-07). Vive en
#  scripts-linux/script_alerta_ram.
# =============================================================================

# --- Raíz del workspace (core/env.sh), sin rutas de máquina ----------------
_d="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
while [ "$_d" != / ] && [ ! -f "$_d/core/env.sh" ]; do _d="$(dirname "$_d")"; done
[ -f "$_d/core/env.sh" ] || { echo "[ERROR] no encuentro core/env.sh subiendo desde ${BASH_SOURCE[0]}" >&2; exit 1; }
source "$_d/core/env.sh"; unset _d

# =============================================================================
#  1. Unidades de systemd
# =============================================================================
# Cuatro timers, ninguno residente. El disco se llena en horas, así que mirarlo cada
# INTERVALO_DISCO basta y no hace falta un proceso despierto gastando RAM.
UNIDAD_AVISO="pichay-aviso"        # timer de usuario: mira el disco y avisa si está bajo el umbral
UNIDAD_LIMPIAR="pichay-limpiar"    # timer de usuario: las cachés del home
UNIDAD_PRUEBAS="pichay-pruebas"    # timer de usuario: solo la entrada «pytest»
UNIDAD_SNAPS="pichay-snaps"        # timer del SISTEMA: /var/lib/snapd (pide root)

CALENDARIO_LIMPIAR="weekly"
RETRASO_AZAR_LIMPIAR="2h"          # RandomizedDelaySec: no coincide con el arranque ni con otras tareas
CALENDARIO_PRUEBAS="*-*-* 07:30"   # diario: un día de pruebas llegó a dejar 6 GB (2026-12-23)
RETRASO_AZAR_PRUEBAS="10m"
CALENDARIO_SNAPS="weekly"
CALENDARIO_AVISO="*:0/30"   # cada media hora: solo mira el espacio libre, no borra nada
RETRASO_AZAR_AVISO="2m"
RETRASO_AZAR_SNAPS="1h"

CARPETA_UNIDADES_SISTEMA="/etc/systemd/system"       # las de root no van en la carpeta de inicio
AYUDANTE_SNAPS="/usr/local/sbin/pichay-snaps"        # copia autónoma de sbin/pichay-snaps

# =============================================================================
#  2. El aviso de disco
# =============================================================================
# Urgencia de notify-send: «critical» se queda hasta que la cierras; «normal» se
# cierra sola tras NOTIF_DURACION_MS. En Plasma «low» no muestra ventana.
# Los sonidos se buscan en DIR_SONIDOS; «-» es sin sonido.

# --- Disco: se llena en horas, basta mirarlo de vez en cuando --------------
UMBRAL_LIBRE_GB=15     # desde aquí empieza a avisar
INTERVALO_DISCO=1800   # informativo: lo que de verdad marca el ritmo es CALENDARIO_AVISO

# "libre_GB_o_menos|sonido|urgencia", de más grave a menos. El último debe ser UMBRAL_LIBRE_GB.
NIVELES_DISCO=(
    "5|dialog-error-critical.oga|critical"
    "10|battery-caution.oga|critical"
    "${UMBRAL_LIBRE_GB}|-|normal"
)

# --- Cómo suena y cómo se ve ----------------------------------------------
DIR_SONIDOS="/usr/share/sounds/ocean/stereo"   # tema de sonidos de Plasma 6 (1–1,5 s cada uno)
NOMBRE_APP="Pichay"
NOTIF_DURACION_MS=15000        # cuánto dura en pantalla la de urgencia normal
NOTIF_ID_DISCO=70031           # id fijo: cada aviso reemplaza al anterior y no se apilan
VOLUMEN=80                     # % que se pasa a paplay; no toca el volumen del sistema

# =============================================================================
#  3. El espacio: qué se retira
# =============================================================================
# Lo que llena el disco no son los proyectos del autor sino las cachés de las
# herramientas, que se rellenan solas y nadie limpia.
DIR_CONFIG="${XDG_CONFIG_HOME:-${HOME}/.config}"
DIR_CLAUDE="${DIR_CONFIG}/Claude"
DIR_CACHE="${XDG_CACHE_HOME:-${HOME}/.cache}"
DIR_ZEN="${HOME}/.var/app/app.zen_browser.zen/cache"   # Zen es flatpak: su caché vive en ~/.var/app
DIR_PAPELERA="${XDG_DATA_HOME:-${HOME}/.local/share}/Trash"
CARPETA_SNAPS="/var/lib/snapd/snaps"                   # <nombre>_<revisión>.snap: de aquí sale el tamaño

# Una entrada por línea: "id|tipo|ruta|dias|mb_min|opcion|qué es".
#   tipo       contenido  cada hijo directo de la carpeta (la carpeta queda, vacía)
#              versiones  los hijos, guardando los `opcion` más nuevos (bundles por versión)
#              flatpak    los runtimes que ya no usa ninguna app (`opcion` = instalaciones, p. ej. «user»)
#              papelera   lo tirado a la papelera (archivos, info y, si existe, expunged)
#              snaps      las revisiones deshabilitadas de los snaps; PIDE ROOT, así que no la corre
#                         el timer de usuario sino UNIDAD_SNAPS, el del sistema. `ruta` es CARPETA_SNAPS
#                         y `dias`/`mb_min` no se usan: una revisión deshabilitada ya no la usa nadie.
#              bleachbit  lo que BleachBit limpia y esta suite no (`opcion` = sus limpiadores; `ruta` y
#                         `dias` no se usan, porque BleachBit no tiene umbral de antigüedad)
#   dias       solo lo que no se toca desde hace tantos días (0 = cualquier antigüedad)
#   mb_min     solo si la entrada ocupa hoy al menos tantos MB (0 = siempre)
#   opcion     depende del tipo; en «contenido» es el patrón de los hijos que cuentan («*» = todos)
# Los dos umbrales son por entrada: así una caché que se regenera en minutos se vacía
# entera y una que guarda trabajo reciente solo pierde lo viejo.
ENTRADAS=(
    "vm-bundles|contenido|${DIR_CLAUDE}/vm_bundles|0|200|*|imágenes de máquina virtual que la aplicación de escritorio descarga y nunca limpia"
    "claude-cache|contenido|${DIR_CLAUDE}/Cache|0|100|*|caché HTTP de Chromium de la aplicación de escritorio"
    "claude-code-cache|contenido|${DIR_CLAUDE}/Code Cache|0|100|*|caché de JavaScript compilado de la aplicación de escritorio"
    "claude-registros|contenido|${DIR_CLAUDE}/logs|7|0|*|los registros de la aplicación de escritorio"
    "claude-code-bundles|versiones|${DIR_CLAUDE}/claude-code|0|200|1|los paquetes de la CLI por versión: se guarda la más nueva"
    "claude-code-vm|versiones|${DIR_CLAUDE}/claude-code-vm|0|200|1|los paquetes de máquina virtual por versión: se guarda la más nueva"
    # va aparte de «cache-usuario»: la carpeta cambia a diario y nunca cumpliría sus 14 días (llegó a 8 GB el 2026-12-25)
    "pytest|contenido|${DIR_CACHE}/pytest|1|0|*|las carpetas que deja cada corrida de pruebas"
    "cache-usuario|contenido|${DIR_CACHE}|14|0|*|~/.cache: modelos descargados y cachés de los proyectos"
    "zen|contenido|${DIR_ZEN}|0|100|*|la caché del navegador Zen (flatpak)"
    "flatpak|flatpak|-|0|0|user|los runtimes de flatpak que ya no usa ninguna app"
    "snaps|snaps|${CARPETA_SNAPS}|0|0|-|las revisiones viejas (deshabilitadas) de los snaps; pide root"
    "bleachbit|bleachbit|-|0|0|thumbnails.cache,kde.cache|lo que BleachBit limpia y esta suite no: miniaturas y caché de KDE"
    "papelera|papelera|${DIR_PAPELERA}|30|0|*|la papelera, pasados los días de gracia"
)

# --- BleachBit ---------------------------------------------------------------
# La entrada «bleachbit» delega en BleachBit (ya instalado) lo que esta suite no cubre, para que haya
# un solo timer y no dos herramientas pisándose. Solo entran sus limpiadores seguros sin vigilancia y
# sin root: miniaturas y caché de KDE se regeneran solas. Fuera quedan, a propósito:
#   · system.cache y system.trash, que son las entradas «cache-usuario» y «papelera» de esta suite,
#     con umbral de antigüedad; los de BleachBit no lo tienen y se llevarían también lo de hoy;
#   · bash.history y los *.recent_documents, que no liberan espacio y borran historial que el autor usa;
#   · system.tmp, prohibido en BLEACHBIT_EXCEPTO (ver abajo);
#   · los de BLEACHBIT_A_MANO, de abajo.
# La lista NUNCA no alcanza a BleachBit (sus rutas las decide él): lo que se le prohíbe va aquí.
# `system.tmp` está prohibido por decisión del autor (2026-12-07) y no solo omitido: aunque alguien lo
# pusiera en una entrada o en BLEACHBIT_A_MANO, el --except lo anula. /tmp no se limpia desde aquí
# porque en este equipo es RAM (se vacía al reiniciar, no da disco) y porque guarda el trabajo en curso
# de las sesiones abiertas: al medirlo, la mayoría de lo que BleachBit iba a borrar eran los directorios
# de trabajo de las sesiones de Claude Code. Y BleachBit no sabe excluir una ruta, solo un limpiador
# entero, así que no hay versión segura que dejar puesta (el porqué, en scripts-linux §3.7).
BLEACHBIT_EXCEPTO="system.tmp"   # limpiadores que nunca se le piden, separados por coma

# Lo que BleachBit puede limpiar y el timer NO corre, con el motivo: `estado` muestra lo que liberaría
# cada uno y la orden para hacerlo a mano. Formato: "limpiadores|por qué no va en el timer".
BLEACHBIT_A_MANO=(
    "system.rotated_logs|pide root: los registros rotados viven en /var/log"
    "apt.clean,apt.autoclean|pide root: la caché de paquetes de apt"
)

# =============================================================================
#  4. Qué NO se toca nunca
# =============================================================================
# Lista explícita, con el motivo de cada una. El guardia de lib/entradas.sh refusa borrar algo que esté
# dentro de una de estas carpetas y también algo que contenga una de ellas: si alguna vez se configurara
# ${DIR_CLAUDE} entero, dentro vive Partitions. Las que core/env.sh resuelve entran por su variable (N 5.2).
NUNCA=(
    "${HOME}/anaconda""3"               # los entornos conda con que corren datafw, simuladores y divulgacion (N 5.6)
    "${DIR_CLAUDE}/Partitions"          # las sesiones ya iniciadas del navegador del panel: borrarlas obliga a entrar de nuevo
    "${PICTURES_DIR}"                   # archivo fotográfico curado por el autor durante años, sin duplicados
    "${HOME}/.claude/projects"          # transcripciones de las sesiones: es historial de trabajo, no caché
    "${RESPALDOS_DIR}"                  # la sede de los respaldos: ahí copia waqaychay; Pichay no limpia ahí (N 10.3)
    "${DOCS_ROOT}/diario"               # sensible (N 6.5)
    "${PERSONAL_DIR}"                   # sensible (N 6.5)
    "${DESPACHO_DIR}"                   # sensible (N 6.5): los registros de un cliente
    "${CLASS_DIR}/registro"             # sensible (N 6.5): datos de terceros
    "${DOCS_ROOT}/herramientas-personales"  # sensible (N 6.5)
    "${DOCS_ROOT}/huella-studio"        # sensible (N 6.5)
    "${HUELLA_DATOS_DIR}"               # sensible (N 6.5)
)

# --- Salida ----------------------------------------------------------------
DEFAULT_VERBOSE=false
