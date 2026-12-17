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
-- Duración de cada ejecución
SELECT origin.update_id AS ejecucion,
       MIN(timestamp) AS inicio,
       MAX(timestamp) AS fin,
       timestampdiff(SECOND, MIN(timestamp), MAX(timestamp)) AS duracion_segundos
FROM event_log(TABLE(termosalud_dev.bronze.momo_raw))
GROUP BY origin.update_id
ORDER BY inicio;

-- Filas escritas en cada ejecución
SELECT origin.update_id AS ejecucion,
       COALESCE(SUM(details:flow_progress.metrics.num_output_rows::BIGINT), 0) AS filas_escritas
FROM event_log(TABLE(termosalud_dev.bronze.momo_raw))
WHERE event_type = 'flow_progress'
GROUP BY origin.update_id;

-- Tamaño y número de ficheros
DESCRIBE DETAIL termosalud_dev.bronze.momo_raw;
```

## Mediciones

| Fecha | Operación | Filas | Duración total | Procesamiento | Tamaño |
|---|---|---|---|---|---|
| 2026-12-03 | Bronze MoMo: carga inicial | 7.521.984 | 63 s | ~21 s | 15,7 MB en 1 fichero (CSV: 729 MB, ×46) |
| 2026-12-03 | Bronze MoMo: sin ficheros nuevos | 0 | 10 s | ~5 s | — |
| 2026-12-03 | Bronze MoMo: full refresh con expectation | 7.521.984 | 45 s | ~23 s | 15,7 MB en 1 fichero |
| 2026-12-09 | Bronze MoMo: carga incremental de una descarga | 7.534.080 | 58 s | ~23 s | 31,4 MB en 2 ficheros |
| 2026-12-11 | Pipeline MoMo: silver carga inicial (2 descargas) | 15.056.064 | 63 s | ~19 s | ... |
| 2026-12-11 | Pipeline MoMo: full refresh (bronze + silver, 2 descargas) | 15.056.064 por tabla | 104 s | bronze 34 s, silver 20 s | No medido |
| 2026-12-15 | Pipeline AEMET: bronze carga inicial (estaciones + 15 días de diarios) | 926 / 12.485 | 49 s | estaciones 8 s, diarios 7 s | estaciones ... MB, diarios 0,28 MB (JSON: 5,96 MB) |
| 2026-12-16 | Pipeline MoMo: carga incremental de una descarga (bronze + silver) | 7.546.176 por tabla | 71 s | bronze 23 s, silver 14 s | bronze 47,3 MB / 3 ficheros; silver 76,9 MB / 3 ficheros |

## Observaciones
1. **El arranque domina.** En la carga inicial, unos 40 de los 63 segundos fueron arranque. Con ingestas diarias pequeñas, el coste fijo de arrancar pesa más que el de procesar, así que conviene agrupar ejecuciones en un único job.
2. **Delta comprime unas 46 veces el CSV** gracias al formato columnar y al compresor zstd, porque los valores se repiten mucho (ámbitos, sexos, grupos de edad).
3. **El full refresh reproduce el mismo resultado al byte** (15.691.921 bytes): mismos datos, misma compresión. El arranque fue más corto (unos 22 s frente a 42 s), probablemente porque la primera ejecución tuvo que crear la tabla; el arranque del serverless también varía entre ejecuciones.
4. **La carga "incremental" cuesta casi como una completa.** Auto Loader solo procesó el fichero nuevo, pero cada descarga de MoMo contiene todo el histórico desde 2015: cada ejecución procesa unos 7,5 millones de filas (58 s frente a los 63 s de la carga inicial) y la tabla crece unos 15,7 MB por descarga. Ser incremental a nivel de fichero no significa serlo a nivel de dato. Esto justifica definir una estrategia de retención de descargas y un CDC que guarde solo lo que cambia.
5. **El indicador de "filas leídas" de la interfaz suma 2 filas que no son datos** (7.534.082 leídas frente a 7.534.080 escritas, y 2 en la ejecución sin ficheros nuevos). Las cifras se validan siempre con `COUNT(*)` y con el event log.
6. **La compresión depende de la forma de los datos:** MoMo se reduce unas 46 veces (pocas columnas, valores muy repetidos y ordenados) y los diarios de AEMET unas 21 (muchos campos con valores variados y poco volumen).

## Optimizaciones pendientes de evaluar
- Liquid clustering en silver y gold: columnas elegidas frente a `CLUSTER BY AUTO`.
- Retención de descargas completas en bronze (cada una suma 7,5 millones de filas).
- Un único job diario frente a ejecuciones separadas por fuente.