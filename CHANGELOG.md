# Changelog

## v1.0.3

Correcciones de la revisión de código del instalador:

- **Prevalidación**: se comprueban los tamaños de los 5 archivos antes de escribir
  nada; si alguno no cupiera, no se modifica el juego.
- **Escritura atómica** de `info.arc` (fichero temporal + reemplazo).
- **Huella del respaldo**: se guarda el hash de los datos originales y de los
  instalados. `--revertir` solo restaura si la instalación no ha cambiado; si el
  juego se ha reinstalado o actualizado, avisa y no toca nada (salvo `--forzar`).
- La instalación también verifica el estado actual antes de sobrescribir.
- Eliminado código muerto (`is_game_dir`) y protegida la reversión de la interfaz.

## v1.0.2

- **Instalador `.exe` autónomo** (sin necesidad de Python): selector de carpeta,
  mensajes de resultado y opción de desinstalar si ya estaba instalada.
- **Validación de la ruta elegida**: comprueba que exista
  `NieR Replicant ver.1.22474487139.exe` y la carpeta `data` con `info.arc` y
  `param.arc`, con avisos distintos según lo que falte.
- Se mantiene el modo línea de comandos del script de Python.

## v1.0.1

Correcciones del instalador (revisión de código):

- **Reversión fiable**: antes de instalar se guarda un respaldo completo en
  `data/NierTraduccionFiel_backup/` (bytes originales de cada región y la tabla de
  contenidos original). `--revertir` restaura ambos y deja el juego como estaba.
  Antes solo se restauraba `info.arc`, lo que dejaba el juego inconsistente.
- **Corregido el offset de `is_compressed`** en el registro de la tabla de contenidos
  (byte +25, no +21). El cálculo de la región de cada entrada ahora es correcto.
- La instalación es idempotente y valida que el respaldo exista antes de reutilizarlo.

## v1.0.0

- Traducción completa al español de España desde el japonés: 18 900 / 18 900 cadenas
  (`talk_all`, `text_common`, `info_all`, `radio_all`, `caption_all`).
- Instalador en Python y documentación de las diferencias con la traducción oficial.
- Realizada con asistencia del modelo SubQ Savant 1.4.
