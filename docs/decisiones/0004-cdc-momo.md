# 0004 — CDC de MoMo: versión vigente e historial de revisiones

- **Fecha:** 2026-12-17
- **Estado:** aceptada

## Contexto

MoMo publica cada semana la serie completa, no solo los días nuevos, y entre descargas cambia una parte de los datos ya publicados: 39.767 filas (0,53 %) entre el 02-12 y el 09-12, y 27.530 entre el 09-12 y el 16-12 (notebook 02). Hay dos tipos de cambio: las observadas de los últimos 30 días, que se van completando, y las esperadas del año en curso, que se recalculan cada semana.

`silver.momo_limpio` guarda una copia completa por descarga. Sirve para comparar descargas, pero no responde de forma directa a dos preguntas:

- ¿Cuál es el valor vigente de cada dato?
- ¿Qué valor tenía un dato según cada descarga?

## Decisión

Dos tablas silver nuevas, ambas con AUTO CDC a partir de `silver.momo_limpio`, con la clave de la decisión 0002 y `fecha_descarga` como orden (`sequence_by`):

| Tabla | Tipo | Qué guarda |
|---|---|---|
| `silver.momo_actual` | SCD tipo 1 | Una fila por dato con el valor de la última descarga, incluidas las marcas `observadas_provisional` y `estimacion_revisable`. |
| `silver.momo_historico` | SCD tipo 2 | Una fila por versión, con `__START_AT` y `__END_AT` (fechas de descarga). Solo se crea versión cuando cambia alguna de las 6 medidas (`track_history_column_list`). Las columnas volátiles (`fecha_descarga`, `_fichero_origen` y las dos marcas) se excluyen (`except_column_list`). |

Se guarda cualquier cambio en las medidas, aunque sea de 0,01: el historial refleja lo que publicó MoMo. Si un cambio no importa para el análisis, se filtra en gold.

## Alternativas consideradas

- **Vigilar todas las columnas en el SCD2.** Descartada: las columnas volátiles cambian aunque el dato no cambie y crearían versiones falsas: unos 7,5 millones por semana por `fecha_descarga` y `_fichero_origen`, unas 12.096 por semana por `observadas_provisional` y 630.720 cada enero por `estimacion_revisable`.
- **No vigilar las columnas volátiles, pero dejarlas en la tabla.** Descartada: se actualizarían en la versión vigente y mostrarían datos de una descarga posterior al inicio de esa versión.
- **Solo la tabla histórica**, sacando lo vigente con `WHERE __END_AT IS NULL`. Descartada: no tendría las marcas y obligaría a filtrar en cada consulta de gold.
- **MERGE escrito a mano.** Descartada: AUTO CDC ya resuelve el orden por `sequence_by` y el cierre de versiones, con menos código que mantener.
- **AUTO CDC desde snapshots** (`create_auto_cdc_from_snapshot_flow`). Descartada por ahora: detectaría filas desaparecidas, pero habría que escribir una función que entregue cada descarga como una foto, en orden. Con el flujo normal basta con leer silver en streaming.

## Validación

Notebook 03, sección "CDC" (17-12-2026). Las cifras cuadran fila a fila con las predicciones hechas a partir del notebook 02:

- `momo_actual`: 7.546.176 filas, todas de la descarga del 16-12.
- `momo_historico`: 7.521.984 (02-12) + 51.863 (09-12) + 39.626 (16-12) = 7.613.473 versiones; 7.546.176 vigentes y 67.297 cerradas (39.767 + 27.530).
- El contador `num_upserted_rows` del event log da las mismas cifras.

## Consecuencias

- **No detecta filas que desaparezcan** de una descarga, porque AUTO CDC solo aplica las filas que llegan. Hoy no ocurre: en la comparación del 02-12 y el 09-12, todas las filas de la primera descarga estaban en la segunda. Si pasara, habría que valorar el flujo desde snapshots.
- **El historial depende de que silver conserve todas las descargas.** Si se borran descargas antiguas y después se hace un full refresh, el historial se reconstruiría incompleto. La retención se decidirá en la decisión 0005.
- **Las tablas del CDC ocupan unas 2 veces más por fila que silver** (ver `docs/rendimiento.md`). Candidatas a liquid clustering en el bloque de optimización.
- **La lista de medidas está repetida** en `bronze_momo.py`, `silver_momo.py` y `cdc_momo.py`. Se moverá a código compartido.