---
tipo: guia_ia
estado: activo
---
# CLAUDE.md — qullqa

Guía para el asistente. Rige la del raíz (`~/Documents/CLAUDE.md`); aquí solo lo propio. `AGENTS.md` es un enlace a
este archivo. Léase antes: `estado.md` y `README.md`.

## Reglas que no se negocian

- **Un programa, no una colección.** Este repo nació de unir tres suites que hacían el mismo oficio con distinta
  ropa, porque el autor pidió «uno solo pero completo». No se añade un `script_*/` nuevo: lo que llegue entra como
  **oficio** (un `lib/<oficio>.sh` y sus subcomandos) o como **entrada** de `ENTRADAS`. Si algo no cabe en ninguno
  de los dos, probablemente no es de este programa.
- **Una sola puerta por cosa.** Un logger, un `cli.sh`, un `validator.sh`, un `servicio.sh`, un `config`. Si hace
  falta repetir una función para un oficio nuevo, se generaliza la que hay (normativa 3.12: nunca dos puertas al
  mismo código).
- **Todo simula salvo `--aplicar`** (regla 3 del workspace). Los subcomandos que solo leen lo rechazan
  explícitamente en `parse_args`, para que una orden de más no engañe.
- **Nada de respaldos de un paso.** El autor los rechaza expresamente: «para eso uso git». Si algo necesita marcha
  atrás, es git o la papelera del escritorio, nunca una carpeta `UNDO.sh` ni una cuarentena.
- **`NUNCA` es la red de seguridad, y se amplía antes de ampliar `ENTRADAS`.** El guardia de `lib/entradas.sh` mira
  en los dos sentidos: refusa borrar lo que esté dentro de una carpeta protegida y lo que contenga una. Lo sensible
  (diario, personal, despacho, registro docente, herramientas personales, huella) y `$RESPALDOS_DIR` están ahí: se
  miran por nombre, nunca por contenido (regla 8 del raíz).
- **Rutas solo por `core/env.sh`.** `config/qullqa.conf` lo carga subiendo carpetas. Ninguna unidad lleva la carpeta
  de inicio literal: las de usuario usan `%h` (N 5.1, 5.3). Las del sistema no tienen `%h`, y por eso el ayudante
  de snaps se **copia** a `AYUDANTE_SNAPS`, fuera del repo.
- **Los dos ámbitos no se mezclan.** `qullqa-limpiar` corre como tú y toca la carpeta de inicio;
  `qullqa-snaps` corre como root y toca `/var`. La unidad de root usa `--solo snaps` justamente para no resolver
  rutas de usuario siendo root (si no, `DIR_CACHE` sería la de `/root`).

## Cómo se verifica un cambio

```bash
# desde ~/Documents/qullqa
tests/run.sh
bash -n bin/qullqa; for f in lib/*.sh config/qullqa.conf sbin/*; do bash -n "$f"; done
/usr/bin/python3 -m py_compile lib/lista_viva.py
bin/qullqa estado          # solo lee
bin/qullqa limpiar         # simula
bin/qullqa instalar        # simula: imprime las cinco unidades ya renderizadas
systemctl --user list-timers 'qullqa-*'; systemctl list-timers 'qullqa-*'
python3 ../core/suites.py validar
python3 ../core/archivos.py validar qullqa
```

Tras tocar `config/qullqa.conf` o una plantilla de `systemd/`: `bin/qullqa instalar --aplicar` (las unidades
instaladas no se editan a mano; se regeneran).

## Trampas

- **`bytes_de()` existe dos veces en la historia.** La de `lib/entradas.sh` recibe una ruta; la que venía de
  `snaps_viejos` recibía nombre y revisión. Al unir se renombró a `snaps_viejos_rutas()`, que devuelve **rutas**
  para que entre en el motor común. No reintroducir la otra forma.
- **`--solo` con un id inexistente sale 2 a propósito.** Si solo avisara, el timer saldría 0 sin haber limpiado:
  la forma perfecta de no enterarse de nada.
- **El `informe` del aviso de disco es el silencioso.** `avisar_disco` llama a `informe_silencioso` y no a
  `informe`: si no, el journal se llenaría con la tabla entera cada media hora.
- **La entrada `papelera` borra parejas.** Cada `.trashinfo` arrastra el archivo que describe; la antigüedad se mide
  en el `.trashinfo`, no en lo tirado, porque el `mtime` de lo tirado es el del original.
- **`bleachbit --preview` escribe `bleachbit.ini`** si no existe, igual que flatpak con su instalación. Por eso no
  se le pregunta sin ese archivo.
- La lista viva para cerrar apps es **PyQt6 con el Python del sistema** (`LISTA_PYTHON=/usr/bin/python3`). El de
  Anaconda no sirve. Sin PyQt6 cae a `kdialog`, fija.

## De dónde viene cada pieza

| hoy | antes, en `scripts-linux` |
|---|---|
| `bin/qullqa`, `lib/{cli,logger,validator,servicio,entradas}.sh` | `script_limpiar_caches` |
| `lib/snaps.sh`, `sbin/qullqa-snaps` | `script_snaps_viejos` |
| `lib/{vigia_ram,memoria,ventana,cierre,lista_viva.py}`, `kwin/` | `script_alerta_ram` |
| `lib/vigia.sh` | la mitad común de `limpiar_caches/lib/aviso.sh` y `alerta_ram/lib/alerta.sh` |

La historia de las tres está en este repo (`git log --follow`): entraron con `git subtree split`, así que la cadena
de custodia se conserva (N 10.11). La etiqueta del corte, en `scripts-linux`: `antes-unificar-qullqa-2026-12-07`.
