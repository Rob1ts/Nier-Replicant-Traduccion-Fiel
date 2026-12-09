# Código y datos fuente (GPL)

Esta carpeta contiene la forma preferente para modificar la traducción:

- `es_translations.jsonl` – una línea por cadena: `{"uid": N, "es": "texto traducido"}`.
  Son las **18 900** traducciones.
- `pipeline/` – scripts usados para extraer, reensamblar, verificar e instalar:
  - `arctool.py` – lectura de `.arc` (Zstandard + BXON).
  - `pack.py` – lectura/escritura de contenedores `PACK` (XAP).
  - `build_units.py` – genera la tabla de unidades desde los archivos del juego.
  - `apply.py` – inyecta las traducciones en la columna española y reconstruye los PACK.
  - `inplace.py` – instala los XAP en `param.arc`/`info.arc`.
  - `verify.py` – control de etiquetas, saltos y codificación.
  - `qa.py` – informe de cohesión y coherencia.

Los `uid` hacen referencia a la tabla de unidades que genera `build_units.py` a partir
de los archivos del propio juego. No se distribuyen textos originales del juego por
motivos de derechos de autor: necesitas tu copia legítima del juego para regenerarla.

Ni *NieR Replicant* ni sus datos forman parte de este proyecto. Solo se distribuye la
obra derivada: la traducción y las herramientas.
