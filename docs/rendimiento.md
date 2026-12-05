# Rendimiento y costes

Registro de mediciones del proyecto, para comparar antes y después de cada optimización.

## Entorno
- Databricks Free Edition, compute serverless.
- Pipeline `termosalud_momo` (Lakeflow Spark Declarative Pipelines).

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

## Observaciones
1. **El arranque domina.** En la carga inicial, unos 40 de los 63 segundos fueron arranque. Con ingestas diarias pequeñas, el coste fijo de arrancar pesa más que el de procesar, así que conviene agrupar ejecuciones en un único job.
2. **Delta comprime unas 46 veces el CSV** gracias al formato columnar y al compresor zstd, porque los valores se repiten mucho (ámbitos, sexos, grupos de edad).
3. **El full refresh reproduce el mismo resultado al byte** (15.691.921 bytes): mismos datos, misma compresión. El arranque fue más corto (unos 22 s frente a 42 s), probablemente porque la primera ejecución tuvo que crear la tabla; el arranque del serverless también varía entre ejecuciones.

## Optimizaciones pendientes de evaluar
- Liquid clustering en silver y gold: columnas elegidas frente a `CLUSTER BY AUTO`.
- Retención de descargas completas en bronze (cada una suma 7,5 millones de filas).
- Un único job diario frente a ejecuciones separadas por fuente.