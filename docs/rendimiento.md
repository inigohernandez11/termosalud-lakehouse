# Rendimiento y costes

Registro de mediciones del proyecto, para comparar antes y después de cada optimización.

## Entorno
- Databricks Free Edition, compute serverless.
- Pipeline `termosalud_momo` (Lakeflow Spark Declarative Pipelines).
- Pipeline `termosalud_aemet` (Lakeflow Spark Declarative Pipelines).

## Cómo se mide
- **Duración y filas escritas:** event log del pipeline.
- **Procesamiento:** tiempo que el flujo pasa en estado `RUNNING` (sin contar el arranque).
- **Tamaño:** `DESCRIBE DETAIL` sobre la tabla.

```sql
-- Duración total de cada ejecución
SELECT origin.update_id AS ejecucion,
       MIN(timestamp) AS inicio,
       MAX(timestamp) AS fin,
       timestampdiff(SECOND, MIN(timestamp), MAX(timestamp)) AS duracion_segundos
FROM event_log(TABLE(termosalud_dev.bronze.momo_raw))
WHERE origin.update_id IS NOT NULL
GROUP BY ALL
ORDER BY inicio;

-- Filas escritas en cada ejecución
SELECT origin.update_id AS ejecucion,
       COALESCE(SUM(details:flow_progress.metrics.num_output_rows::BIGINT), 0)   AS filas_escritas,
       COALESCE(SUM(details:flow_progress.metrics.num_upserted_rows::BIGINT), 0) AS filas_cdc
FROM event_log(TABLE(termosalud_dev.bronze.momo_raw))
WHERE event_type = 'flow_progress'
  AND origin.update_id IS NOT NULL
GROUP BY ALL
ORDER BY MIN(timestamp);

-- Procesamiento por tabla en la última ejecución
SELECT origin.flow_name AS tabla,
       timestampdiff(SECOND,
         MIN(CASE WHEN details:flow_progress.status = 'RUNNING'   THEN timestamp END),
         MAX(CASE WHEN details:flow_progress.status = 'COMPLETED' THEN timestamp END)
       ) AS procesamiento_segundos,
       COALESCE(SUM(details:flow_progress.metrics.num_output_rows::BIGINT), 0)   AS filas_escritas,
       COALESCE(SUM(details:flow_progress.metrics.num_upserted_rows::BIGINT), 0) AS filas_cdc
FROM event_log(TABLE(termosalud_dev.bronze.momo_raw))
WHERE event_type = 'flow_progress'
  AND origin.flow_name NOT LIKE 'pipelines.%'
  AND origin.update_id = (
        SELECT origin.update_id
        FROM event_log(TABLE(termosalud_dev.bronze.momo_raw))
        WHERE origin.update_id IS NOT NULL
        ORDER BY timestamp DESC
        LIMIT 1)
GROUP BY ALL;

-- Tamaño y número de ficheros (cambia el nombre de la tabla)
DESCRIBE DETAIL termosalud_dev.bronze.momo_raw;
```

## Mediciones

| Fecha | Operación | Filas | Duración total | Procesamiento | Tamaño |
|---|---|---|---|---|---|
| 2026-12-03 | Bronze MoMo: carga inicial | 7.521.984 | 63 s | ~21 s | 15,7 MB en 1 fichero (CSV: 729 MB, ×46) |
| 2026-12-03 | Bronze MoMo: sin ficheros nuevos | 0 | 10 s | ~5 s | — |
| 2026-12-03 | Bronze MoMo: full refresh con expectation | 7.521.984 | 45 s | ~23 s | 15,7 MB en 1 fichero |
| 2026-12-09 | Bronze MoMo: carga incremental de una descarga | 7.534.080 | 58 s | ~23 s | 31,4 MB en 2 ficheros |
| 2026-12-11 | Pipeline MoMo: silver carga inicial (2 descargas) | 15.056.064 | 63 s | ~19 s | No medido |
| 2026-12-11 | Pipeline MoMo: full refresh (bronze + silver, 2 descargas) | 15.056.064 por tabla | 104 s | bronze 34 s, silver 20 s | No medido |
| 2026-12-15 | Pipeline AEMET: bronze carga inicial (estaciones + 15 días de diarios) | 926 / 12.485 | 49 s | estaciones 8 s, diarios 7 s | estaciones 0,03 MB / 1 fichero (JSON: 0,17 MB, ×6,6); diarios 0,28 MB (JSON: 5,96 MB, ×21) |
| 2026-12-16 | Pipeline MoMo: carga incremental de una descarga (bronze + silver) | 7.546.176 por tabla | 71 s | bronze 23 s, silver 14 s | bronze 47,3 MB / 3 ficheros; silver 76,9 MB / 3 ficheros |
| 2026-12-17 | CDC MoMo, carga inicial (3 descargas) | actual 7.546.176 · histórico 7.613.473 | 153 s | actual 74 s · histórico 102 s (en paralelo) | actual 52,1 MB / 1 fichero · histórico 49,5 MB / 1 fichero |
| 2026-12-30 | Pipeline MoMo: carga incremental de una descarga (bronze + silver + CDC); semana con 255.645 revisiones | 7.570.368 por tabla; histórico +279.837 versiones (7.893.310) | 229 s | bronze 25 s · silver 14 s · actual 109 s · histórico 149 s (CDC en paralelo) | bronze 63,1 MB / 4 · silver 102,7 MB / 4 · actual 82,9 MB / 1 · histórico 243,1 MB / 3 |

