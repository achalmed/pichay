#!/usr/bin/env bash
# =============================================================================
#  config.sh — Todo lo ajustable de Qullqa, en un solo sitio
# =============================================================================
#
#  Qullqa cuida el disco: lo que lo llena, lo que lo vigila y (desde la fase
#  siguiente) las copias. Tras cambiar un calendario o un umbral:
#      qullqa instalar --aplicar
#
#  Viene de la unión de tres suites de scripts-linux que hacían lo mismo por
#  separado (2026-12-07, decisión §1 de docs/decisiones.md):
#    · script_limpiar_caches  → el oficio «espacio» (cachés del home)
#    · script_snaps_viejos    → una entrada más del mismo oficio, con ayudante root
#    · script_alerta_ram      → el oficio «vigía», ahora con dos recursos
#  Los nombres llevan sufijo (_LIMPIAR, _SNAPS, _RAM, _DISCO) porque las tres
#  usaban UNIDAD, CALENDARIO y NIVELES para cosas distintas.
# =============================================================================

# --- Raíz del workspace (core/env.sh), sin rutas de máquina ----------------
_d="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
while [ "$_d" != / ] && [ ! -f "$_d/core/env.sh" ]; do _d="$(dirname "$_d")"; done
[ -f "$_d/core/env.sh" ] || { echo "[ERROR] no encuentro core/env.sh subiendo desde ${BASH_SOURCE[0]}" >&2; exit 1; }
source "$_d/core/env.sh"; unset _d

# =============================================================================
#  1. Unidades de systemd
# =============================================================================
# Tres, no las cuatro de antes. El vigía era un servicio residente (RAM) y además
# había un timer aparte que solo miraba el disco cada media hora: como el residente
# ya está despierto, mira el disco en su propio bucle y ese timer sobra.
UNIDAD_VIGIA="qullqa-vigia"        # servicio de usuario, residente: RAM y disco
UNIDAD_LIMPIAR="qullqa-limpiar"    # timer de usuario: las cachés del home
UNIDAD_SNAPS="qullqa-snaps"        # timer del SISTEMA: /var/lib/snapd (pide root)

CALENDARIO_LIMPIAR="weekly"
RETRASO_AZAR_LIMPIAR="2h"          # RandomizedDelaySec: no coincide con el arranque ni con otras tareas
CALENDARIO_SNAPS="weekly"
RETRASO_AZAR_SNAPS="1h"

CARPETA_UNIDADES_SISTEMA="/etc/systemd/system"       # las de root no van en la carpeta de inicio
AYUDANTE_SNAPS="/usr/local/sbin/qullqa-snaps"        # copia autónoma de sbin/qullqa-snaps

# =============================================================================
#  2. El vigía: dos recursos, un solo aviso
# =============================================================================
# Antes eran dos programas con la misma mecánica (umbral → notify-send → paplay):
# uno miraba la RAM y otro el disco. Ahora es uno con dos listas de niveles.
# Urgencia de notify-send: «critical» se queda hasta que la cierras; «normal» se
# cierra sola tras NOTIF_DURACION_MS. En Plasma «low» no muestra ventana.
# Los sonidos se buscan en DIR_SONIDOS; «-» es sin sonido.

# --- RAM: se llena en segundos, por eso el vigía es residente --------------
# El porcentaje sale de MemAvailable (lo que las apps pueden pedir de verdad),
# no de MemFree, que la caché de disco deja casi siempre baja.
UMBRAL_RAM=90          # desde aquí empieza a avisar
REARME_RAM=87          # bajo esto se da por normal y la alarma vuelve a quedar lista (histéresis)
INTERVALO_RAM=2        # segundos entre mediciones (sin swap la RAM puede llenarse en segundos)

# "desde_%|sonido|urgencia|repetir_cada_s|acción", de mayor a menor. El último
# debe empezar en UMBRAL_RAM. Acción «cerrar» abre la lista de apps (MODO_CIERRE).
# La lista se abre en el primer nivel «cerrar» (92 %): al 95 % puede no dar tiempo.
NIVELES_RAM=(
    "95|dialog-error-critical.oga|critical|15|cerrar"
    "92|battery-caution.oga|critical|30|cerrar"
    "${UMBRAL_RAM}|message-attention.oga|normal|60|-"
)

