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
- **2026-12-07 · `filesystem-studio` no se toca** (decisión del autor: «no toques filesystem-studio, no estés
  alterando cosas»). Su instrumento «Mapa» y su `services/analisis.py` se quedan donde están, así que el análisis
  queda **duplicado a propósito** entre los dos repos. No es descuido: al ir a retirarlo se midió que allí el mismo
  escaneo alimenta la vista de enlaces simbólicos (`laboratorio.py:150`) y el informe de auditoría, que se quedan
  por la frontera, y el autor prefirió la duplicación antes que la cirugía en un repo público y en uso. Si algún
  día molesta, la salida limpia es llevar `analisis.py` a `core/py-common`: mide árboles de archivos y no sabe nada
  de ningún proyecto, solo biblioteca estándar.
- **Los snaps dejan de ser una suite** y son el tipo `snaps` de `ENTRADAS`, con su ayudante root en `sbin/` y la
  opción `--solo <id>` para que la unidad del sistema corra esa entrada sin tocar las de la carpeta de inicio.

**Remoto público (2026-12-07).** Se cumplieron las dos condiciones que el autor puso: la ventana funciona y las
capturas ya no llevan rutas reales. Dos de las tres enseñaban `/home/<usuario>/Documents/pichay` en la barra de
ruta —N 5.1 vale también para una imagen— y ahora dicen `~/Documents/pichay`. Además, los siete comentarios de la
lista de carpetas protegidas dejaron de describir qué guarda cada una: la carpeta sigue protegida igual.

## En curso

nada en curso.

## Por hacer

- 2026-12-07 · dueño: el autor · limite: 2026-12-08 · **La historia publicada conserva las dos capturas con la ruta
  real**: el remoto se abrió con los blobs anteriores a la redacción (`5f047c5cc734` del mapa y `7bbabd7f7c0d` de
  extensiones), que enseñan `/home/<usuario>/Documents/pichay`. Las versiones redactadas están listas; falta
  reescribir la historia (`git filter-repo --blob-callback`) y rehacer el remoto, porque un `push --force` deja los
  blobs viejos alcanzables por su SHA en GitHub hasta que recoja basura. Guarda: `antes-redactar-historia-2026-12-07`.
- 2026-12-07 · **La gráfica de «Las doce extensiones que más ocupan» sale vacía** (dueño: autor): en
  `docs/figuras/pichay-extensiones.png` el panel no dibuja ninguna barra y las etiquetas del eje se encabalgan,
  aunque la tabla de la derecha sí trae los datos. Mirar la vista de extensiones del studio.


## Futuro

- Que `estado` muestre también lo que la ventana enseñará, para que la terminal y la ventana digan lo mismo.
- Una entrada para los registros rotados de `/var/log` y la caché de apt, que hoy quedan en `BLEACHBIT_A_MANO`
  porque piden root: el timer del sistema que ya existe para los snaps podría llevárselos.
