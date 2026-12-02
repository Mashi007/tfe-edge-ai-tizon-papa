# Repositorio de reproducibilidad del TFE

Hacia una IA más sostenible: Edge AI. Estudio experimental de la ejecución en la nube y en el dispositivo para clasificar síntomas del tizón tardío de la papa.

Estado del repositorio al 2 de diciembre de 2026: contiene la revisión sistemática (matrices de cribado), el flujo de datos públicos y el entrenamiento preliminar del alumno de referencia sin destilación. Todavía no contiene datos de campo, el profesor, la destilación, las mediciones en el teléfono ni la estimación en la nube.

## Estructura

| Carpeta | Contenido |
|---|---|
| `data/revision_sistematica/` | Matrices de cribado de las tres cadenas de Scopus y de la búsqueda complementaria en arXiv (Anexo B) |
| `data/plantvillage_papa/` | Manifiesto de las 2.152 imágenes de papa (clase, grupo por hoja y partición) y `fuente.json` con la revisión del conjunto en Hugging Face |
| `configs/` | Configuración del experimento preliminar |
| `src/` | Scripts numerados en el orden de ejecución |
| `results/` | Predicciones, curvas y métricas de cada semilla (`alumno_base/`) y de la variante exploratoria con selección por exactitud (`variante_criterio_exactitud/`) |
| `SHA256SUMS.txt` | Sumas de verificación de todos los archivos del repositorio |
| `logs/` | Registros de ejecución |
| `env/` | Versiones de las bibliotecas |

## Reproducción del experimento preliminar

1. `python src/01_descargar_plantvillage.py <carpeta_datos>` descarga el conjunto `mohanty/PlantVillage` de Hugging Face en la revisión registrada en `fuente.json` y extrae las imágenes de papa en color.
2. `python src/02_manifiesto.py <carpeta_datos> data/plantvillage_papa` genera el manifiesto y la partición de validación agrupada por hoja.
3. `python src/03_entrenar_alumno.py <manifiesto con rutas> <semilla> <salida>` entrena una semilla (0, 1 y 2 en el experimento).
4. `python src/04_evaluar.py results/alumno_base` agrega las métricas con intervalos de Wilson.

El entrenamiento se ejecutó en CPU (2 hilos, sin GPU). Las versiones están en `env/versiones.txt`.

## Limitaciones declaradas

- Son imágenes de laboratorio de PlantVillage con tres clases (sana, tizón temprano y tizón tardío), no las cuatro clases de campo del protocolo. Los resultados son preliminares y sirven para verificar el flujo, no para fijar umbrales ni para sacar conclusiones sobre campo.
- La partición de prueba es la oficial del conjunto, agrupada por hoja. En el archivo de agrupación, las imágenes de papa sana tienen identificadores de grupo que colisionan con los de otra especie; 8 imágenes de entrenamiento comparten grupo con la prueba y se excluyeron por prudencia.
- No hay partición por parcela porque PlantVillage no registra parcelas.
- El conjunto tiene licencia CC BY-SA 3.0 según su ficha en Hugging Face.
- La variante exploratoria (`results/variante_criterio_exactitud/`) usa la exactitud en validación como criterio de selección, no el definido en el protocolo; se ejecutó solo con la semilla 0 (30 épocas, mejor época 28) y se informa aparte.
- Las semillas 0 a 2 del experimento principal se ejecutaron con una versión del script `03_entrenar_alumno.py` equivalente a la publicada; después solo se añadió la variable de entorno `CRITERIO` (por defecto `sensibilidad`) usada por la variante.
- No se garantiza reproducibilidad bit a bit entre equipos; pueden aparecer diferencias pequeñas.
- `src/adb_comprobacion_bateria.sh` está preparado pero todavía no se ha ejecutado en el teléfono de referencia; no hay resultados de batería en el repositorio.
- Las imágenes no se redistribuyen; se descargan con `src/01_descargar_plantvillage.py`.
