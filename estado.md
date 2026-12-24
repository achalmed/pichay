---
tipo: estado
actualizado: 2026-12-24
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
    carpeta de inicio temporal) y pulsa cada orden; `tests/test_pulsar.py` (32) y `tests/test_formato.py` (6) lo
    comprueban, incluido el recorrido del tabulador. La suite pasa de 28 a 66 pruebas y tarda unos 55 s.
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

## En curso

nada en curso.

## Por hacer

- 2026-12-24 · **Integrar la rama `claude/modernizacion-dc62f9` en `main`** (dueño: autor), tras verla en una
  sesión de escritorio de verdad: nada de lo nuevo se probó con ratón, con Kvantum ni con un lector de pantalla
  (Orca), y el contraste no se midió. Las pruebas pulsan sin pantalla.
- 2026-12-24 · **`test_limpiar_sin_aplicar_no_escribe_nada` falla en `main`** (dueño: autor): `main.sh limpiar` ya
  no escribe la palabra «simulación» cuando ninguna entrada actúa. Es del motor y es anterior a la modernización
  (falla igual en `main`); la sesión no tocó `main.sh` ni `lib/`.
- 2026-12-24 · **De una entrada al mapa** (dueño: autor decide): «ver en el mapa qué ocupa esta entrada» pide que
  `main.sh datos` dé la `ruta` de cada entrada. Cambia el contrato (subir `version` en `lib/datos.sh` y
  `VERSION_CONTRATO` en `motor.py`), así que no se hizo en esta sesión.
- 2026-12-24 · **El orden del tabulador en el resumen** (dueño: asistente): «Hoy no actúan» va antes que los dos
  botones de la fila elegida, porque el pie de la lista precede a sus filas en el árbol. Se alcanza todo, pero el
  orden no es el de lectura.
- 2026-12-24 · **En oscuro, el icono de «corre» y de «pide root» casi no se ve** (dueño: sesión principal, es de
  `gui-comun`): `EtiquetaNivel` no recolorea el icono. Anotado en «Para promover» del programa.


## Futuro

- Que `estado` muestre también lo que la ventana enseñará, para que la terminal y la ventana digan lo mismo.
- Una entrada para los registros rotados de `/var/log` y la caché de apt, que hoy quedan en `BLEACHBIT_A_MANO`
  porque piden root: el timer del sistema que ya existe para los snaps podría llevárselos.
