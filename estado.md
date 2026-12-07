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
- **Los snaps dejan de ser una suite** y son el tipo `snaps` de `ENTRADAS`, con su ayudante root en `sbin/` y la
  opción `--solo <id>` para que la unidad del sistema corra esa entrada sin tocar las de la carpeta de inicio.

## En curso

nada en curso.

## Por hacer

- 2026-12-07 · **Traer los instrumentos de espacio de `filesystem-studio`** (dueño: director), con la ventana y no
  antes: el mapa de anillos, las extensiones y el análisis que los alimenta (`services/analisis.py`,
  `controladores/espacio.py`, `AnillosEspacio.qml`, `MapaEspacio.qml`, `VistaMapa.qml` y `VistaExtensiones.qml`). El autor fijó la frontera el 2026-12-07: el espacio es de Pichay y Filesystem Studio se queda
  como laboratorio de archivos y enlaces. **No se mueve `duplicados`**: existe para alimentar a `hardlinks`, que es
  un enlace y no un espacio, y el hub depende de `script_hardlinks-creator`. Cuidado con
  `controladores/laboratorio.py`, que orquesta todos los instrumentos juntos: el corte pasa por ahí.
- 2026-12-07 · **La ventana** (dueño: director): QML + Kirigami sobre `gui_comun`, como `filesystem-studio`. Una
  sola pantalla con lo que hoy hay que leer en `estado`: cuánto disco queda y su tendencia, qué liberaría cada
  entrada, qué hizo cada timer y cuándo le toca, y qué se saltó una corrida y por qué.
- 2026-12-07 · **Pruebas propias** (dueño: director): hoy solo hay comprobación de sintaxis y las simulaciones
  corridas a mano. Faltan las de `pytest` sobre carpetas temporales, al estilo de las que tenían las tres suites de
  origen: que `limpiar` sin `--aplicar` no escriba nada, que el guardia `NUNCA` refuse en los dos sentidos, que
  `--solo` con un id inexistente salga 2, y que `snaps_viejos_rutas` lea bien la salida de `snap list --all`.
- 2026-12-07 · **Remoto público** (dueño: autor): nace privado y sin remoto, como se acordó; el remoto llega cuando
  la ventana funcione y el README lleve capturas sin rutas reales. El `LICENSE` (MIT) ya está desde el primer día.

## Futuro

- Que `estado` muestre también lo que la ventana enseñará, para que la terminal y la ventana digan lo mismo.
- Una entrada para los registros rotados de `/var/log` y la caché de apt, que hoy quedan en `BLEACHBIT_A_MANO`
  porque piden root: el timer del sistema que ya existe para los snaps podría llevárselos.
