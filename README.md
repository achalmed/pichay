---
tipo: readme
estado: activo
---
# pichay/ — el espacio en disco: qué lo llena, qué retirar y avisar a tiempo

<!-- suite:inicio -->
**Suite `pichay`** · objetivo *sistema* · estado *activo* · bash · interfaz cli

retira lo que llena el disco (cachés del home, paquetes por versión, runtimes de flatpak, papelera y revisiones viejas de snaps) y avisa por KDE antes de que se acabe el espacio

- Escribe en: archivos, sistema · simula por defecto: sí
- Entrada: las cachés de la carpeta de inicio, /var/lib/snapd/snaps y df de $HOME; qué se retira y qué no, en config.sh
- Depende de: core/env.sh, core/shell-lib/logger.sh, bash, rsync no; find, du, df (coreutils y findutils), notify-send y paplay (solo para avisar), snapd (solo la entrada «snaps»), flatpak (solo la entrada «flatpak»), bleachbit (solo la entrada «bleachbit»)
- Timer: `pichay-limpiar.timer (semanal, usuario), pichay-aviso.timer (cada media hora, usuario), pichay-snaps.timer (semanal, sistema)`
- Nota: nace el 2026-12-07 de unir script_limpiar_caches y script_snaps_viejos de scripts-linux, que repetían el mismo oficio con distinto permiso. La alerta de RAM NO entra (decisión del autor: vigilar memoria y liberar disco son oficios distintos) y sigue en scripts-linux/script_alerta_ram; los respaldos tampoco, son un proyecto aparte

Comandos:

```bash
main.sh estado
main.sh limpiar
main.sh limpiar --aplicar
main.sh vigilar
main.sh instalar --aplicar
main.sh desinstalar --aplicar
```

<sub>Bloque generado desde `suite.yml` por `core/suites.py generar` (2026-12-07); no se edita a mano.</sub>
<!-- suite:fin -->

<!-- suites:inicio -->
Suites de esta carpeta (1); índice global en `meta/INDICE_SCRIPTS.md`. Patrón: M main · C config · L lib.

| Suite | Carpeta | Objetivo | Escribe en | Simula | Timer | Estado | Patrón |
|---|---|---|---|---|---|---|---|
| `pichay` | [pichay](./) | sistema | archivos, sistema | sí | pichay-limpiar.timer (semanal, usuario), pichay-aviso.timer (cada media hora, usuario), pichay-snaps.timer (semanal, sistema) | activo | `MCL` |

<sub>Bloque generado desde los `suite.yml` por `core/suites.py generar` (2026-12-07); no se edita a mano.</sub>
<!-- suites:fin -->

Mantiene el disco con sitio: **retira lo que lo llena** y **avisa antes de que se acabe**.

Nace el 2026-12-07 de unir dos suites de `scripts-linux` que hacían el mismo oficio y solo se diferenciaban en el
permiso —`script_limpiar_caches`, que limpia la carpeta de inicio, y `script_snaps_viejos`, que necesita root para
`/var/lib/snapd`—; las dos entraron con su historia.

**Lo que no es suyo, y por qué.** La alerta de RAM se quedó en `scripts-linux/script_alerta_ram` y los respaldos son
un proyecto aparte. No es casualidad ni pendiente: son oficios distintos. La presión de RAM se resuelve cerrando
aplicaciones *ahora* y hay que estar despierto para verla; el disco lleno se resuelve limpiando y basta mirarlo cada
media hora; y una copia no se parece a ninguno de los dos. Distinto disparador, distinta respuesta, distinta urgencia.

## Qué es

Dos oficios hoy, dos más en camino:

| qué | cómo |
|---|---|
| **retirar** | lo regenerable que vuelve a crecer: cachés del home, paquetes por versión, runtimes de flatpak sin usar, la papelera y las revisiones viejas de los snaps, cada cosa con su umbral de tamaño y de antigüedad |
| **avisar** | mira el espacio libre cada media hora y notifica por KDE cuando baja del umbral, diciendo cuánto se liberaría |

## Uso

