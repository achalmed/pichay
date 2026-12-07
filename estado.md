---
tipo: estado
actualizado: 2026-12-07
---
# Estado — qullqa

## Hecho

- **2026-12-07 · Nace el repo** de unir tres suites de `scripts-linux` que hacían el mismo oficio por separado:
  `script_limpiar_caches` (cachés del home), `script_snaps_viejos` (revisiones viejas de snaps, el mismo oficio con
  otro permiso) y `script_alerta_ram` (que repetía entero el vigilante de `limpiar_caches` cambiando el recurso).
  Las tres entraron con su historia (`git subtree split`); etiqueta del corte en `scripts-linux`:
  `antes-unificar-qullqa-2026-12-07`.
- **Un programa, no tres.** Una CLI (`main.sh`), un `config.sh`, una fontanería: de tres `logger.sh`,
  tres `cli.sh`, tres `validator.sh` y tres `servicio.sh` queda uno de cada. El saldo del commit que unió
  (`git show --stat f509021`) es negativo aunque el programa haga más.
- **Un solo vigía.** Un `sonar()` y un `notificar()` para los dos recursos. Y tres unidades en vez de cuatro: el
  servicio residente mira la RAM cada 2 s y, ya que está despierto, el disco cada 30 min, lo que retira por
  completo a `limpiar-caches-aviso.timer`.
- **Los snaps dejan de ser una suite** y son el tipo `snaps` de `ENTRADAS`, con su ayudante root en `sbin/` y la
  opción `--solo <id>` para que la unidad del sistema corra esa entrada sin tocar las de la carpeta de inicio.

## En curso

nada en curso.

## Por hacer

- 2026-12-07 · **Traer «copia» e «integridad» desde `meta/respaldos`** (dueño: director): el espejo diario al SSD,
  la copia en la nube, el manifiesto de sumas, `git fsck` con bundles y la integridad de las bases SQLite, con sus
  seis timers. Es el paso que faltaba del plan aprobado por el autor; se hizo primero la limpieza porque otra
  sesión estaba trabajando dentro de `meta/respaldos` y mover eso a la vez habría chocado. La propuesta, con cómo
  migran los seis timers sin que ninguno deje de correr, está escrita y aprobada. Tres restricciones del terreno
  que esa sesión verificó y pasó el 2026-12-07, y que el diseño tiene que respetar:
    1. **La sede no se reordena sin decir cómo migra cada escritor.** Sus nueve entradas no son restos: varias son
       rutas que escriben herramientas vivas. `biblioteca/` es la puerta de escritura de biblioteca-studio
       (`lib/escribir.sh:53`, que sale 75 «ocupada» si no está) y `cliente/` lo escriben los timers
       `respaldo-qillqa` y `respaldo-openproject`. Renombrar cualquiera es un cambio estructural propio.
    2. **`git-bundles/` no se toca sin plan.** Para `despacho`, `meta`, `personal`, `core`, `huella-studio` y
       `herramientas-personales`, que no tienen remoto, ese bundle es su **única** copia fuera del disco interno.
       Y los documentos del despacho ni siquiera están confirmados en git (pendiente con límite al 2026-12-21 en
       `meta/estado.md`), así que ahí el espejo es lo único que hay.
    3. **El doctor lee la sede por tres constantes** de `meta/doctor/config.py`: `COPIAS_RAICES`, `COPIA_HOME` y
       `REGISTRO_RESPALDOS`. Mover el registro obliga a tocarlas, y por eso la propuesta recomienda dejarlo en
       `meta/respaldos/registro` en el primer paso.
- 2026-12-07 · **La ventana** (dueño: director): QML + Kirigami sobre `gui_comun`, como `filesystem-studio`. Una
  sola pantalla: qué copia está al día, si el SSD está montado, qué hizo cada timer, qué hay en la papelera y
  cuándo rota, qué repos no tienen remoto y qué carpetas del home no cubre ningún respaldo.
- 2026-12-07 · **Pruebas propias** (dueño: director): hoy solo hay comprobación de sintaxis y las simulaciones
  corridas a mano. Faltan las de `pytest` sobre carpetas temporales, al estilo de las que tenían las tres suites de
  origen: que `limpiar` sin `--aplicar` no escriba nada, que el guardia `NUNCA` refuse en los dos sentidos, que
  `--solo` con un id inexistente salga 2, y que `snaps_viejos_rutas` lea bien la salida de `snap list --all`.
- 2026-12-07 · **Remoto público** (dueño: autor): nace privado y sin remoto, como se acordó; el remoto llega cuando
  la ventana funcione y el README lleve capturas sin rutas reales. El `LICENSE` (MIT) ya está desde el primer día.

## Futuro

- Que `estado` muestre también lo que la ventana enseñará, para que la terminal y la ventana digan lo mismo.
- Un `qullqa restaurar` que haga de verdad la prueba de restauración semestral que pide la normativa 10.13.