# Si entre dos mediciones la RAM sube SUBIDA_RAPIDA puntos o más y ya está en
# SUBIDA_DESDE % o más, se abre la lista sin esperar a los niveles.
SUBIDA_RAPIDA=3
SUBIDA_DESDE=85

# --- Disco: se llena en horas, basta mirarlo de vez en cuando --------------
UMBRAL_LIBRE_GB=15     # desde aquí empieza a avisar
INTERVALO_DISCO=1800   # segundos entre miradas al disco, dentro del bucle del vigía (media hora)

# "libre_GB_o_menos|sonido|urgencia", de más grave a menos. El último debe ser UMBRAL_LIBRE_GB.
NIVELES_DISCO=(
    "5|dialog-error-critical.oga|critical"
    "10|battery-caution.oga|critical"
    "${UMBRAL_LIBRE_GB}|-|normal"
)

# --- Cómo suena y cómo se ve (común a los dos recursos) --------------------
DIR_SONIDOS="/usr/share/sounds/ocean/stereo"   # tema de sonidos de Plasma 6 (1–1,5 s cada uno)
NOMBRE_APP="Qullqa"
NOTIF_DURACION_MS=15000        # cuánto dura en pantalla la de urgencia normal
NOTIF_ID_DISCO=70031           # id fijo: cada aviso de disco reemplaza al anterior y no se apilan
TOP_APPS=3                     # cuántas apps listar en la notificación de RAM

# Volumen (% que se pasa a paplay; no toca el volumen del sistema).
# El aviso de disco usa VOLUMEN a secas. El de RAM escala: crece en línea recta de
# VOL_MIN (en UMBRAL_RAM) a VOL_MAX (en VOL_TOPE_PCT), y cada aviso repetido sin
# que la RAM baje suma VOL_PASO y repite el sonido una vez más (hasta SONIDO_VECES_MAX).
VOLUMEN=80
VOL_MIN=50
VOL_MAX=100
VOL_TOPE_PCT=98
VOL_PASO=10
SONIDO_VECES_MAX=3

# --- Cerrar apps cuando la RAM aprieta -------------------------------------
# lista    — ventana con tus apps abiertas y su RAM; marcas las que quieres cerrar
# ventanas — abre la Vista general de KWin (todas las ventanas; se cierran con la X)
MODO_CIERRE="lista"
LISTA_VIVA=true                # la lista se actualiza sola (lib/lista_viva.py, PyQt6); false o sin PyQt6: kdialog fija
LISTA_PYTHON="/usr/bin/python3"  # el del sistema: trae PyQt6 (python3-pyqt6), que la ventana viva necesita
LISTA_CADA_APPS=2              # s entre lecturas de la RAM de cada app (la RAM total, cada segundo)
CIERRE_ESPERA=300              # s antes de volver a abrir la lista si la descartaste y la RAM sigue alta
VENTANA_ENCIMA=true            # la lista aparece encima de las demás ventanas y con el foco (KWin)
APPS_MIN_MB=50                 # en la lista solo apps que usen al menos esto
# Apps que nunca se ofrecen para cerrar (patrón de bash sobre el id de la app).
EXCLUIR_CIERRE=("org.kde.kdeconnect*" "org.kde.discover.notifier" "geoclue*" "org.kde.kwalletd*")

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
    "cache-usuario|contenido|${DIR_CACHE}|14|0|*|~/.cache: modelos descargados, cachés de pytest y de los proyectos"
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
    "${RESPALDOS_DIR}"                  # la sede de los respaldos: Qullqa copia ahí, no limpia ahí (N 10.3)
    "${DOCS_ROOT}/diario"               # sensible (N 6.5): el diario personal
    "${PERSONAL_DIR}"                   # sensible: archivo personal y administrativo
    "${DESPACHO_DIR}"                   # sensible: los registros del despacho
    "${CLASS_DIR}/registro"             # sensible: datos de estudiantes y calificaciones
    "${DOCS_ROOT}/herramientas-personales"  # sensible: documento de identidad y firma
    "${DOCS_ROOT}/huella-studio"        # sensible: la autoauditoría de la huella digital
    "${HUELLA_DATOS_DIR}"               # sensible: los datos de la autoauditoría
)

# --- Salida ----------------------------------------------------------------
DEFAULT_VERBOSE=false
