# 0006 — Retención de descargas

- **Fecha:** 2026-12-30
- **Estado:** aceptada

## Contexto
MoMo se descarga cada semana, y cada descarga es una copia completa de la serie desde 2015. Medido el 30-12 (`docs/rendimiento.md`):

| Dónde | Por descarga | Al año (52 descargas) |
|---|---|---|
| CSV en el volume (landing) | ~729 MB | ~38 GB |
| Bronze (`momo_raw`) | ~15,8 MB | ~0,8 GB |
| Silver (`momo_limpio`) | ~25,8 MB | ~1,3 GB |
| Tablas del CDC | Crecimiento irregular (observación 12) | Por medir |

- Los CSV son el 95 % del espacio, y bronze guarda su contenido completo como texto.
- Los CSV de MoMo no se pueden volver a descargar: MoMo publica siempre la última versión.
- Un full refresh de bronze vuelve a leer los ficheros del volume: los que se hayan borrado se perderían, y con ellos el historial (decisión 0004).
- Free Edition aplica límites de uso justo, también de almacenamiento, sin una cifra publicada, y puede borrar cuentas que pasen mucho tiempo inactivas.
- AEMET ocupa muy poco (0,28 MB por quincena).

## Decisión
1. **Volume:** se conservan los 4 últimos CSV de MoMo (un mes de margen). Los anteriores se borran después de comprobar que su descarga está en bronze.
2. **Bronze protegido ante full refresh:** `momo_raw` lleva la propiedad `pipelines.reset.allowed = false`. Un full refresh no la vacía, y el resto de tablas se pueden reconstruir a partir de ella.
3. **Bronze, silver y CDC:** se conserva todo. Se revisa en el bloque de optimización.
4. **AEMET:** se conserva todo, en el volume y en las tablas.
5. **Copia local:** cada CSV de MoMo se guarda comprimido (gzip) en la carpeta `data/momo/` de la copia local del repositorio. Esa carpeta está en `.gitignore`: los datos están junto al proyecto, pero nunca se suben a Git.

## Alternativas consideradas
- **Conservar todos los CSV en el volume:** lo más simple, pero unos 38 GB al año en un entorno con límites de almacenamiento no publicados.
- **Borrar descargas antiguas de bronze y silver:** ahorraría unos 2 GB al año, pero las tablas que las leen en streaming fallarían ante los borrados (habría que leer con `skipChangeCommits`) y se perdería la posibilidad de reconstruir el historial.
- **Conservar solo `momo_historico`:** guarda todas las versiones de las medidas, pero sin bronze ni silver no se podría rehacer ninguna tabla si cambia una regla de limpieza.

## Consecuencias
- (+) El volume deja de crecer: se queda en unos 3 GB (4 CSV).
- (+) Un full refresh hecho por error ya no puede borrar descargas de bronze.
- (−) Bronze pasa a ser la única copia en Databricks de las descargas antiguas: un cambio en cómo se lee el CSV solo se podría aplicar a las 4 últimas, salvo que se vuelvan a subir las copias locales.
- (−) Borrar los CSV antiguos es un paso manual hasta que haya orquestación.
- Revisar en el bloque de optimización: el tamaño de las tablas del CDC y la posible vista temporal en lugar de `momo_limpio`.