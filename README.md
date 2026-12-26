---
tipo: readme
estado: activo
---
# pichay/ — el espacio en disco: qué lo llena, qué retirar y avisar a tiempo

<!-- suite:inicio -->
**Suite `pichay`** · objetivo *sistema* · estado *activo* · bash · interfaz cli+gui

retira lo que llena el disco (cachés del home, paquetes por versión, runtimes de flatpak, papelera y revisiones viejas de snaps) y avisa por KDE antes de que se acabe el espacio

- Escribe en: archivos, sistema · simula por defecto: sí
- Entrada: las cachés de la carpeta de inicio, /var/lib/snapd/snaps y df de $HOME; qué se retira y qué no, en config.sh
- Depende de: gui-comun (paquete gui_comun 4.6 o posterior, solo la ventana), python3-pyside6 y qml6-module-org-kde-kirigami (solo la ventana), core/env.sh, core/shell-lib/logger.sh, bash, rsync no; find, du, df (coreutils y findutils), notify-send y paplay (solo para avisar), snapd (solo la entrada «snaps»), flatpak (solo la entrada «flatpak»), bleachbit (solo la entrada «bleachbit»)
- Timer: `pichay-limpiar.timer (semanal, usuario), pichay-pruebas.timer (diario, usuario), pichay-aviso.timer (cada media hora, usuario), pichay-snaps.timer (semanal, sistema)`
- Nota: nace el 2026-12-07 de unir script_limpiar_caches y script_snaps_viejos de scripts-linux, que repetían el mismo oficio con distinto permiso. La alerta de RAM NO entra (decisión del autor: vigilar memoria y liberar disco son oficios distintos) y sigue en scripts-linux/script_alerta_ram; los respaldos tampoco, son un proyecto aparte

Comandos:

```bash
main.sh estado
main.sh limpiar
main.sh avisar
main.sh instalar --aplicar
main.sh datos
studio/main.py
```

<sub>Bloque generado desde `suite.yml` por `core/suites.py generar` (2026-12-25); no se edita a mano.</sub>
<!-- suite:fin -->

<!-- suites:inicio -->
Suites de esta carpeta (1); índice global en `meta/INDICE_SCRIPTS.md`. Patrón: M main · C config · L lib.

| Suite | Carpeta | Objetivo | Escribe en | Simula | Timer | Estado | Patrón |
|---|---|---|---|---|---|---|---|
| `pichay` | [pichay](./) | sistema | archivos, sistema | sí | pichay-limpiar.timer (semanal, usuario), pichay-pruebas.timer (diario, usuario), pichay-aviso.timer (cada media hora, usuario), pichay-snaps.timer (semanal, sistema) | activo | `MCL` |

<sub>Bloque generado desde los `suite.yml` por `core/suites.py generar` (2026-12-25); no se edita a mano.</sub>
<!-- suites:fin -->

Mantiene el disco con sitio: **retira lo que lo llena** y **avisa antes de que se acabe**.

Nace el 2026-12-07 de unir dos suites de `scripts-linux` que hacían el mismo oficio y solo se diferenciaban en el
permiso: `script_limpiar_caches` (la carpeta de inicio) y `script_snaps_viejos` (root, para `/var/lib/snapd`).

**Lo que no es suyo, y por qué.** La alerta de RAM se quedó en `scripts-linux/script_alerta_ram` y los respaldos son
otro proyecto (`waqaychay`). Son oficios distintos: la RAM se resuelve cerrando aplicaciones *ahora* y obliga a
estar despierto; el disco lleno se resuelve limpiando y basta mirarlo cada media hora; y una copia no se parece a
ninguno de los dos.

## Qué es

Dos oficios hoy, dos más en camino:

| qué | cómo |
|---|---|
| **retirar** | lo regenerable que vuelve a crecer: cachés del home, paquetes por versión, runtimes de flatpak sin usar, la papelera y las revisiones viejas de los snaps, cada cosa con su umbral de tamaño y de antigüedad |
| **avisar** | mira el espacio libre cada media hora y notifica por KDE cuando baja del umbral, diciendo cuánto se liberaría |

## La ventana

![Pichay Studio](docs/figuras/pichay.png)

```bash
/usr/bin/python3 studio/main.py                      # la ventana
/usr/bin/python3 studio/main.py --instalar-lanzador  # el acceso directo del menú de aplicaciones
```

Tres pantallas, no más: **Resumen** —cuánto queda libre, las tres tareas con lo que de verdad hicieron y qué
liberaría cada entrada—, **Mapa del espacio** y **Extensiones**.

El Resumen responde de un golpe **«¿me queda disco y están corriendo las tareas?»**.
Arriba, un anillo con lo ocupado y tres cifras; debajo, las tareas con su estado y lo retirable, de mayor a menor.
Una entrada elegida se simula sola con Intro y se retira sola con Suprimir, tras confirmar. Lo que hace cada tarea
se lee al pasar el ratón por su nombre.

| atajo | orden |
|---|---|
| F5 | actualizar |
| Ctrl+E | simular |
| Ctrl+Intro | retirar lo que sobra |
| Ctrl+1 · 2 · 3 | resumen · mapa · extensiones |
| Ctrl+M · Ctrl+O · Ctrl+D | analizar · elegir carpeta · mostrar en Dolphin |
| F4 | salida de la última orden |

![El mapa del espacio](docs/figuras/pichay-mapa.png)