```bash
main.sh estado                    # el disco, qué liberaría cada entrada y los timers. Solo lee
main.sh limpiar                   # simula: dice qué retiraría y cuánto liberaría
main.sh limpiar --aplicar         # lo retira de verdad (pregunta, salvo con --si)
main.sh limpiar --solo snaps      # solo esa entrada; así corre el timer del sistema
main.sh avisar                    # mira el disco y avisa si está bajo el umbral
main.sh probar                    # lanza un aviso de cada nivel, para oírlo y verlo
main.sh instalar --aplicar        # pone los tres timers (el de snaps pide sudo)
main.sh desinstalar --aplicar
```

**Todo simula salvo `--aplicar`.** Los subcomandos que solo leen (`estado`, `avisar`, `probar`) rechazan `--aplicar`, para que una orden de más no engañe.

## Los tres timers

| unidad | ámbito | cuándo | qué hace |
|---|---|---|---|
| `pichay-limpiar.timer` | usuario | `CALENDARIO_LIMPIAR` (semanal) | retira las entradas de la carpeta de inicio |
| `pichay-aviso.timer` | usuario | `CALENDARIO_AVISO` (cada media hora) | mira el espacio libre y avisa; solo lee |
| `pichay-snaps.timer` | **sistema** (root) | `CALENDARIO_SNAPS` (semanal) | `/var/lib/snapd/snaps`, por el ayudante de `sbin/` |

Ninguno es residente: el disco se llena en horas, así que no hay que estar despierto para verlo.

La de snaps es del sistema porque `/var/lib/snapd` no es de la carpeta de inicio. Esa es la única diferencia real
entre «limpiar cachés» y «limpiar snaps»: el permiso, no el oficio. Por eso es una entrada más y no un programa
aparte, y por eso existe `--solo`, para que la unidad de root corra solo la suya sin tocar las del home.

## Qué se ajusta, y dónde

Todo en `config.sh`, y después `main.sh instalar --aplicar`:

- **`ENTRADAS`** — qué se retira. Una línea por entrada: `id|tipo|ruta|dias|mb_min|opcion|qué es`. Los tipos son
  `contenido`, `versiones`, `flatpak`, `papelera`, `snaps` y `bleachbit`. Los dos umbrales son por entrada: así una
  caché que se regenera en minutos se vacía entera y una que guarda trabajo reciente solo pierde lo viejo.
- **`NUNCA`** — qué no se toca jamás, con el motivo de cada carpeta. El guardia mira en los dos sentidos: refusa
  borrar algo que esté dentro de una protegida y algo que contenga una protegida. Están ahí los entornos conda, el
  archivo fotográfico, las transcripciones de sesiones, la sede de los respaldos y **todo lo sensible** (diario,
  personal, despacho, registro docente, herramientas personales y la autoauditoría).
- **`NIVELES_DISCO`** — desde qué umbral avisa, con qué sonido y con qué urgencia.
- **`BLEACHBIT_A_MANO`** — lo que BleachBit puede limpiar y el timer **no** corre, con el motivo. `estado` dice
  cuánto liberaría cada grupo y la orden para hacerlo a mano.

## Cómo se verifica

```bash
tests/run.sh                                  # las pruebas
bash -n main.sh && for f in lib/*.sh config.sh sbin/*; do bash -n "$f"; done
main.sh estado                             # solo lee
main.sh limpiar                            # simula
main.sh instalar                           # simula: enseña las cinco unidades renderizadas
systemctl --user list-timers 'pichay-*' && systemctl list-timers 'pichay-*'
python3 ../core/suites.py validar
python3 ../core/archivos.py validar pichay
```

## Límite honesto

- **El aviso necesita sesión gráfica.** Sin ella, `notify-send` y `paplay` fallan en silencio y el aviso se pierde;
  la limpieza no depende de eso y sigue corriendo.
- **La entrada `snaps` no se puede retirar desde el timer de usuario**: pide root. El informe la cuenta igual, para
  que `estado` diga lo que hay aunque hoy no se pueda tocar, y la retira `pichay-snaps.timer`.
- **BleachBit decide sus propias rutas**, así que la lista `NUNCA` no lo alcanza. Lo que se le prohíbe va en
  `BLEACHBIT_EXCEPTO`, y lo que no debe correr sin vigilancia, en `BLEACHBIT_A_MANO`.
- **`bleachbit --preview` escribe su `bleachbit.ini`** si no existe. Por eso no se le pregunta nada hasta que ese
  archivo exista, y hay una prueba que lo vigila.
