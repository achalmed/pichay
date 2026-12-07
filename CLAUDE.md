---
tipo: guia_ia
estado: activo
---
# CLAUDE.md — pichay

Guía para el asistente. Rige la del raíz (`~/Documents/CLAUDE.md`); aquí solo lo propio. `AGENTS.md` es un enlace a
este archivo. Léase antes: `estado.md` y `README.md`.

## Reglas que no se negocian

- **Un programa, un oficio: el espacio en disco.** Este repo nació de unir dos suites que hacían lo mismo con
  distinto permiso, porque el autor pidió «uno solo pero completo». Lo que llegue entra como **entrada** de
  `ENTRADAS` (algo que ocupa y se puede retirar); si no cabe ahí, probablemente no es de este programa.
- **La frontera con `filesystem-studio`** (decisión del autor, 2026-12-07): **el espacio en disco es de Pichay**;
  Filesystem Studio se queda como laboratorio de archivos y enlaces. La regla es simétrica: **Pichay no gana un
  explorador de archivos y Filesystem Studio no gana un limpiador ni un timer.** Sus instrumentos de espacio
  —mapa de anillos, extensiones y `analisis.py`— **ya vinieron** (2026-12-07), y allí **se quedan también**: el
  autor decidió no tocar aquel repo, así que el escaneo está duplicado a propósito (ver `estado.md`). Lo que NUNCA
  viene: `duplicados`, que alimenta a `hardlinks` (enlace, no espacio), los informes y la comparación.
- **Lo que NO entra, y no es pendiente sino decisión** (del autor, 2026-12-07):
  **la alerta de RAM** (vive en `scripts-linux/script_alerta_ram`) y **los respaldos** (proyecto aparte). Estuvieron
  aquí unas horas y salieron. La razón vale para lo próximo que se proponga meter: la presión de RAM se resuelve
  cerrando aplicaciones *ahora* y obliga a un proceso despierto; el disco lleno se resuelve limpiando y basta
  mirarlo cada media hora; una copia no se parece a ninguno de los dos. Distinto disparador, distinta respuesta,
  distinta urgencia. No se rediscute.
- **Una sola puerta por cosa.** Un logger, un `cli.sh`, un `validator.sh`, un `servicio.sh`, un `config`. Si hace
  falta repetir una función, se generaliza la que hay (normativa 3.12: nunca dos puertas al mismo código).
- **Todo simula salvo `--aplicar`** (regla 3 del workspace). Los subcomandos que solo leen lo rechazan
  explícitamente en `parse_args`, para que una orden de más no engañe.
- **Nada de respaldos de un paso.** El autor los rechaza expresamente: «para eso uso git». Si algo necesita marcha
  atrás, es git o la papelera del escritorio, nunca una carpeta `UNDO.sh` ni una cuarentena.
- **`NUNCA` es la red de seguridad, y se amplía antes de ampliar `ENTRADAS`.** El guardia de `lib/entradas.sh` mira
  en los dos sentidos: refusa borrar lo que esté dentro de una carpeta protegida y lo que contenga una. Lo sensible
  y `$RESPALDOS_DIR` están ahí: se miran por nombre, nunca por contenido (regla 8 del raíz).
- **Rutas solo por `core/env.sh`**, que `config.sh` carga subiendo carpetas. Las unidades de usuario usan `%h`
  (N 5.1, 5.3); las del sistema no lo tienen, y por eso el ayudante de snaps se **copia** a `AYUDANTE_SNAPS`.
- **Los dos ámbitos no se mezclan.** `pichay-limpiar` corre como tú y toca la carpeta de inicio;
  `pichay-snaps` corre como root y toca `/var`. La unidad de root usa `--solo snaps` justamente para no resolver
  rutas de usuario siendo root (si no, `DIR_CACHE` sería la de `/root`).