El **Mapa** vino de `filesystem-studio` el 2026-12-07, cuando el autor fijó la frontera: el espacio es de Pichay y
aquel repo se queda como laboratorio de archivos y enlaces. Los anillos dicen qué ocupa cada carpeta (tocar uno
entra en ella) y a la derecha va lo más pesado. No vino, ni volverá, lo que es laboratorio: duplicados —que
alimentan a los hardlinks, y eso es enlace—, comparación de carpetas e informes.

La fila de tareas es la razón de ser de la ventana: el 2026-12-07 se descubrió que `script_snaps_viejos` llevaba
desde el 10 de noviembre con su timer escrito y **nunca instalado**, y que una tarea de respaldo se saltó su única
ventana del mes sin dar ningún fallo. Las dos cosas se ven igual en `systemctl`: no aparecen.

No recalcula nada: lee `main.sh datos`, el mismo JSON que produce el motor. Una implementación, dos presentaciones.

## Uso

```bash
main.sh estado                    # el disco, qué liberaría cada entrada y los timers. Solo lee
main.sh limpiar                   # simula: dice qué retiraría y cuánto liberaría
main.sh limpiar --aplicar         # lo retira de verdad (pregunta, salvo con --si)
main.sh avisar                    # mira el disco y avisa si está bajo el umbral
main.sh instalar --aplicar        # pone los cuatro timers (el de snaps pide sudo)
```

**Todo simula salvo `--aplicar`.** Los subcomandos que solo leen (`estado`, `avisar`, `probar`) rechazan `--aplicar`, para que una orden de más no engañe.

## Los cuatro timers

| unidad | ámbito | cuándo | qué hace |
|---|---|---|---|
| `pichay-limpiar.timer` | usuario | `CALENDARIO_LIMPIAR` (semanal) | retira las entradas de la carpeta de inicio |
| `pichay-pruebas.timer` | usuario | `CALENDARIO_PRUEBAS` (diario, 07:30) | solo la entrada `pytest`: restos de pruebas con más de un día |
| `pichay-aviso.timer` | usuario | `CALENDARIO_AVISO` (cada media hora) | mira el espacio libre y avisa; solo lee |
| `pichay-snaps.timer` | **sistema** (root) | `CALENDARIO_SNAPS` (semanal) | `/var/lib/snapd/snaps`, por el ayudante de `sbin/` |

Ninguno es residente: el disco se llena en horas, así que no hay que estar despierto para verlo. Y **un timer no
corre por instalarlo**: espera a su calendario, que con `weekly` es hasta una semana. Para que actúe ya,
`systemctl --user start pichay-limpiar.service` (el de snaps, con `sudo` y sin `--user`).

**Los timers no son un programa aparte.** Cada unidad solo llama a `main.sh`; las plantillas viven en `systemd/` y
las instala y retira `main.sh instalar --aplicar`. Si parecen otra cosa es porque systemd las guarda en
`~/.config/systemd/user/`, el único sitio donde pueden estar, pero no se editan ahí: se cambia `config.sh` y se
vuelve a instalar. La ventana enseña cuáles están puestas, cuándo corrieron y cuántas se saltaron.

La de snaps es del sistema porque `/var/lib/snapd` no es de la carpeta de inicio. Esa es la única diferencia real
entre «limpiar cachés» y «limpiar snaps»: el permiso, no el oficio. Por eso es una entrada más y no un programa
aparte, y por eso existe `--solo`, para que la unidad de root corra solo la suya sin tocar las del home.

## Qué se ajusta, y dónde

Todo en `config.sh`; después, `main.sh instalar --aplicar`:

- **`ENTRADAS`** — qué se retira: `id|tipo|ruta|dias|mb_min|opcion|qué es`. Los dos umbrales son por entrada, así
  una caché que se regenera en minutos se vacía entera y una con trabajo reciente solo pierde lo viejo.
- **`NUNCA`** — qué no se toca jamás, con su motivo. El guardia mira en los dos sentidos: refusa borrar lo que esté
  dentro de una protegida y lo que contenga una. Ahí están los entornos conda, el archivo fotográfico, las
  transcripciones, la sede de los respaldos y **todo lo sensible**.
- **`NIVELES_DISCO`** — desde qué umbral avisa, con qué sonido y con qué urgencia.
- **`BLEACHBIT_A_MANO`** — lo que BleachBit puede limpiar y el timer **no** corre, con el motivo.

## Cómo se verifica

```bash
tests/run.sh                                  # sintaxis, el contrato de datos y las pruebas
main.sh estado && main.sh limpiar             # solo lee · simula
main.sh instalar                              # simula: enseña las ocho unidades renderizadas
systemctl --user list-timers 'pichay-*' && systemctl list-timers 'pichay-*'
python3 ../core/archivos.py validar pichay && python3 ../core/suites.py validar
```

## Límite honesto

- **El aviso necesita sesión gráfica.** Sin ella, `notify-send` y `paplay` fallan en silencio; la limpieza no
  depende de eso y sigue corriendo.
- **La entrada `snaps` no se puede retirar desde el timer de usuario**: pide root. El informe la cuenta igual, para
  que `estado` diga lo que hay aunque hoy no se pueda tocar, y la retira `pichay-snaps.timer`.
- **BleachBit decide sus rutas**, así que `NUNCA` no lo alcanza: lo prohibido va en `BLEACHBIT_EXCEPTO`; y su
  `--preview` **escribe** el `.ini` si no existe, así que no se le pregunta hasta que exista.
