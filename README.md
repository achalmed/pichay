---
tipo: readme
estado: activo
---
# Qullqa — el cuidado del disco

*Qullqa* es el depósito donde el Tawantinsuyu guardaba el abasto para los años malos. Este programa hace lo mismo
con el disco de la máquina: **retira lo que lo llena**, **vigila lo que queda** y, desde la fase siguiente, **guarda
las copias**.

Nace el 2026-12-07 de unir tres suites de `scripts-linux` que hacían el mismo oficio por separado
(`script_limpiar_caches`, `script_snaps_viejos` y `script_alerta_ram`); las tres entraron con su historia.

## Para qué

Dos oficios hoy, dos más en camino:

| oficio | qué hace | estado |
|---|---|---|
| **espacio** | retira lo regenerable que vuelve a crecer: cachés del home, paquetes por versión, runtimes de flatpak sin usar, la papelera y las revisiones viejas de los snaps | activo |
| **vigía** | mira la RAM cada 2 s y el disco cada 30 min, y avisa por KDE cuando pasan de su umbral | activo |
| copia | el espejo diario al SSD y la copia en la nube | viene de `meta/respaldos` |
| integridad | manifiesto de sumas, `git fsck` con bundles e integridad de las bases SQLite | viene de `meta/respaldos` |

## Uso

```bash
bin/qullqa estado                    # disco, RAM, qué liberaría cada entrada y las unidades. Solo lee
bin/qullqa limpiar                   # simula: dice qué retiraría y cuánto liberaría
bin/qullqa limpiar --aplicar         # lo retira de verdad (pregunta, salvo con --si)
bin/qullqa limpiar --solo snaps      # solo esa entrada; así corre la unidad del sistema
bin/qullqa avisar                    # mira el disco una vez y avisa si está bajo el umbral
bin/qullqa probar                    # lanza un aviso de cada nivel, para oírlos y verlos
bin/qullqa apps                      # tus apps abiertas y la RAM de cada una
bin/qullqa cerrar                    # abre la lista para cerrar apps
bin/qullqa instalar --aplicar        # pone las tres unidades (la de snaps pide sudo)
bin/qullqa desinstalar --aplicar
```

**Todo simula salvo `--aplicar`.** Los subcomandos que solo leen (`estado`, `avisar`, `probar`, `apps`, `cerrar`,
`vigilar`) rechazan `--aplicar`, para que una orden de más no engañe.

## Las tres unidades

| unidad | ámbito | cuándo | qué hace |
|---|---|---|---|
| `qullqa-vigia.service` | usuario, **residente** | siempre | RAM cada `INTERVALO_RAM` s; disco cada `INTERVALO_DISCO` s |
| `qullqa-limpiar.timer` | usuario | `CALENDARIO_LIMPIAR` (semanal) | las entradas de la carpeta de inicio |
| `qullqa-snaps.timer` | **sistema** (root) | `CALENDARIO_SNAPS` (semanal) | `/var/lib/snapd/snaps`, por el ayudante de `sbin/` |

Antes eran cuatro: había un timer aparte que solo miraba el disco cada media hora. Como el vigía ya está despierto
por la RAM, mira el disco en su propio bucle y ese timer desapareció.

La de snaps es del sistema porque `/var/lib/snapd` no es de la carpeta de inicio. Esa es la única diferencia real
entre «limpiar cachés» y «limpiar snaps»: el permiso, no el oficio. Por eso es una entrada más y no un programa
aparte, y por eso existe `--solo`, para que la unidad de root corra solo la suya sin tocar las del home.

## Qué se ajusta, y dónde

Todo en `config/qullqa.conf`, y después `bin/qullqa instalar --aplicar`:

- **`ENTRADAS`** — qué se retira. Una línea por entrada: `id|tipo|ruta|dias|mb_min|opcion|qué es`. Los tipos son
  `contenido`, `versiones`, `flatpak`, `papelera`, `snaps` y `bleachbit`. Los dos umbrales son por entrada: así una
  caché que se regenera en minutos se vacía entera y una que guarda trabajo reciente solo pierde lo viejo.
- **`NUNCA`** — qué no se toca jamás, con el motivo de cada carpeta. El guardia mira en los dos sentidos: refusa
  borrar algo que esté dentro de una protegida y algo que contenga una protegida. Están ahí los entornos conda, el
  archivo fotográfico, las transcripciones de sesiones, la sede de los respaldos y **todo lo sensible** (diario,
  personal, despacho, registro docente, herramientas personales y la autoauditoría).
- **`NIVELES_RAM` y `NIVELES_DISCO`** — desde qué umbral avisa, con qué sonido y con qué urgencia.
- **`BLEACHBIT_A_MANO`** — lo que BleachBit puede limpiar y el timer **no** corre, con el motivo. `estado` dice
  cuánto liberaría cada grupo y la orden para hacerlo a mano.

## Cómo se verifica

```bash
tests/run.sh                                  # las pruebas
bash -n bin/qullqa && for f in lib/*.sh config/qullqa.conf sbin/*; do bash -n "$f"; done
bin/qullqa estado                             # solo lee
bin/qullqa limpiar                            # simula
bin/qullqa instalar                           # simula: enseña las cinco unidades renderizadas
systemctl --user list-timers 'qullqa-*' && systemctl list-timers 'qullqa-*'
python3 ../core/suites.py validar
python3 ../core/archivos.py validar qullqa
```

## Límites honestos

- **El vigía necesita sesión gráfica.** Sin ella, `notify-send` y `paplay` fallan en silencio y el aviso se pierde;
  el bucle sigue corriendo y la limpieza no depende de eso.
- **La entrada `snaps` no se puede retirar desde el timer de usuario**: pide root. El informe la cuenta igual, para
  que `estado` diga lo que hay aunque hoy no se pueda tocar, y la retira `qullqa-snaps.timer`.
- **BleachBit decide sus propias rutas**, así que la lista `NUNCA` no lo alcanza. Lo que se le prohíbe va en
  `BLEACHBIT_EXCEPTO`, y lo que no debe correr sin vigilancia, en `BLEACHBIT_A_MANO`.
- **`bleachbit --preview` escribe su `bleachbit.ini`** si no existe. Por eso no se le pregunta nada hasta que ese
  archivo exista, y hay una prueba que lo vigila.