- **La ventana no calcula: lee.** `studio/` muestra lo que `main.sh datos` emite en JSON con versión. Es la
  excepción declarada al «los servicios portan, no envuelven», y tiene su porqué: el motor es Bash y no se puede
  importar, así que la alternativa era duplicar en Python la parte que decide qué se borra, justo la duplicación
  que este repo nació para borrar. **Una implementación, dos presentaciones.** Si cambia la forma del JSON, sube
  `version` en `lib/datos.sh` **y** `VERSION_CONTRATO` en `studio/pichay_app/services/motor.py`: antes decir que
  no se entiende que adivinar. La ventana **no es otra suite**: este repo es un solo programa.
- **La ventana corre con `/usr/bin/python3`** (el Qt del sistema, con Kirigami); el PySide6 de conda no sirve.
  Python no construye interfaz y QML no ejecuta procesos; lo largo va por `gui_comun.tareas`. Cero colores propios.
- **Ningún timer es residente.** Si alguna vez hace falta vigilar algo que cambia en segundos, eso es señal de que
  pertenece a otro programa, no de que este deba quedarse despierto.

## Cómo se verifica un cambio

```bash
# desde ~/Documents/pichay
tests/run.sh
bash -n main.sh; for f in lib/*.sh config.sh sbin/*; do bash -n "$f"; done
main.sh estado          # solo lee
main.sh limpiar         # simula
main.sh instalar        # simula: imprime las cinco unidades ya renderizadas
systemctl --user list-timers 'pichay-*'; systemctl list-timers 'pichay-*'
python3 ../core/suites.py validar
python3 ../core/archivos.py validar pichay
```

Tras tocar `config.sh` o una plantilla de `systemd/`: `main.sh instalar --aplicar` (las unidades
instaladas no se editan a mano; se regeneran).

## Trampas

- **`sbin/pichay-snaps` duplica a propósito el `awk` de `lib/snaps.sh`** (es autónomo: root no ejecuta código de
  una carpeta del usuario). Si se toca uno, se toca el otro; `test_las_dos_detecciones_coinciden` los vigila.
- **`bytes_de()` existe dos veces en la historia**: la de `lib/entradas.sh` recibe una ruta y la de `snaps_viejos`
  recibía nombre y revisión. Al unir se renombró a `snaps_viejos_rutas()`, que devuelve **rutas** para entrar en el
  motor común; no reintroducir la otra forma.
- **Los commits siguen Conventional Commits** (`tipo(ámbito): asunto`, RQ-COD-07). Los veinte primeros de este repo
  no lo hacen y **no se reescriben**: la norma 10.11 dice que el historial no se toca. De aquí en adelante, sí.
- **Las pruebas son `unittest`, no `pytest`.** A propósito: `tests/run.sh` usa pytest si está y cae a unittest si
  no. El 2026-12-07 una migración de conda dejó la máquina sin pytest en ningún intérprete, y eso no debe impedir
  verificar nada.
- **`--solo` con un id inexistente sale 2 a propósito.** Si solo avisara, el timer saldría 0 sin haber limpiado:
  la forma perfecta de no enterarse de nada.
- **El aviso usa `informe_silencioso`**: si no, el journal se llenaría con la tabla cada media hora.
- **La entrada `papelera` borra parejas**: cada `.trashinfo` arrastra lo que describe, y la antigüedad se mide en
  el `.trashinfo`, porque el `mtime` de lo tirado es el del archivo original.
- **`bleachbit --preview` escribe `bleachbit.ini`** si no existe, igual que flatpak con su instalación. Por eso no
  se le pregunta sin ese archivo.

## De dónde viene cada pieza

| hoy | antes, en `scripts-linux` |
|---|---|
| `main.sh`, `config.sh`, `lib/{cli,logger,validator,servicio,entradas,vigia}.sh` | `script_limpiar_caches` |
| `lib/snaps.sh`, `sbin/pichay-snaps` | `script_snaps_viejos` |

`script_alerta_ram` estuvo aquí entre el commit `f509021` y el día siguiente, y volvió a `scripts-linux` por decisión
del autor; su historia está en los dos repos.

La historia entró con `git subtree split`, así que la cadena de custodia se conserva (N 10.11). La etiqueta del
corte, en `scripts-linux`: `antes-unificar-qullqa-2026-12-07` (el repo se llamaba así ese día;
pasó a `pichay` horas después, etiqueta `antes-qullqa-a-pichay-2026-12-07`).
