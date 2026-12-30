# 0005 — Silver de AEMET: provincias, estaciones y CDC de los datos diarios

- **Fecha:** 2026-12-28
- **Estado:** aceptada

## Contexto
La decisión 0003 fijó las reglas de modelado de AEMET. Al construir silver (notebooks 06 y 07) quedaban por decidir cómo traducir las provincias, cómo quedarse con la versión vigente de cada estación y de cada día, y si hace falta guardar el historial de correcciones de AEMET.

## Decisión
1. **Correspondencia de provincias escrita a mano** (`silver.aemet_provincias`): 54 nombres de AEMET → 52 códigos INE (`BALEARES` / `ILLES BALEARS` y `SANTA CRUZ DE TENERIFE` / `STA. CRUZ DE TENERIFE` son la misma provincia). `expect_or_fail` sobre el formato del código, porque los datos están escritos a mano.
2. **`silver.aemet_estaciones` como materialized view:** última versión de cada estación, unida al diccionario con `left join` y con `expect_or_fail` si alguna provincia no se reconoce. Es materialized view porque la última versión cambia con cada inventario y porque, si se corrige el diccionario, todas las estaciones deben recalcularse.
3. **Mismo patrón que MoMo para los datos diarios:** `silver.aemet_diarios_limpio` (streaming table con todas las descargas y tipos limpios) y `silver.aemet_diarios_actual` (AUTO CDC, SCD tipo 1, clave `indicativo` + `fecha`, orden por `fecha_descarga`).
4. **Regla de descarga:** dentro de una misma descarga, los tramos de fechas no se solapan, para que AUTO CDC no reciba dos versiones del mismo día con la misma `fecha_descarga`.
5. **SCD tipo 2 pendiente de medir.** Criterio fijado antes de medir (notebook 07): se añade historial si cambia más del 0,1 % de las filas entre dos descargas de los mismos días o si algún cambio de `tmax` o `tmin` llega a 0,5 °C. Experimento: volver a descargar 1-15 de julio (datos antiguos) y 1-15 de diciembre (datos recientes).

## Alternativas consideradas
- **Emparejar los nombres de provincia automáticamente** (quitar tildes, comparar con MoMo): necesitaría reglas para abreviaturas, idiomas y variantes, y un fallo asignaría estaciones a otra provincia sin avisar.
- **`inner join` con el diccionario:** una provincia no reconocida haría desaparecer sus estaciones sin que la expectation lo viera.
- **Vista temporal en lugar de `aemet_diarios_limpio`:** el ahorro es mínimo (AEMET se descarga por tramos, no en copias completas como MoMo) y se perderían el patrón común, la revisión de calidad sobre datos limpios y la comparación de descargas con tipos reales.
- **SCD tipo 2 desde el principio:** sin datos que lo justifiquen. Es reversible: bronze guarda todas las descargas y el historial se puede reconstruir desde el principio.

## Validación
Notebooks 06 y 07 (27 y 28-12-2026): las 926 estaciones tienen provincia y coordenadas; conversión de coordenadas comprobada a mano; 12.485 filas y claves en las dos tablas de diarios; 36 `Ip` y 0 `Acum`; máximos iguales a los del notebook 04; 0 fallos en todas las expectations; `aemet_diarios_actual` coincide con la última descarga (`EXCEPT` vacío).

## Consecuencias
- (+) Las dos fuentes siguen el mismo patrón en silver.
- (+) Una provincia no reconocida para el pipeline en vez de perderse.
- (−) El diccionario de provincias se mantiene a mano: si AEMET cambia un nombre, hay que añadir una línea.
- Pendiente: resultado del experimento y decisión final sobre el SCD tipo 2.