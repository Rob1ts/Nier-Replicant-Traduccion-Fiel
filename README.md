# NieR Replicant – Traducción Fiel (Español de España)

Traducción **completa** del texto de *NieR Replicant ver.1.22474487139* al español de
España realizada **directamente desde el japonés**, el idioma original en el que se
escribió el juego, en lugar de partir de la localización inglesa.

> Traducción realizada con asistencia del modelo **SubQ Savant 1.4**.

## Estado

| Concepto | Valor |
|---|---|
| Cadenas japonesas inventariadas | **18 900** |
| Cadenas traducidas | **18 900 (100 %)** |
| Errores estructurales (etiquetas, saltos, códigos de control) | **0** |
| Assets cubiertos | `talk_all`, `text_common`, `info_all`, `radio_all`, `caption_all` |

Incluye diálogo principal, nombres, menús, objetos, descripciones, radio-drama y
subtítulos de cinemáticas. Se sustituye únicamente la columna del español: el juego
guarda 9 idiomas en cada archivo (ja, en, fr, de, it, es, zh-s, zh-t, ko) y el resto
permanece intacto.

## Diferencias respecto a la traducción oficial al español

De las 18 900 cadenas japonesas:

| Comparación con la oficial | Cadenas |
|---|---|
| Sin ningún texto en la oficial (quedaban sin traducir) | **3 184** |
| Con texto oficial, retraducidas desde el japonés | **14 264** |
| Con texto oficial, idénticas (nombres, símbolos, silencios) | **1 452** |

- **Se traducen 3 184 cadenas que la versión oficial dejaba vacías.**
- **Se retraduce desde el japonés** todo lo demás, en lugar de adaptar el inglés.
- La traducción fiel es además más concisa: **56,3 caracteres de media frente a 59,8**
  de la oficial, lo que reduce el riesgo de desbordamiento en las cajas de texto.

### Ejemplos

| Japonés | Español oficial | Español fiel |
|---|---|---|
| 船頭はおらぬようだな。 | Parece que el capitán del transbordador ha abandonado su puesto. | Parece que no hay barquero. |
| ヨナのすきなおはなの名前は？ | ¿Cuál es mi flor favorita? | ¿Cómo se llama la flor favorita de Yonah? |
| 旦那さんは……マモノに殺されたんです…… | Tu marido murió a manos de una Sombra. Lo siento. | Tu marido... fue asesinado por una Sombra... |
| もう、シロってば……\<LF\>一体何があったんですか？ | Tranquilo, Weiss... Oye, ¿estás bien? ¿Qué ha pasado? | ¡Pero bueno, Weiss...!\<LF\>¿Qué ha pasado aquí? |
| おかしいな……家にも居ないんです。 | *(sin texto)* | Qué raro… tampoco está en casa. |

La oficial añade a menudo contenido que no está en el japonés (por ejemplo
«Lo siento» o «¿estás bien?») o lo reinterpreta; la fiel intenta ceñirse al original.

## Instalación

### Opción recomendada: instalador `.exe` (sin dependencias)

Ejecuta `NieR_Replicant_Traduccion_Fiel.exe` del release y elige la carpeta donde
está instalado el juego (la que contiene `NieR Replicant ver.1.22474487139.exe`).
El instalador comprueba la ruta elegida y avisa si no encuentra el ejecutable del
juego o si la instalación está incompleta. Se puede instalar en cualquier carpeta
o disco.

> Windows puede mostrar un aviso de SmartScreen por ser un ejecutable sin firma
> comercial: elige «Más información → Ejecutar de todas formas».

### Opción avanzada: script de Python

Requisitos: **Python 3.9 o superior** y el módulo `zstandard`:

```powershell
pip install zstandard
```

Ejecuta el instalador indicando la carpeta del juego:

```powershell
python instalador\instalar_traduccion.py --juego "D:\Juegos\NieR Replicant ver.1.22474487139"
```

El instalador:

1. Crea una **copia de seguridad** `data/info.arc.bak` (solo la primera vez).
2. Guarda los XAP traducidos comprimidos en su región original de `param.arc`
   (no cambia ningún offset ni el tamaño del archivo).
3. Actualiza los tamaños en la tabla de `info.arc`.

### Desinstalar / revertir

```powershell
python instalador\instalar_traduccion.py --juego "D:\Juegos\NieR Replicant ver.1.22474487139" --revertir
```

Antes de modificar nada, el instalador guarda en `data/NierTraduccionFiel_backup/`
los **bytes originales** de cada región sustituida y la tabla de contenidos
original (`info.arc.original`). La reversión restaura ambos, dejando el juego
exactamente como estaba.

> No restaures solo `info.arc.bak`: la traducción sustituye los datos en su sitio y
> la tabla antigua apuntaría a datos nuevos con tamaños viejos.

## Estructura del repositorio

```
Nier-Replicant-Traduccion-Fiel/
├── README.md
├── LICENSE                  (GPL-3.0)
├── mod/                     XAP traducidos
│   ├── talk_all.xap
│   ├── text_common.xap
│   ├── info_all.xap
│   ├── radio_all.xap
│   └── caption_all.xap
├── instalador/
│   └── instalar_traduccion.py
└── fuente/                  código y datos fuente (GPL)
```

## Créditos y herramientas

- **Traducción:** Rob1ts.
- **Asistencia de traducción:** SubQ Savant 1.4.
- **Ingeniería de datos y herramientas del proyecto:** lectura/escritura de los
  formatos `.arc`/`BXON`/`PACK` implementada en Python para este proyecto.
- **Trabajos de la comunidad de los que se partió:**
  - [kaine / emil](https://github.com/yretenai/kaine) – formato XAP/PACK.
  - [NieR-Replicant-Unpacker](https://github.com/lehieugch68/NieR-Replicant-Unpacker) – lectura de `.arc`.
  - [NieR-Text-Tool](https://github.com/lehieugch68/NieR-Text-Tool) – exportación de textos.
  - [Acurisu/NieR-Replicant-ver.1.22474487139](https://github.com/Acurisu/NieR-Replicant-ver.1.22474487139) – documentación.

## Licencia

Este proyecto se distribuye bajo la **GNU General Public License v3.0**.
Consulta [LICENSE](LICENSE).

*NieR Replicant* y todo su contenido son propiedad de Square Enix / Toylogic.
Este es un mod no oficial de aficionados sin ánimo de lucro y no incluye
ningún archivo original del juego.
