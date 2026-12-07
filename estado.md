---
tipo: estado
actualizado: 2026-12-07
---
# Estado — pichay

## Hecho

- **2026-12-07 · Nace el repo** de unir dos suites de `scripts-linux` que hacían el mismo oficio y solo se
  diferenciaban en el permiso: `script_limpiar_caches` (cachés de la carpeta de inicio) y `script_snaps_viejos`
  (revisiones viejas de snaps, que pide root). Entraron con su historia (`git subtree split`); etiqueta del corte
  en `scripts-linux`: `antes-unificar-pichay-2026-12-07`.
- **2026-12-07 · La alerta de RAM entró y volvió a salir**, por decisión del autor el mismo día: «eso de ram es
  aparte, no debe ser parte de ese programa». Estuvo aquí entre `f509021` y el día siguiente; volvió a
  `scripts-linux/script_alerta_ram` con su historia intacta y con su servicio reinstalado. Lo que el diseño ganaba
  —un solo vigilante y un solo aviso de KDE— no compensa juntar dos oficios con distinto disparador y distinta
  urgencia. Con la RAM fuera, el aviso de disco vuelve a ser un timer: un proceso residente solo para mirar cada
  media hora gastaría memoria para nada.
- **Un programa, no dos.** Una CLI (`main.sh`), un `config.sh`, una fontanería: de dos `logger.sh`, dos `cli.sh`,
  dos `validator.sh` y dos `servicio.sh` queda uno de cada.
- **2026-12-07 · La ventana**, Pichay Studio (QML + Kirigami sobre `gui_comun`, con el Python del sistema): una
  sola pantalla con el disco, las tres tareas y qué liberaría cada entrada. No recalcula nada: lee `main.sh datos`,
  un JSON con versión que emite el propio motor, así que la terminal y la ventana no pueden discrepar. La fila de
  tareas dice lo que `systemctl` no dice: cuáles **no están instaladas** y cuántas corridas se **saltaron** sin dar
  fallo —los dos casos que el 2026-12-07 costaron 616 MB y un manifiesto de sumas perdido—.
- **2026-12-07 · El mapa del espacio**, que vino de `filesystem-studio` por decisión del autor («que se lleve el
  espacio»): el análisis de un árbol (`services/analisis.py`), los anillos, el treemap y las extensiones. De los 44
  métodos de su orquestador vinieron los 21 del mapa; los 19 de duplicados, comparación e informe se quedaron allí.
  Se quedaron fuera también los enlaces simbólicos, la exportación a CSV/Excel y las propiedades de un archivo: son
  instrumentos de laboratorio. Una prueba vigila esa frontera (`test_el_controlador_no_arrastra_lo_que_se_quedo`).
- **Los snaps dejan de ser una suite** y son el tipo `snaps` de `ENTRADAS`, con su ayudante root en `sbin/` y la
  opción `--solo <id>` para que la unidad del sistema corra esa entrada sin tocar las de la carpeta de inicio.

## En curso

nada en curso.

## Por hacer

- 2026-12-07 · **Quitar el mapa de `filesystem-studio`** (dueño: autor, porque hay que decidir algo antes): allí
  siguen el instrumento «Mapa», sus vistas y `services/analisis.py`, ahora duplicados con los de aquí. Mientras no
  se retiren, los dos repos miden el espacio y la frontera está escrita pero no aplicada.
  **El obstáculo, medido:** `analisis.py` no alimenta allí solo al mapa. Su escaneo llena también la vista de
  enlaces simbólicos (`laboratorio.py:150`) y el informe de auditoría (`_texto_informe`, que lee tamaños,
  categorías, `ahorro_hardlinks`, `simbolicos` e `ilegibles` del mismo árbol). Las dos cosas **se quedan** allí por
  la frontera que fijó el autor, así que borrar el análisis rompería dos instrumentos de laboratorio.
  Tres salidas, y la elección es del autor porque las tres cuestan algo distinto:
    1. **Quitar solo las vistas** (anillos, treemap, extensiones) y dejar allí el escaneo. Barato y no rompe nada,
       pero `analisis.py` queda duplicado en los dos repos, que es justo lo que este repo nació para no hacer.
    2. **Llevar `analisis.py` a `core/py-common`** y que los dos lo importen. Es lo correcto —mide árboles de
       archivos y no sabe nada de ningún proyecto: solo biblioteca estándar— pero toca un tercer repo, de otro dueño.
    3. **Dejarlo como está** y asumir la duplicación con una nota en los dos README.
  Mi recomendación es la 2; la 1 como paso intermedio si hoy no se puede tocar `core`.
- 2026-12-07 · **Remoto público** (dueño: autor): nace privado y sin remoto, como se acordó; el remoto llega cuando
  la ventana funcione y el README lleve capturas sin rutas reales. El `LICENSE` (MIT) ya está desde el primer día.

## Futuro

- Que `estado` muestre también lo que la ventana enseñará, para que la terminal y la ventana digan lo mismo.
- Una entrada para los registros rotados de `/var/log` y la caché de apt, que hoy quedan en `BLEACHBIT_A_MANO`
  porque piden root: el timer del sistema que ya existe para los snaps podría llevárselos.
