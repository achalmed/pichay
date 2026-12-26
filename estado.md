---
tipo: estado
actualizado: 2026-12-25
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
- **2026-12-24 · La ventana, modernizada** (rama `claude/modernizacion-dc62f9`, cuatro commits, sin empujar; programa
  `meta/programa/08-mantenimiento/modernizacion-escritorio-2026-12-24`). Ninguna función se perdió.
  - **El resumen se lee de un vistazo**: un anillo con lo ocupado, tres cifras (libre frente al umbral, lo que se
    puede retirar hoy, cuántas tareas corren) y las tareas con su estado en palabras e icono («corre», «saltó 2»,
    «sin instalar») y la fecha redactada («lun 28 dic, 01:26», no el ISO de systemd).
  - **Lo retirable, de mayor a menor y con selección**: elegir una fila enseña su descripción entera y sus dos
    órdenes (simular o retirar solo esa, `limpiar --solo <id>`). Las entradas que hoy no actúan van plegadas.
  - **Cinco órdenes que no hacían nada al pulsarlas**, reparadas (el diagnóstico contaba tres): el menú de una
    ruta, «Mostrar en Dolphin», «Elegir la carpeta del mapa», «Retirar lo que sobra» y «Abrir una terminal». La
    ventana tampoco tenía barra de menú, y sin ella ningún atajo funcionaba: ahora toda acción está en un menú.
  - **Un fallo del motor ya no deja la ventana «cargando»**: sale con causa, recurso y qué hacer.
  - **Las extensiones, en filas con barra** en vez del gráfico de columnas (cierra el pendiente del 2026-12-07).
  - **Pruebas que pulsan**: `tests/pulsar.py` abre la ventana sin pantalla sobre `studio/muestra.py` (motor de pega,
    carpeta de inicio temporal) y pulsa cada orden; `tests/test_pulsar.py` (33), `tests/test_formato.py` (6) y
    `tests/test_texto.py` (7) lo comprueban, incluido el recorrido del tabulador. La suite pasa de 28 a 74 pruebas,
    todas en verde, y tarda unos 55 s.
  - **Segunda ronda: menos texto.** Fuera los párrafos de los estados vacíos, las indicaciones («clic: subir»,
    atajos escritos en los mensajes) y lo que se decía dos veces; rótulos de una a tres palabras; lo que explica
    cada tarea y cada entrada inactiva va a la ayuda emergente; el color, solo en lo que falla.
    `tests/test_texto.py` pone tope a rótulos y ayudas y prohíbe las indicaciones.
  - **El tabulador sigue el orden de lectura** en el resumen (lista y después «No actúan»).
  - **La prueba del motor que fallaba** (`test_limpiar_sin_aplicar_no_escribe_nada`) estaba mal ella: creaba un
    archivo recién hecho y `cache-usuario` solo retira lo de más de 14 días. El motor no se tocó.
  - **El capturador** (`studio/capturar.py`) usa el entorno común de `gui_comun` y la muestra: iconos y oscuro de
    verdad, y ninguna ruta real. Las tres figuras de `docs/figuras/` son ya de la muestra.
- **Los snaps dejan de ser una suite** y son el tipo `snaps` de `ENTRADAS`, con su ayudante root en `sbin/` y la
  opción `--solo <id>` para que la unidad del sistema corra esa entrada sin tocar las de la carpeta de inicio.

**Remoto público (2026-12-07).** Se cumplieron las dos condiciones que el autor puso: la ventana funciona y las
capturas ya no llevan rutas reales. Dos de las tres enseñaban `/home/<usuario>/Documents/pichay` en la barra de
ruta —N 5.1 vale también para una imagen— y ahora dicen `~/Documents/pichay`. Además, los siete comentarios de la
lista de carpetas protegidas dejaron de describir qué guarda cada una: la carpeta sigue protegida igual.

**La historia también quedó limpia (2026-12-07).** El remoto se abrió con los blobs anteriores a la redacción, que
seguían enseñando la ruta real. Con permiso del autor se reescribieron los cuarenta y cinco commits
(`git filter-repo --blob-callback`, sustituyendo los dos blobs por sus versiones redactadas) y se rehízo el remoto
—borrado y vuelto a crear—, porque un `push --force` deja los objetos viejos alcanzables por su SHA hasta que
GitHub recoja basura. Cero blobs con la ruta real en los 45 commits publicados; el árbol de trabajo no cambió.

- 2026-12-25 · Entrada `pytest`: retira de `~/.cache/pytest` cada carpeta con más de un día. Había 8 GB que
  «cache-usuario» no veía, porque medía la antigüedad de la carpeta entera y esa cambia con cada corrida.
  La retira a diario `pichay-pruebas.timer` (decisión del autor); lo demás sigue semanal.

## En curso

nada en curso.

## Por hacer

- 2026-12-24 · **Integrar la rama `claude/modernizacion-dc62f9` en `main`** (dueño: sesión principal del programa).
- 2026-12-24 · **Ver la ventana en la sesión de escritorio** (dueño: autor): lector de pantalla (Orca), Kvantum y
  compositor. Lo demás está comprobado sin pantalla: órdenes pulsadas, recorrido del tabulador y contraste medido.
- 2026-12-24 · **Contraste del tema claro** (dueño: sesión principal; es de Lliphi y de `gui-comun`, no de este
  repo): medido sobre las capturas, el texto secundario da 4,42:1 y el naranja de aviso 2,6–2,8:1 (el mínimo es
  4,5:1). En oscuro todo pasa. La ventana ya solo usa color en lo que falla.

## Futuro

- De una entrada al mapa («ver qué ocupa esta entrada»): pide que `main.sh datos` dé la `ruta` de cada entrada, y
  eso cambia el contrato (`version` en `lib/datos.sh` y `VERSION_CONTRATO` en `motor.py`). Decisión del autor.
- Que `estado` muestre también lo que la ventana enseñará, para que la terminal y la ventana digan lo mismo.
- Una entrada para los registros rotados de `/var/log` y la caché de apt, que hoy quedan en `BLEACHBIT_A_MANO`
  porque piden root: el timer del sistema que ya existe para los snaps podría llevárselos.