## Observaciones
1. **El arranque domina.** En la carga inicial, unos 40 de los 63 segundos fueron arranque. Con ingestas diarias pequeñas, el coste fijo de arrancar pesa más que el de procesar, así que conviene agrupar ejecuciones en un único job.
2. **Delta comprime unas 46 veces el CSV** gracias al formato columnar y al compresor zstd, porque los valores se repiten mucho (ámbitos, sexos, grupos de edad).
3. **El full refresh reproduce el mismo resultado al byte** (15.691.921 bytes): mismos datos, misma compresión. El arranque fue más corto (unos 22 s frente a 42 s), probablemente porque la primera ejecución tuvo que crear la tabla; el arranque del serverless también varía entre ejecuciones.
4. **La carga "incremental" cuesta casi como una completa.** Auto Loader solo procesó el fichero nuevo, pero cada descarga de MoMo contiene todo el histórico desde 2015: cada ejecución procesa unos 7,5 millones de filas (58 s frente a los 63 s de la carga inicial) y la tabla crece unos 15,7 MB por descarga. Ser incremental a nivel de fichero no significa serlo a nivel de dato. Esto justifica definir una estrategia de retención de descargas y un CDC que guarde solo lo que cambia.
5. **El indicador de "filas leídas" de la interfaz suma 2 filas que no son datos** (7.534.082 leídas frente a 7.534.080 escritas, y 2 en la ejecución sin ficheros nuevos). Las cifras se validan siempre con `COUNT(*)` y con el event log.
6. **La compresión depende de la forma de los datos:** MoMo se reduce unas 46 veces (pocas columnas, valores muy repetidos y ordenados), los diarios de AEMET unas 21 (muchos campos con valores variados y poco volumen) y el inventario de estaciones solo unas 6,6 (926 filas, casi todos los valores distintos —nombres, coordenadas— y un tamaño fijo por fichero que pesa más cuando hay pocos datos).
7. **CDC, primera ejecución:** procesa las tres descargas a la vez. Las dos tablas se calculan en paralelo, así que el total lo marca el histórico.
8. **Filas en AUTO CDC:** `num_output_rows` sale 0; las filas se cuentan en `num_upserted_rows`, que en la carga inicial coincide con las filas finales de cada tabla (ver observación 11).
9. **Tamaño de las tablas CDC:** ocupan unas 2 veces más por fila que silver (6,5–6,9 MB por millón de filas frente a 3,4). Causas probables: columnas internas de control de AUTO CDC (visibles en `properties` de `DESCRIBE DETAIL`) y pérdida del orden de las filas. Candidato a liquid clustering.
10. **Hipótesis del CDC refutada:** con una sola descarga tardó 229 s, frente a 153 s de la carga inicial. Bronze y silver tardaron lo esperado (25 y 14 s); el CDC se lleva el resto, porque actualizar tablas de 7,5 millones de filas cuesta más que llenarlas vacías (actual 109 s frente a 74 s; histórico 149 s frente a 102 s). Además, la semana fue anómala: las revisiones estaban repartidas por todo 2026. Volver a medir con una semana normal.
11. **`num_upserted_rows` no cuenta filas cambiadas:** en una ejecución incremental cuenta las filas que llegan (7.570.368) y, en el histórico, también las versiones que se cierran (7.570.368 + 255.645 = 7.826.013). Las filas que cambian de verdad se miden con el notebook 02.
12. **Las tablas del CDC crecen mucho más que sus filas:** actual, +0,3 % de filas y +59 % de tamaño; histórico, +3,7 % de filas y ×4,9 de tamaño. Causas probables, por confirmar: columnas internas que Delta guarda al actualizar filas (identificadores de fila) y pérdida del orden que favorecía la compresión. `DESCRIBE DETAIL` solo mide la versión actual: los ficheros antiguos ocupan espacio hasta el `VACUUM`. Primer punto del bloque de optimización.

## Optimizaciones pendientes de evaluar
- Liquid clustering en silver y gold: columnas elegidas frente a `CLUSTER BY AUTO`.
- Retención de descargas completas en bronze (cada una suma 7,5 millones de filas).
- Un único job diario frente a ejecuciones separadas por fuente.
